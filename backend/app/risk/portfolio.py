"""Risk Manager: forecast-aware paper portfolio within hard limits, plus stress tests.

- Ledoit-Wolf shrinkage covariance
- Black-Litterman: market-cap prior + desk forecasts as views (confidence from probability)
- Max-Sharpe with per-stock and per-sector caps; HRP fallback; cash floor
- Historical VaR/CVaR, beta, max drawdown
- Stress: historical replays (COVID crash, 2022 RBI hiking cycle) and a data-driven
  rate-hike shock from an event study over actual RBI hike dates
"""

from __future__ import annotations

import logging

import numpy as np
import pandas as pd

from ..config import CASH_FLOOR, MAX_DRAWDOWN, MAX_POSITION, MAX_SECTOR
from ..data.prices import closes, company_info
from ..data.universe import UNIVERSE
from ..errors import DATA_ERRORS

log = logging.getLogger(__name__)

SECTOR_OF = {s.symbol: s.sector for s in UNIVERSE}

# RBI repo-rate hike announcement dates (2022-23 cycle)
RBI_HIKES = ["2022-05-04", "2022-06-08", "2022-08-05", "2022-09-30", "2022-12-07", "2023-02-08"]

SCENARIOS = {
    "covid_crash_2020": ("2020-02-19", "2020-03-23", "COVID-19 crash (Feb–Mar 2020)"),
    "rate_hikes_2022": ("2022-04-01", "2022-06-30", "RBI hiking cycle begins (Apr–Jun 2022)"),
    "taper_2013": ("2013-05-20", "2013-08-28", "Taper tantrum / rupee crisis (2013)"),
}


def _limits(profile: dict | None) -> dict:
    p = profile or {}
    return {
        "max_position": min(MAX_POSITION, p.get("max_position", MAX_POSITION)),
        "max_sector": min(MAX_SECTOR, p.get("max_sector", MAX_SECTOR)),
        "max_drawdown": min(MAX_DRAWDOWN, p.get("max_drawdown", MAX_DRAWDOWN)),
        "cash_floor": max(CASH_FLOOR, p.get("cash_floor", CASH_FLOOR)),
    }


def rate_hike_sensitivity(px: pd.DataFrame | None = None, window: int = 5) -> dict[str, float]:
    """Average excess return vs NIFTY over `window` days after each RBI hike, per stock."""
    px = px if px is not None else closes("10y")
    out = {}
    for sym in [c for c in px.columns if c != "NIFTY"]:
        rs = []
        for d in RBI_HIKES:
            d = pd.Timestamp(d)
            idx = px.index.searchsorted(d)
            if idx + window >= len(px) or idx == 0:
                continue
            seg = px.iloc[idx - 1 : idx + window]
            r_s = seg[sym].iloc[-1] / seg[sym].iloc[0] - 1
            r_m = seg["NIFTY"].iloc[-1] / seg["NIFTY"].iloc[0] - 1
            rs.append(r_s - r_m)
        out[sym] = float(np.mean(rs)) if rs else 0.0
    return out


