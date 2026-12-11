"""Market and company data: the evidence catalogue, pillar scores, macro dashboard, smart money,
company story, the Road Ahead fan, and the beginner experiences (Time Machine, crash simulator)."""

from __future__ import annotations

import logging
from collections.abc import Callable

import pandas as pd
from fastapi import APIRouter, HTTPException, Response

from ..data import nse_extra as nse
from ..data.prices import benchmark_history, history
from ..data.universe import ensure, get_stock
from ..errors import DATA_ERRORS
from ..graph import runtime
from ..metrics.company import company_story
from ..metrics.engine import compute_cached, score_against_universe, universe_scores
from ..metrics.macro import macro_dashboard
from ..metrics.road import road_ahead

log = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["market"])

CASH_INFLATION = 1.055  # ~5.5% a year erodes idle cash in the Time Machine
NSE_LINKS = ("shareholding", "pit", "sast", "pledge", "deals")


def _known(symbol: str, lookup: Callable[[str], object] = ensure) -> None:
    """404 for a symbol that is neither covered nor NSE-listed."""
    try:
        lookup(symbol)
    except KeyError as e:
        raise HTTPException(404, str(e)) from e


def _pillar_meta(us: dict) -> list[dict]:
    return [{"id": p, "label": label, "question": q} for p, label, q in us["pillars"]]


@router.get("/metrics/{symbol}")
def metrics(symbol: str) -> dict:
    """The evidence catalogue for one stock, scored against the universe and its sector."""
    _known(symbol)
    us = universe_scores()
    res = us["stocks"].get(symbol.upper()) or score_against_universe(compute_cached(symbol))
    return {
        **res,
        "sector_avg": us["sector_avg"].get(res["sector"], us["universe_avg"]),
        "universe_avg": us["universe_avg"],
        "pillar_meta": _pillar_meta(us),
    }


@router.get("/scores")
def scores() -> dict:
    """0-100 pillar scores for every covered stock."""
    us = universe_scores()
    return {
        "stocks": [
            {
                "symbol": s,
                "name": r["name"],
                "sector": r["sector"],
                "price": r.get("price"),
                "market_cap": r.get("market_cap"),
                "pillars": {k: v["score"] for k, v in r.get("pillars", {}).items()},
            }
            for s, r in us["stocks"].items()
        ],
        "universe_avg": us["universe_avg"],
        "pillar_meta": _pillar_meta(us),
    }


@router.get("/macro")
def macro() -> dict:
    return macro_dashboard()


@router.get("/smart-money/{symbol}")
def smart_money(symbol: str) -> dict:
    """Shareholding, insider trades, SAST and bulk/block deals from official NSE filings."""
    sym = get_stock(symbol).symbol
    out: dict = {"symbol": sym, "links": {k: nse.nse_url(k, sym) for k in NSE_LINKS}}
    for key, fetch in (("shareholding", nse.shareholding), ("insider_trades", nse.insider_trades), ("sast", nse.sast)):
        try:
            out[key] = fetch(sym)[:40]
        except DATA_ERRORS as e:
            log.info("smart money %s for %s unavailable: %r", key, sym, e)
            out[key] = {"error": str(e)}
    try:
        deals = nse.large_deals()
    except DATA_ERRORS as e:
        log.info("bulk/block deals unavailable: %r", e)
        out["deals_today"] = {"error": str(e)}
        return out
    out["deals_today"] = [x for x in deals["bulk"] + deals["block"] if x["symbol"] == sym]
    out["deals_market"] = (deals["block"] + deals["bulk"])[:15]
    return out


