"""Macro and sector pillar: what is the economy doing to it?"""

from __future__ import annotations

import logging

import pandas as pd

from ...data.cache import cached
from ...data.prices import benchmark_history, history
from ...data.universe import Stock
from ...errors import DATA_ERRORS
from ...risk.portfolio import rate_hike_sensitivity
from ..common import AddMetric, fmt_pct

log = logging.getLogger(__name__)


def macro_metrics(add: AddMetric, stock: Stock, sym: str, close: pd.Series, r: pd.Series) -> None:
    """Pillar 9: how exposed is it to rates, currency and crude?"""
    try:
        sens = cached("rate_sens", "all", 86400, rate_hike_sensitivity)
        v = sens.get(sym)
        add(
            id="rate_sensitivity",
            pillar="macro",
            name="Reaction to RBI rate hikes (avg 5-day excess return)",
            value=v,
            display=fmt_pct(v, 2),
            better="higher",
            why="How this stock moved vs NIFTY in the 5 days after 6 real RBI hikes (2022–23).",
            research="Monetary-policy surprises move stocks (Bernanke & Kuttner 2005); event-study method",
            source="computed from yfinance prices + RBI policy dates",
            source_url="https://www.rbi.org.in/Scripts/BS_PressReleaseDisplay.aspx",
        )
    except DATA_ERRORS:
        log.debug("rate-hike sensitivity unavailable", exc_info=True)
    sector_idx = {
        "Banking": "^NSEBANK",
        "IT": "^CNXIT",
        "FMCG": "^CNXFMCG",
        "Pharma": "^CNXPHARMA",
        "Auto": "^CNXAUTO",
        "Metals": "^CNXMETAL",
        "Realty": "^CNXREALTY",
        "Energy": "^CNXENERGY",
        "NBFC": "^CNXFIN",
    }.get(stock.sector)
    if sector_idx:
        try:
            si = history(sector_idx, "2y")["Close"]
            nm = benchmark_history("10y")["Close"].reindex(si.index).ffill()
            v = float(si.iloc[-1] / si.iloc[-64] - 1 - (nm.iloc[-1] / nm.iloc[-64] - 1))
            add(
                id="sector_strength",
                pillar="macro",
                name=f"{stock.sector} sector vs NIFTY (3 months)",
                value=v,
                display=fmt_pct(v),
                better="higher",
                why="Is the whole industry in or out of favour?",
                research="Industry momentum (Moskowitz & Grinblatt 1999)",
                source=f"yfinance sector index {sector_idx}",
                source_url=f"https://finance.yahoo.com/quote/{sector_idx}",
            )
        except DATA_ERRORS:
            log.debug("sector index %s unavailable", sector_idx, exc_info=True)

    for code, label, why in (
        ("INR=X", "USD/INR", "Exporters (IT, pharma) tend to gain when the rupee weakens; importers lose."),
        ("BZ=F", "Brent crude", "Oil prices hit fuel users (paints, auto, aviation) and help producers."),
    ):
        try:
            f = history(code, "2y")["Close"].reindex(close.index).ffill().pct_change()
            rr2 = r.iloc[-252:]
            ff = f.reindex(rr2.index).fillna(0)
            corr = float(rr2.corr(ff))
            add(
                id=f"sens_{code[:3].lower()}",
                pillar="macro",
                name=f"Sensitivity to {label} (1-year correlation)",
                value=corr,
                display=f"{corr:+.2f}",
                why=why,
                research="Currency & oil exposure of equities (Jones & Kaul 1996)",
                source=f"computed from yfinance {code}",
                source_url=f"https://finance.yahoo.com/quote/{code}",
            )
        except DATA_ERRORS:
            log.debug("%s history unavailable", code, exc_info=True)
