"""Metric engine: computes the Evidence Catalog (docs/METRICS.md) for a stock and scores it.

Every number is computed by code from a named source. Each metric carries:
id, pillar, name, value, display, better (higher/lower/None), why (plain words),
research (citation), source, source_url, as_of, and optionally a sparkline series.
Metrics become citable fact cards for the agents (numbers never come from an LLM).

Each pillar lives in its own module under `pillars/`; this module runs them in order
(`compute`), turns the result into fact cards, and scores every stock against the universe.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from typing import TypeVar

import numpy as np

from ..data.cache import cached
from ..data.documents import TIER_MAJOR, TIER_OFFICIAL, Document, make_doc_id
from ..data.universe import UNIVERSE, get_stock
from ..errors import DATA_ERRORS
from .common import FIN_SECTORS, PILLARS, YF_URL, Metric, is_valid, yf_bundle
from .pillars.expectations import expectations_metrics
from .pillars.governance import governance_metrics
from .pillars.growth import growth_metrics
from .pillars.macro import macro_metrics
from .pillars.momentum import momentum_metrics
from .pillars.news import news_metrics
from .pillars.quality import quality_metrics
from .pillars.safety import safety_metrics
from .pillars.smart_money import smart_money_metrics
from .pillars.valuation import valuation_metrics

log = logging.getLogger(__name__)
T = TypeVar("T")  # whatever one pillar function returns


def compute(symbol: str) -> dict:
    stock = get_stock(symbol)
    sym = stock.symbol
    fin_sector = stock.sector in FIN_SECTORS
    b = yf_bundle(sym)
    info = b.get("info") or {}
    inc, bs, cf, q = b.get("financials"), b.get("balance_sheet"), b.get("cashflow"), b.get("quarterly_financials")
    yf_src = "yfinance (Yahoo Finance) financial statements"
    yf_url = YF_URL.format(stock.yf)
    fy_asof = str(inc.columns.max().date()) if inc is not None and not inc.empty else ""
    metrics: list[Metric] = []

    def add(**kw: object) -> None:
        metrics.append(Metric(**kw))

    def safe(name: str, fn: Callable[..., T], *args: object, default: T | None = None) -> T | None:
        """Run one pillar; if its data is too short or odd (e.g. a company listed a few weeks ago), skip that pillar
        and keep the other nine, instead of failing the whole analysis."""
        n = len(metrics)
        try:
            return fn(add, *args)
        except DATA_ERRORS as e:  # short or odd data: lookup, index, type, value or network errors
            del metrics[n:]  # drop half-finished metrics from the failed pillar
            skipped.append(name)
            log.info("[metrics] %s: %s pillar skipped: %r", sym, name, e)
            return default

    skipped: list[str] = []
    eps, fcf, ni, rev = safe("growth", growth_metrics, info, inc, bs, cf, q, yf_src, yf_url, fy_asof, default=(None,) * 4)
    cl, ebit = safe("quality", quality_metrics, fin_sector, info, inc, bs, cf, yf_src, yf_url, ni, rev, default=(None, None))
    safe("safety", safety_metrics, sym, fin_sector, info, inc, bs, cf, yf_src, yf_url, cl, ebit)
    close, px = valuation_metrics(add, sym, fin_sector, info, yf_url, eps, fcf)  # price is required for everything
    r_fallback = close.pct_change()
    last_date, r = safe("momentum", momentum_metrics, stock, close, px, default=(str(close.index[-1].date()), r_fallback))
    safe("smart_money", smart_money_metrics, stock, sym, info)
    safe("expectations", expectations_metrics, sym, b, info, yf_url, close)
    safe("governance", governance_metrics, sym, info, bs, yf_src, yf_url)
    safe("macro", macro_metrics, stock, sym, close, r)
    safe("news", news_metrics, stock, sym)

    return {
        "symbol": sym,
        "name": stock.name,
        "sector": stock.sector,
        "metrics": [m.to_dict() for m in metrics],
        "business_summary": info.get("longBusinessSummary"),
        "market_cap": info.get("marketCap"),
        "price": float(close.iloc[-1]),
        "price_date": last_date,
        "computed_at": time.time(),
        "skipped_pillars": skipped,
    }


def fact_documents(result: dict) -> list[Document]:
    """Turn metrics into citable, accepted fact cards for the evidence store."""
    docs = []
    for m in result["metrics"]:
        if m["display"] in ("—", "") or m["display"].startswith("—"):
            continue
        tier = TIER_OFFICIAL if m["source"].startswith("NSE") or "RBI" in m["source"] else TIER_MAJOR
        text = (
            f"{result['name']} {m['name']}: {m['display']}. {m['why']} "
            f"Source: {m['source']}" + (f", as of {m['as_of']}" if m.get("as_of") else "") + "."
        )
        docs.append(
            Document(
                doc_id=make_doc_id("fact", result["symbol"], m["id"], m["display"]),
                kind="fact",
                title=f"{result['name']}: {m['name']}",
                text=text,
                source=m["source"],
                url=m["source_url"],
                published=m.get("as_of", ""),
                tier=tier,
                tickers=[result["symbol"]],
                status="accepted",
            )
        )
    return docs


def compute_cached(symbol: str) -> dict:
    return cached("metrics", get_stock(symbol).symbol, 6 * 3600, lambda: compute(symbol))


def score_against_universe(res: dict) -> dict:
    """Percentiles + pillar scores for a stock outside the core universe, vs the 20 core stocks."""
    us = universe_scores()
    values: dict[str, list[float]] = {}
    better: dict[str, str] = {}
    for r in us["stocks"].values():
        for m in r["metrics"]:
            if m["better"] and is_valid(m["value"]):
                values.setdefault(m["id"], []).append(m["value"])
                better[m["id"]] = m["better"]
    for m in res["metrics"]:
        vals = values.get(m["id"])
        if vals and is_valid(m["value"]) and m["id"] in better:
            arr = np.array(vals)
            pctl = float((arr < m["value"]).mean() + 0.5 * (arr == m["value"]).mean())
            m["percentile"] = round(pctl if better[m["id"]] == "higher" else 1 - pctl, 3)
    res["pillars"] = _pillar_scores(res["metrics"])
    return res


def _load_universe() -> dict[str, dict]:
    results = {}
    for s in UNIVERSE:
        try:
            results[s.symbol] = compute_cached(s.symbol)
        except DATA_ERRORS as e:
            log.warning("metrics for %s failed: %r", s.symbol, e, exc_info=True)
    return results


def _assign_percentiles(results: dict[str, dict]) -> None:
    """Percentile of every metric across the universe, oriented so that 1.0 is always 'better'."""
    values: dict[str, dict[str, float]] = {}
    better: dict[str, str] = {}
    for sym, res in results.items():
        for m in res["metrics"]:
            if m["better"] and is_valid(m["value"]):
                values.setdefault(m["id"], {})[sym] = m["value"]
                better[m["id"]] = m["better"]
    for sym, res in results.items():
        for m in res["metrics"]:
            vals = values.get(m["id"])
            if vals and sym in vals and len(vals) >= 4:
                arr = np.array(list(vals.values()))
                pctl = float((arr < vals[sym]).mean() + 0.5 * (arr == vals[sym]).mean() - 0.5 / len(arr))
                m["percentile"] = round(pctl if better[m["id"]] == "higher" else 1 - pctl, 3)


def _pillar_scores(metrics: list[dict]) -> dict:
    """0-100 score per pillar = mean percentile of the pillar's metrics."""
    pillars = {}
    for pid, label, q in PILLARS:
        ps = [m["percentile"] for m in metrics if m["pillar"] == pid and m.get("percentile") is not None]
        pillars[pid] = {"label": label, "question": q, "score": round(100 * float(np.mean(ps))) if ps else None, "n": len(ps)}
    return pillars


def _average_pillars(results: list[dict]) -> dict[str, int]:
    scores: dict[str, list[int]] = {}
    for res in results:
        for pid, p in res["pillars"].items():
            if p["score"] is not None:
                scores.setdefault(pid, []).append(p["score"])
    return {p: round(float(np.mean(v))) for p, v in scores.items()}


def universe_scores() -> dict:
    """Pillar scores (0–100) for every stock: percentile of each metric across the universe."""

    def build() -> dict:
        results = _load_universe()
        _assign_percentiles(results)
        for res in results.values():
            res["pillars"] = _pillar_scores(res["metrics"])
        by_sector: dict[str, list[dict]] = {}
        for res in results.values():
            by_sector.setdefault(res["sector"], []).append(res)
        sector_avg = {sec: avg for sec, rs in by_sector.items() if (avg := _average_pillars(rs))}
        universe_avg = _average_pillars(list(results.values()))
        return {"stocks": results, "sector_avg": sector_avg, "universe_avg": universe_avg, "pillars": PILLARS, "computed_at": time.time()}

    return cached("universe_scores", "v1", 6 * 3600, build)