@router.get("/logo/{symbol}", response_model=None)
def logo(symbol: str) -> Response:
    """The company's real logo (Wikimedia by ISIN → company website icon → Google favicon), cached on disk.
    404 when none is found; the UI then shows the initials badge."""
    from ..data.logos import cached_logo, resolve_in_background

    got = cached_logo(symbol)
    if got == "pending":  # never make the browser wait on Wikimedia: resolve in the background, client retries
        resolve_in_background(symbol)
        return Response(status_code=202, headers={"Retry-After": "3", "Cache-Control": "no-store"})
    if not got:
        raise HTTPException(404, "no logo found")
    data, ctype, source = got
    return Response(content=data, media_type=ctype, headers={"Cache-Control": "public, max-age=604800", "X-Logo-Source": source})


@router.get("/company/{symbol}")
def company(symbol: str) -> dict:
    _known(symbol)
    return company_story(symbol)


@router.get("/road/{symbol}")
def road(symbol: str) -> dict:
    """4-week probability fan, tilted by the desk's latest forecast for the stock."""
    _known(symbol, get_stock)
    h = runtime.HISTORY.get(symbol.upper())
    return road_ahead(symbol, h[-1]["final_prob"] if h else None)


def _gold_series(start: str) -> pd.Series | None:
    try:
        close = history("GOLDBEES.NS", "max")["Close"].loc[start:]
    except DATA_ERRORS as e:
        log.info("gold series unavailable: %r", e)
        return None
    return drop_misprints(close)


def drop_misprints(close: pd.Series, window: int = 11, limit: float = 2.0) -> pd.Series:
    """Remove isolated vendor misprints: a single tick more than `limit`x above or below the median of its neighbours
    (e.g. a gold ETF quoted at 2% of its price for one day). Genuine market moves are never that far from every
    neighbouring day, so they are kept exactly as reported."""
    close = close[close > 0]
    med = close.rolling(window, center=True, min_periods=1).median()
    ratio = close / med
    return close[(ratio < limit) & (ratio > 1 / limit)]


@router.get("/timemachine")
def time_machine(start: str = "2015-01-01", amount: float = 10000, fd_rate: float = 0.065) -> dict:
    """Grow `amount` from `start` in NIFTY 50 vs Gold (GOLDBEES ETF) vs a fixed deposit."""
    nifty = benchmark_history("max")["Close"].loc[start:]
    gold = _gold_series(start)
    idx = nifty.index[::5]
    years = (idx - idx[0]).days / 365.25
    rows = []
    for i, d in enumerate(idx):
        row = {
            "date": str(d.date()),
            "nifty": round(amount * float(nifty.loc[d] / nifty.iloc[0]), 2),
            "fd": round(amount * (1 + fd_rate) ** years[i], 2),
            "cash_real": round(amount / (CASH_INFLATION ** years[i]), 2),
        }
        if gold is not None and not gold.empty:
            g = gold.loc[:d]
            if len(g):
                row["gold"] = round(amount * float(g.iloc[-1] / gold.iloc[0]), 2)
        rows.append(row)
    daily = nifty.pct_change().dropna()
    drawdown = nifty / nifty.cummax() - 1
    return {
        "series": rows,
        "nifty_cagr": round(float((nifty.iloc[-1] / nifty.iloc[0]) ** (1 / max(years[-1], 0.1)) - 1), 4),
        "worst_drawdown": round(float(drawdown.min()), 4),
        "worst_drawdown_date": str(drawdown.idxmin().date()),
        "best_day": round(float(daily.max()), 4),
        "worst_day": round(float(daily.min()), 4),
    }


@router.get("/crash-sim")
def crash_sim(amount: float = 100000) -> dict:
    """NIFTY path through the 2020 COVID crash and recovery, for the 'Know yourself' station."""
    n = benchmark_history("max")["Close"].loc["2020-01-15":"2021-03-31"]
    series = [{"date": str(d.date()), "value": round(amount * float(v / n.iloc[0]), 0)} for d, v in n.items()]
    return {
        "series": series,
        "bottom_date": str(n.idxmin().date()),
        "bottom_value": round(amount * float(n.min() / n.iloc[0])),
        "end_value": round(amount * float(n.iloc[-1] / n.iloc[0])),
    }
