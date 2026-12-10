"""Discovery: answer 'which companies…' questions with evidence, never with tips.

- new_listings: most recently listed companies (NSE official listing dates) + return since listing
- pillar screens over the core universe: quality, value, momentum, safety, growth, smart money
"""

from __future__ import annotations

import logging

import pandas as pd

from ..data.cache import cached
from ..data.listing import EQUITY_LIST_URL, equities
from ..data.prices import history
from ..errors import DATA_ERRORS

log = logging.getLogger(__name__)

SCREENS = {
    "top_quality": ("quality", "Highest business quality (ROE, margins, cash conversion, F-score)"),
    "cheapest": ("valuation", "Cheapest on valuation (P/E, P/B, P/E vs own history, yields)"),
    "best_momentum": ("momentum", "Strongest price momentum and risk profile"),
    "safest": ("safety", "Safest balance sheets (debt, coverage, pledges, distress scores)"),
    "growth": ("growth", "Fastest growth (revenue, profit, EPS, cash-flow CAGR)"),
    "smart_money": ("smart_money", "Most 'smart money' support (promoters, insiders, big holders)"),
}


def new_listings(n: int = 10) -> dict:
    def build() -> dict:
        rows = [
            r
            for r in equities()
            if r.get("series") in ("EQ", "BE", "")
            and not r["symbol"].endswith(("-RE", "-RE1", "-RE2"))
            and "rights" not in r["name"].lower()
        ]
        for r in rows:
            r["_d"] = pd.to_datetime(r["listed"], format="%d-%b-%Y", errors="coerce")
        rows = sorted([r for r in rows if pd.notna(r["_d"])], key=lambda r: r["_d"], reverse=True)[: n + 6]
        out = []
        for r in rows:
            item = {"symbol": r["symbol"], "name": r["name"], "listed": str(r["_d"].date()), "isin": r["isin"]}
            try:
                c = history(f"{r['symbol']}.NS", "max")["Close"]
                item["since_listing"] = round(float(c.iloc[-1] / c.iloc[0] - 1), 4)
                item["price"] = round(float(c.iloc[-1]), 2)
                item["days"] = int((c.index[-1] - c.index[0]).days)
                dd = c / c.cummax() - 1
                item["worst_fall"] = round(float(dd.min()), 4)
            except DATA_ERRORS:
                log.debug("listing history unavailable for %s", r["symbol"], exc_info=True)
                item["since_listing"] = None
            out.append(item)
            if len(out) >= n:
                break
        return out

    note = (
        "New listings have very short price histories, few analyst reports and often big swings after listing. "
        "Being new says nothing about being a good investment. Tap any company to have the desk research it."
    )
    try:
        items = cached("new_listings", str(n), 6 * 3600, build)
    except DATA_ERRORS:
        log.warning("NSE equity list unavailable; no new-listings screen", exc_info=True)
        items, note = [], "NSE's official list of companies did not respond just now. Please try again in a minute."
    return {"kind": "new_listings", "title": "The newest companies on NSE", "items": items, "source": EQUITY_LIST_URL, "note": note}


def pillar_screen(key: str, n: int = 6) -> dict:
    from ..metrics.engine import universe_scores

    pillar, label = SCREENS.get(key, SCREENS["top_quality"])
    us = universe_scores()
    ranked = sorted(
        ((s, r) for s, r in us["stocks"].items() if r["pillars"].get(pillar, {}).get("score") is not None),
        key=lambda x: -x[1]["pillars"][pillar]["score"],
    )[:n]
    items = []
    for s, r in ranked:
        top = sorted(
            [m for m in r["metrics"] if m["pillar"] == pillar and m.get("percentile") is not None], key=lambda m: -m["percentile"]
        )[:3]
        items.append(
            {
                "symbol": s,
                "name": r["name"],
                "sector": r["sector"],
                "score": r["pillars"][pillar]["score"],
                "pillars": {k: v["score"] for k, v in r["pillars"].items()},
                "why": [{"name": m["name"], "display": m["display"].split(" · ")[0], "url": m["source_url"]} for m in top],
            }
        )
    return {
        "kind": "pillar",
        "pillar": pillar,
        "title": label,
        "items": items,
        "note": "Ranked among India's 20 largest companies by our evidence scores. This ranks evidence, not future returns. "
        "Tap a company for the full debate and odds.",
    }
