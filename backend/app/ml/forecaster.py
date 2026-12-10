"""Calibrated probability that a stock beats NIFTY over the next ~4 weeks.

- Pooled cross-sectional LightGBM (+ logistic-regression baseline)
- Walk-forward validation with purge + embargo (López de Prado) to avoid
  leakage from overlapping 20-day labels
- Calibration on the peer rank (logistic), fitted on out-of-fold predictions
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
from numpy.typing import ArrayLike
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


def peer_rank(scores: pd.Series, dates: pd.Series) -> np.ndarray:
    """Percentile (0..1) of each score among all stocks scored on the same date."""
    return scores.groupby(dates.to_numpy()).rank(pct=True).to_numpy()


class RankCalibrator:
    """P(beats NIFTY) as a smooth logistic function of the peer rank (two parameters, so it cannot overfit)."""

    def __init__(self) -> None:
        self.lr = LogisticRegression()

    def fit(self, rank: ArrayLike, y: ArrayLike) -> RankCalibrator:
        self.lr.fit((np.asarray(rank, dtype=float) - 0.5).reshape(-1, 1), y)
        self.base = float(np.mean(y))  # long-run share of stocks beating NIFTY
        return self

    def _p(self, rank: ArrayLike) -> np.ndarray:
        return self.lr.predict_proba((np.asarray(rank, dtype=float) - 0.5).reshape(-1, 1))[:, 1]

    def predict(self, rank: ArrayLike) -> np.ndarray:
        # Only the rank moves the odds; the level is the long-run base rate. Whether stocks in general beat the
        # index next month swings unpredictably, and letting the fitted intercept chase it hurts out of sample.
        return self.base + self._p(rank) - self._p([0.5])[0]


def _quintile_record(rank: np.ndarray, y: np.ndarray, fwd: np.ndarray) -> list[dict]:
    """Track record by peer-rank fifth, out of sample: how often each fifth beat NIFTY, and by how much."""
    out = []
    for i in range(5):
        lo, hi = i / 5, (i + 1) / 5
        m = (rank > lo) & (rank <= hi) if i else (rank <= hi)
        out.append({"fifth": i + 1, "hit_rate": float(y[m].mean()), "avg_excess_20d": float(np.nanmean(fwd[m])), "n": int(m.sum())})
    return out


def ordinal(n: int) -> str:
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def rank_phrase(peer: dict | None) -> str:
    if not peer:
        return ""
    fifth = {5: "top fifth", 4: "second fifth", 3: "middle fifth", 2: "fourth fifth", 1: "bottom fifth"}[peer["fifth"]]
    s = f"ranks {ordinal(peer['position'])} of {peer['of']} stocks on the model today ({fifth})"
    if peer.get("in_training_set") is False:
        s += "; note the model was trained only on large NIFTY companies, so for this stock treat it as rough"
    return s


def train(period: str = "10y") -> dict:
    panel = build_panel(period, training=True)
    data = panel.dropna(subset=["label"]).sort_values("date").reset_index(drop=True)
    feats, y = data[FEATURES], data["label"].astype(int).values

    oof = np.full(len(data), np.nan)
    oof_cal = np.full(len(data), np.nan)
    oof_lr = np.full(len(data), np.nan)
    folds = []
    for tr, te in walk_forward_splits(data["date"]):
        m = lgb.LGBMClassifier(**LGB_PARAMS).fit(feats[tr], y[tr])
        oof[te] = m.predict_proba(feats[te])[:, 1]
        folds.append(te)
        lr = make_pipeline(StandardScaler(), LogisticRegression(max_iter=500))
        lr.fit(feats[tr].fillna(0), y[tr])
        oof_lr[te] = lr.predict_proba(feats[te].fillna(0))[:, 1]

    # Calibrate on the stock's RANK among its peers that day, not on the raw score. The model's real skill is
    # ordering stocks on a given day (which ones beat the others); whether the whole market's stocks beat the
    # index that month is not predictable. Calibrating the raw score made a weak model collapse every stock to
    # the same ~51%; calibrating the peer rank is better out-of-sample and gives each stock its own honest odds.
    rank = peer_rank(pd.Series(oof), data["date"])
    seen = np.zeros(len(data), dtype=bool)
    for te in folds:  # honest: each fold is calibrated only with EARLIER folds
        if seen.sum() > 2000:
            c = RankCalibrator().fit(rank[seen], y[seen])
            oof_cal[te] = c.predict(rank[te]) - c.base  # the rank effect alone (level handled below)
        seen |= te
    mask = ~np.isnan(rank)
    calibrator = RankCalibrator().fit(rank[mask], y[mask])  # final calibrator for live use
    quintiles = _quintile_record(rank[mask], y[mask], data.loc[mask, "fwd_excess"].to_numpy())
    mask = ~np.isnan(oof_cal)  # metrics only on honestly-calibrated folds
    yt = y[mask]
    base = float(yt.mean())
    # Shrinkage toward the base rate, fitted on out-of-fold data: the honest answer when the edge is small.
    grid = np.linspace(0, 1, 21)
    # The level is the base rate; k scales only the peer-rank effect, so k=0 is exactly the "always say the base
    # rate" baseline and any k>0 that wins is skill from ranking, measured out of sample.
    briers = [brier_score_loss(yt, base + k * oof_cal[mask]) for k in grid]
    shrink = float(grid[int(np.argmin(briers))])
    p_cal = base + shrink * oof_cal[mask]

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
    metrics_d["calibration"] = "peer_rank"
    # Ranking skill: average same-day rank correlation between the model's score and the actual excess return.
    dd = data.loc[mask, ["date", "fwd_excess"]].assign(s=oof[mask])
    ics = dd.groupby("date").apply(lambda g: g["s"].corr(g["fwd_excess"], method="spearman") if len(g) > 4 else np.nan)
    metrics_d["rank_ic"] = float(np.nanmean(ics))
    metrics_d["rank_ic_positive_days"] = float(np.nanmean(ics > 0))
    metrics_d["quintiles"] = quintiles
    bundle = {
        "model": final,
        "calibrator": calibrator,
        "calibration": "peer_rank",
        "quintiles": quintiles,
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
    peer = None
    if b.get("calibration") == "peer_rank":
        # Rank this stock against the latest scores of the desk's universe (the same comparison it was trained on).
        latest = panel.sort_values("date").groupby("symbol").tail(1)
        latest = latest[latest["symbol"] != symbol]
        others = b["model"].predict_proba(latest[b["features"]])[:, 1] if len(latest) else np.array([])
        n = len(others) + 1
        position = int((others > raw).sum()) + 1  # 1 = strongest
        r = float(((others < raw).sum() + 1) / n)
        cal = float(b["calibrator"].predict([r])[0])
        fifth = min(5, int(r * 5 - 1e-9) + 1)
        from ..data.universe import CORE_SYMBOLS
        from .features import TRAIN_EXTRA

        peer = {
            "percentile": r,
            "position": position,
            "of": n,
            "fifth": fifth,
            "track_record": b.get("quintiles", []),
            # The model was trained and tested only on large NIFTY companies; for others the rank is unvalidated.
            "in_training_set": symbol in CORE_SYMBOLS or symbol in TRAIN_EXTRA,
        }
    else:
        cal = float(b["calibrator"].predict([raw])[0])
    if peer is not None:
        prob = b["base_rate"] + b["shrink"] * (cal - b["calibrator"].base)
    else:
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
        "peer_rank": peer,
        "drivers": drivers,
        "model_metrics": b["metrics"],
    }


if __name__ == "__main__":
    import json

    print(json.dumps(train(), indent=2))
