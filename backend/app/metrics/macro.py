"""Market-wide macro dashboard: the 'economy weather map'."""

from __future__ import annotations

import logging
import re

from ..data import nse_extra as nse
from ..data.cache import cached
from ..data.official import rbi_press_releases
from ..data.prices import history
from ..errors import DATA_ERRORS

log = logging.getLogger(__name__)

TILES = [
    ("^INDIAVIX", "India VIX", "Market fear gauge. Above ~20 = stormy, below ~14 = calm.", "Whaley (2000)", (14, 20), True),
    ("INR=X", "USD / INR", "A weaker rupee helps exporters (IT, pharma), hurts importers.", "Currency exposure", None, None),
    ("BZ=F", "Brent crude ($)", "Higher oil hurts fuel users and inflation; helps producers.", "Jones & Kaul (1996)", None, True),
    ("GOLDBEES.NS", "Gold (GOLDBEES ETF)", "Gold rises when people seek safety.", "Safe-haven demand", None, None),
    ("^NSEI", "NIFTY 50", "India's 50 largest companies.", "Benchmark", None, False),
]


def _repo_rate() -> dict:
    """Find the latest policy repo rate stated in RBI press releases (no hard-coded number)."""
    for d in rbi_press_releases(60):
        m = re.search(r"policy repo rate[^.]{0,80}?(\d+(?:\.\d+)?)\s*(?:per cent|%)", d.text + " " + d.title, re.I)
        if m:
            return {"value": float(m.group(1)), "source": d.title, "url": d.url, "date": d.published}
    return {
        "value": None,
        "source": "Not found in recent RBI releases; check RBI website",
        "url": "https://www.rbi.org.in/Scripts/BS_PressReleaseDisplay.aspx",
        "date": "",
    }


def macro_dashboard() -> dict:
    def build() -> dict:
        tiles = []
        for code, label, why, research, bands, high_is_bad in TILES:
            try:
                s = history(code, "2y")["Close"].dropna()
                last, m1, y1 = float(s.iloc[-1]), float(s.iloc[-1] / s.iloc[-22] - 1), float(s.iloc[-1] / s.iloc[-252] - 1)
                weather = "sunny"
                if bands:
                    weather = "sunny" if last < bands[0] else "cloudy" if last < bands[1] else "storm"
                elif high_is_bad is True:
                    weather = "storm" if m1 > 0.08 else "cloudy" if m1 > 0.03 else "sunny"
                elif high_is_bad is False:
                    weather = "sunny" if m1 > 0.01 else "storm" if m1 < -0.05 else "cloudy"
                tiles.append(
                    {
                        "code": code,
                        "label": label,
                        "last": round(last, 2),
                        "chg_1m": round(m1, 4),
                        "chg_1y": round(y1, 4),
                        "why": why,
                        "research": research,
                        "weather": weather,
                        "series": [round(float(v), 2) for v in s.iloc[-120::2].values],
                        "source": f"yfinance {code}",
                        "source_url": f"https://finance.yahoo.com/quote/{code}",
                    }
                )
            except DATA_ERRORS as e:
                log.info("macro tile %s unavailable: %r", code, e)
                tiles.append({"code": code, "label": label, "error": str(e)})
        out = {"tiles": tiles, "repo_rate": _repo_rate()}
        try:
            out["nse"] = nse.indices()
        except DATA_ERRORS as e:
            log.info("NSE indices unavailable: %r", e)
            out["nse"] = {"error": str(e)}
        try:
            out["fii_dii"] = nse.fii_dii()
        except DATA_ERRORS as e:
            log.info("FII/DII flows unavailable: %r", e)
            out["fii_dii"] = [{"error": str(e)}]
        try:
            out["rbi_releases"] = [{"title": d.title, "url": d.url, "date": d.published} for d in rbi_press_releases(6)]
        except DATA_ERRORS:
            log.info("RBI press releases unavailable", exc_info=True)
            out["rbi_releases"] = []
        return out

    return cached("macro", "dash", 1800, build)
