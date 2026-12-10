"""Forecasts for the universe, the model card, and the risk-managed paper portfolio."""

from __future__ import annotations

import logging

from fastapi import APIRouter

from ..config import DISCLOSURE
from ..data.universe import UNIVERSE
from ..errors import DATA_ERRORS
from ..graph import runtime
from ..ml import forecaster
from ..risk.portfolio import build_portfolio
from .schemas import PortfolioReq

log = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["forecasts"])


@router.get("/forecast/all")
def forecast_all() -> dict:
    """ML probability for every covered stock, plus the desk's final probability where a run exists."""
    panel = runtime.latest_panel()
    out = []
    for s in UNIVERSE:
        try:
            p = forecaster.predict(s.symbol, panel)
        except DATA_ERRORS as e:  # live features or model unavailable for this stock
            log.info("no forecast for %s: %r", s.symbol, e)
            out.append({**s.to_dict(), "error": str(e)})
            continue
        last = runtime.HISTORY.get(s.symbol, [None])[-1]
        out.append(
            {
                **s.to_dict(),
                "prob_ml": p["prob_beat_index"],
                "prob_final": last["final_prob"] if last else None,
                "drivers": p["drivers"][:3],
                "as_of": p["as_of"],
            }
        )
    return {"forecasts": out}


@router.get("/forecast/metrics")
def forecast_metrics() -> dict:
    """The model card: out-of-sample Brier score, AUC and reliability."""
    b = forecaster.load()
    return {"metrics": b["metrics"], "trained_until": b["trained_until"], "features": b["features"]}


def _probabilities() -> dict[str, float]:
    """Latest desk probability per stock, falling back to the ML model where no run exists yet."""
    panel = runtime.latest_panel()
    probs = {}
    for s in UNIVERSE:
        last = runtime.HISTORY.get(s.symbol)
        if last:
            probs[s.symbol] = last[-1]["final_prob"]
            continue
        try:
            probs[s.symbol] = forecaster.predict(s.symbol, panel)["prob_beat_index"]
        except DATA_ERRORS as e:  # live features or model unavailable for this stock
            log.info("%s left out of the portfolio: %r", s.symbol, e)
    return probs


@router.post("/portfolio")
def portfolio(req: PortfolioReq) -> dict:
    probs = _probabilities()
    res = build_portfolio(probs, req.profile, req.capital)
    res["forecasts_used"] = probs
    res["disclosure"] = DISCLOSURE
    return res
