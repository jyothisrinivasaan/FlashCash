"""Calibrated probability that a stock beats NIFTY over the next ~4 weeks.

- Pooled cross-sectional LightGBM (+ logistic-regression baseline)
- Walk-forward validation with purge + embargo (LÃ³pez de Prado) to avoid
  leakage from overlapping 20-day labels
- Isotonic calibration fitted on out-of-fold predictions
- Per-prediction feature contributions (LightGBM pred_contrib, SHAP-style)
  so the UI can say *why* the model leans one way
"""

from __future__ import annotations

import itertools
from collections.abc import Iterator
from dataclasses import dataclass

import joblib
import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, log_loss, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from ..config import FROZEN, HORIZON_DAYS, MODELS_DIR
from .features import FEATURE_LABELS, FEATURES, build_panel

MODEL_PATH = MODELS_DIR / ("forecaster_frozen.joblib" if FROZEN else "forecaster.joblib")

LGB_PARAMS = {
    "objective": "binary",
    "learning_rate": 0.03,
    "n_estimators": 300,
    "num_leaves": 15,
    "min_child_samples": 200,  # heavy regularisation: financial labels are noisy
    "subsample": 0.8,
    "subsample_freq": 1,
    "colsample_bytree": 0.8,
    "reg_lambda": 5.0,
    "verbose": -1,
}


def walk_forward_splits(dates: pd.Series, n_folds: int = 6, min_train_years: float = 3.0) -> Iterator[tuple[np.ndarray, np.ndarray]]:
    """Expanding-window splits. Train ends HORIZON_DAYS (purge) + 5 days (embargo)
    before the test block starts, so no training label overlaps the test period."""
    udates = np.sort(dates.unique())
    start = int(len(udates) * min(0.6, min_train_years * 252 / len(udates)))
    blocks = np.array_split(udates[start:], n_folds)
    gap = HORIZON_DAYS + 5
    for block in blocks:
        test_start = block[0]
        idx_test_start = np.searchsorted(udates, test_start)
        train_end = udates[max(0, idx_test_start - gap)]
        train_mask = dates < train_end
        test_mask = dates.isin(block)
        yield train_mask.values, test_mask.values


@dataclass
class Metrics:
    brier: float
    brier_baseline: float
    log_loss: float
    auc: float
    hit_rate: float
    base_rate: float
    n_oof: int
    lr_brier: float
    reliability: list[dict]


def _reliability(y: np.ndarray, p: np.ndarray, bins: int = 10) -> list[dict]:
    edges = np.linspace(0, 1, bins + 1)
    out = []
    for lo, hi in itertools.pairwise(edges):
        m = (p >= lo) & (p < hi)
        if m.sum() >= 30:
            out.append({"predicted": float(p[m].mean()), "observed": float(y[m].mean()), "n": int(m.sum())})
    return out