def build_portfolio(forecasts: dict[str, float], profile: dict | None = None, capital: float = 1_000_000) -> dict:
    from cvxpy.error import SolverError
    from pypfopt import BlackLittermanModel, EfficientFrontier, HRPOpt, risk_models
    from pypfopt.black_litterman import market_implied_prior_returns, market_implied_risk_aversion
    from pypfopt.exceptions import OptimizationError

    # infeasible or ill-conditioned problems (numpy's LinAlgError is a ValueError)
    optimiser_errors = (OptimizationError, SolverError, ValueError, KeyError)

    lim = _limits(profile)
    px_all = closes("10y")
    px = px_all.iloc[-504:]  # ~2 years for covariance
    syms = [s for s in forecasts if s in px.columns]
    prices = px[syms].dropna(axis=1)
    syms = list(prices.columns)

    cov = risk_models.CovarianceShrinkage(prices).ledoit_wolf()
    mcaps = {}
    for s in syms:
        try:
            mcaps[s] = float(company_info(s).get("marketCap") or 0) or 1e11
        except DATA_ERRORS:
            log.info("market cap unavailable for %s; neutral prior used", s, exc_info=True)
            mcaps[s] = 1e11
    delta = market_implied_risk_aversion(px["NIFTY"])
    prior = market_implied_prior_returns(mcaps, delta, cov)

    # Views: annualised excess return implied by the 4-week probability
    views = {s: (forecasts[s] - 0.5) * 0.40 for s in syms}
    conf = [float(np.clip(abs(forecasts[s] - 0.5) * 2 + 0.1, 0.1, 0.9)) for s in syms]
    method = "Black-Litterman + max-Sharpe"
    try:
        bl = BlackLittermanModel(cov, pi=prior, absolute_views=views, omega="idzorek", view_confidences=conf)
        mu = bl.bl_returns()
        ef = EfficientFrontier(mu, bl.bl_cov(), weight_bounds=(0, lim["max_position"]))
        sector_upper = dict.fromkeys({SECTOR_OF[s] for s in syms}, lim["max_sector"])
        ef.add_sector_constraints({s: SECTOR_OF[s] for s in syms}, {}, sector_upper)
        try:
            w = ef.max_sharpe(risk_free_rate=0.065)
        except optimiser_errors as e:
            log.info("max-Sharpe infeasible (%r); using minimum volatility", e)
            w = ef.min_volatility()
        w = dict(ef.clean_weights())
    except optimiser_errors as e:
        log.info("Black-Litterman failed (%r); using HRP", e)
        method = f"HRP fallback ({type(e).__name__})"
        w = dict(HRPOpt(prices.pct_change().dropna()).optimize())
        w = {k: min(v, lim["max_position"]) for k, v in w.items()}
        tot = sum(w.values()) or 1
        w = {k: v / tot for k, v in w.items()}

    invest = 1 - lim["cash_floor"]
    weights = {k: round(v * invest, 4) for k, v in w.items() if v > 0.001}
    weights["CASH"] = round(1 - sum(weights.values()), 4)

    metrics = risk_metrics({k: v for k, v in weights.items() if k != "CASH"}, px_all)
    sectors: dict[str, float] = {}
    for k, v in weights.items():
        if k != "CASH":
            sectors[SECTOR_OF[k]] = round(sectors.get(SECTOR_OF[k], 0) + v, 4)

    breaches = [f"{k} {v:.0%} > {lim['max_position']:.0%}" for k, v in weights.items() if k != "CASH" and v > lim["max_position"] + 1e-6]
    breaches += [f"{k} sector {v:.0%} > {lim['max_sector']:.0%}" for k, v in sectors.items() if v > lim["max_sector"] + 1e-6]
    dd_ok = metrics["max_drawdown_2y"] > -lim["max_drawdown"] * 1.5

    return {
        "method": method,
        "weights": weights,
        "amounts_inr": {k: round(v * capital) for k, v in weights.items()},
        "sectors": sectors,
        "limits": lim,
        "limit_breaches": breaches,
        "drawdown_note": ("Within drawdown tolerance" if dd_ok else "Historical drawdown exceeds tolerance: exposure should be reduced"),
        "metrics": metrics,
        "stress": stress_tests(weights, px_all),
        "views": {s: round(views[s], 4) for s in syms},
    }


def risk_metrics(weights: dict[str, float], px: pd.DataFrame) -> dict:
    rets = px[list(weights)].pct_change().iloc[-504:].dropna()
    w = np.array(list(weights.values()))
    port = rets.values @ w
    var95 = float(-np.percentile(port, 5))
    cvar95 = float(-port[port <= np.percentile(port, 5)].mean())
    mkt = px["NIFTY"].pct_change().iloc[-504:].dropna().reindex(rets.index).fillna(0).values
    beta = float(np.cov(port, mkt)[0, 1] / np.var(mkt)) if np.var(mkt) > 0 else 1.0
    curve = (1 + pd.Series(port, index=rets.index)).cumprod()
    mdd = float((curve / curve.cummax() - 1).min())
    return {
        "var95_daily": round(var95, 4),
        "cvar95_daily": round(cvar95, 4),
        "vol_annual": round(float(port.std() * np.sqrt(252)), 4),
        "beta": round(beta, 2),
        "max_drawdown_2y": round(mdd, 4),
        "equity_curve": [{"date": str(d.date()), "value": round(float(v), 4)} for d, v in curve.iloc[::5].items()],
    }


def stress_tests(weights: dict[str, float], px: pd.DataFrame) -> list[dict]:
    held = {k: v for k, v in weights.items() if k != "CASH"}
    out = []
    for key, (start, end, label) in SCENARIOS.items():
        seg = px.loc[start:end]
        if len(seg) < 5:
            continue
        r = {}
        for s in held:
            col = seg[s].dropna()
            r[s] = float(col.iloc[-1] / col.iloc[0] - 1) if len(col) > 2 else float(seg["NIFTY"].iloc[-1] / seg["NIFTY"].iloc[0] - 1)
        port = sum(held[s] * r[s] for s in held)
        nifty = float(seg["NIFTY"].iloc[-1] / seg["NIFTY"].iloc[0] - 1)
        path = seg[list(held)].pct_change().fillna(0).values @ np.array(list(held.values()))
        out.append(
            {
                "scenario": key,
                "label": label,
                "portfolio_return": round(port, 4),
                "nifty_return": round(nifty, 4),
                "worst_holding": min(r, key=r.get),
                "worst_holding_return": round(min(r.values()), 4),
                "path": [round(float(v), 4) for v in (1 + pd.Series(path)).cumprod().values[::2]],
            }
        )
    sens = rate_hike_sensitivity(px)
    shock = sum(held[s] * sens.get(s, 0) for s in held)
    out.append(
        {
            "scenario": "rate_hike_50bp",
            "label": "RBI hikes repo rate (event study, 6 actual hikes)",
            "portfolio_excess_vs_nifty": round(shock, 4),
            "most_hurt": sorted(((s, round(sens[s], 4)) for s in held if s in sens), key=lambda x: x[1])[:3],
        }
    )
    return out