def train(period: str = "10y") -> dict:
    panel = build_panel(period, training=True)
    data = panel.dropna(subset=["label"]).sort_values("date").reset_index(drop=True)
    feats, y = data[FEATURES], data["label"].astype(int).values

    oof = np.full(len(data), np.nan)
    oof_cal = np.full(len(data), np.nan)
    oof_lr = np.full(len(data), np.nan)
    seen = np.zeros(len(data), dtype=bool)
    for tr, te in walk_forward_splits(data["date"]):
        m = lgb.LGBMClassifier(**LGB_PARAMS).fit(feats[tr], y[tr])
        oof[te] = m.predict_proba(feats[te])[:, 1]
        # Honest calibration: calibrate this fold only with EARLIER folds' out-of-fold predictions.
        if seen.sum() > 2000:
            c = IsotonicRegression(out_of_bounds="clip", y_min=0.02, y_max=0.98).fit(oof[seen], y[seen])
            oof_cal[te] = c.predict(oof[te])
        seen |= te
        lr = make_pipeline(StandardScaler(), LogisticRegression(max_iter=500))
        lr.fit(feats[tr].fillna(0), y[tr])
        oof_lr[te] = lr.predict_proba(feats[te].fillna(0))[:, 1]

    mask = ~np.isnan(oof)
    calibrator = IsotonicRegression(out_of_bounds="clip", y_min=0.02, y_max=0.98)
    calibrator.fit(oof[mask], y[mask])  # final calibrator for live use
    mask = ~np.isnan(oof_cal)  # metrics only on honestly-calibrated folds
    yt = y[mask]
    base = float(yt.mean())
    # Shrinkage toward the base rate, fitted on out-of-fold data: the honest answer when the edge is small.
    grid = np.linspace(0, 1, 21)
    briers = [brier_score_loss(yt, base + k * (oof_cal[mask] - base)) for k in grid]
    shrink = float(grid[int(np.argmin(briers))])
    p_cal = base + shrink * (oof_cal[mask] - base)

    metrics = Metrics(
        brier=float(brier_score_loss(yt, p_cal)),
        brier_baseline=float(brier_score_loss(yt, np.full_like(p_cal, base))),
        log_loss=float(log_loss(yt, np.clip(p_cal, 1e-3, 1 - 1e-3))),
        auc=float(roc_auc_score(yt, p_cal)),
        hit_rate=float(((p_cal > 0.5) == yt).mean()),
        base_rate=base,
        n_oof=int(mask.sum()),
        lr_brier=float(brier_score_loss(yt, oof_lr[mask])),
        reliability=_reliability(yt, p_cal),
    )
    # Long-short check: do high-probability stocks actually beat low-probability ones?
    dfm = data.loc[mask, ["date", "fwd_excess"]].assign(p=p_cal)
    dfm["q"] = dfm.groupby("date")["p"].rank(pct=True)
    top = dfm[dfm["q"] >= 0.8]["fwd_excess"].mean()
    bot = dfm[dfm["q"] <= 0.2]["fwd_excess"].mean()
    metrics.reliability.append(
        {
            "top_quintile_excess_20d": None if pd.isna(top) else float(top),
            "bottom_quintile_excess_20d": None if pd.isna(bot) else float(bot),
        }
    )

    final = lgb.LGBMClassifier(**LGB_PARAMS).fit(feats, y)
    metrics_d = metrics.__dict__
    metrics_d["shrink"] = shrink
    metrics_d["n_train_stocks"] = int(data["symbol"].nunique())
    bundle = {
        "model": final,
        "calibrator": calibrator,
        "shrink": shrink,
        "base_rate": base,
        "features": FEATURES,
        "metrics": metrics.__dict__,
        "trained_until": str(data["date"].max().date()),
    }
    joblib.dump(bundle, MODEL_PATH)
    return bundle["metrics"]


_bundle: dict | None = None


def load() -> dict:
    global _bundle
    if _bundle is None:
        if not MODEL_PATH.exists():
            train()
        _bundle = joblib.load(MODEL_PATH)
    return _bundle


def predict(symbol: str, latest_panel: pd.DataFrame | None = None) -> dict:
    """Calibrated probability + top drivers for the latest available date."""
    b = load()
    panel = latest_panel if latest_panel is not None else build_panel("10y")
    rows = panel[panel["symbol"] == symbol].sort_values("date")
    if rows.empty:  # a stock outside the core universe: compute its features on the fly
        from .features import _market_frame, symbol_features

        rows = symbol_features(symbol, _market_frame("10y"), "10y").dropna(subset=["ret_60", "vol_60", "beta_120"])
        rows = rows.reset_index().rename(columns={"index": "date"}) if "date" not in rows.columns else rows
        if rows.empty:
            raise ValueError(f"no features for {symbol}")
    row = rows.iloc[[-1]]
    x = row[b["features"]]
    raw = float(b["model"].predict_proba(x)[:, 1][0])
    cal = float(b["calibrator"].predict([raw])[0])
    prob = b.get("base_rate", 0.5) + b.get("shrink", 1.0) * (cal - b.get("base_rate", 0.5))

    contrib = b["model"].predict(x, pred_contrib=True)[0][:-1]  # last = bias
    drivers = sorted(
        (
            {
                "feature": f,
                "label": FEATURE_LABELS.get(f, f),
                "value": None if pd.isna(row[f].iloc[0]) else float(row[f].iloc[0]),
                "push": float(c),  # >0 pushes toward 'beats NIFTY'
            }
            for f, c in zip(b["features"], contrib, strict=False)
        ),
        key=lambda d: abs(d["push"]),
        reverse=True,
    )[:6]
    return {
        "symbol": symbol,
        "as_of": str(row["date"].iloc[0].date()),
        "horizon_days": HORIZON_DAYS,
        "prob_beat_index": prob,
        "raw_model_prob": raw,
        "drivers": drivers,
        "model_metrics": b["metrics"],
    }


if __name__ == "__main__":
    import json

    print(json.dumps(train(), indent=2))
