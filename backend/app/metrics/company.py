"""'Meet the company': basics and history, every fact sourced (yfinance profile, NSE listing list, NSE filings, prices).

A plain-language intro is written by Claude from the sourced profile text only (no outside knowledge).
"""

from __future__ import annotations

import logging
import re

from pydantic import BaseModel, Field

from ..data.cache import cached
from ..data.listing import EQUITY_LIST_URL, equities
from ..data.official import nse_announcements
from ..data.prices import stock_history
from ..data.universe import get_stock
from ..errors import DATA_ERRORS
from ..llm import call_structured, llm_available
from .common import yf_bundle

log = logging.getLogger(__name__)


class CompanyIntro(BaseModel):
    plain_intro: str = Field(description="2 short sentences a 15-year-old understands: what the company does")
    how_it_makes_money: str = Field(description="1 sentence")
    everyday_example: str = Field(description="1 sentence: where an ordinary Indian might meet this company in daily life")


def _relatable(mcap: float | None) -> str:
    if not mcap:
        return ""
    cr = mcap / 1e7
    lakh_cr = cr / 1e5
    per_person = mcap / 1.45e9  # ~145 crore people
    return f"₹{lakh_cr:,.2f} lakh crore, about ₹{per_person:,.0f} for every person in India"


def company_story(symbol: str) -> dict:
    stock = get_stock(symbol)

    def build() -> dict:

        info = yf_bundle(stock.symbol).get("info") or {}
        summary = info.get("longBusinessSummary") or ""
        founded = re.search(r"(?:founded|incorporated|established) in (\d{4})", summary, re.I)
        hq = re.search(r"(?:headquartered|based) in ([A-Z][A-Za-z .,]+?)(?:\.|,? India)", summary)
        try:
            row = next((r for r in equities() if r["symbol"] == stock.symbol), {})
        except DATA_ERRORS:  # the listing date is an optional detail of the story
            log.info("NSE equity list unavailable; story without a listing date", exc_info=True)
            row = {}
        listed = row.get("listed", "")
        close = stock_history(stock.symbol, "max")["Close"]
        monthly = close.resample("ME").last().dropna()
        dd = close / close.cummax() - 1
        bottom = dd.idxmin()
        ath = close.idxmax()
        first = monthly.index[0]
        moments = [
            {"date": str(first.date()), "label": "Price history starts", "value": float(monthly.iloc[0])},
            {"date": str(bottom.date()), "label": f"Worst fall: {dd.min():.0%} from its peak", "value": float(close.loc[bottom])},
            {"date": str(ath.date()), "label": "All-time high", "value": float(close.loc[ath])},
        ]
        growth = float(close.iloc[-1] / monthly.iloc[0])
        years = max(1.0, (close.index[-1] - first).days / 365.25)
        try:
            anns = nse_announcements(stock.symbol, limit=12)
        except DATA_ERRORS:
            log.debug("NSE announcements unavailable for %s", stock.symbol, exc_info=True)
            anns = []
        milestones = [
            {"date": a.published[:10], "title": a.title.split(": ", 1)[-1], "text": a.text[:220], "url": a.url} for a in anns if a.text
        ][:6]
        intro = None
        if llm_available() and summary:
            intro = call_structured(
                CompanyIntro,
                "Explain a company to a first-time investor using ONLY the profile text "
                "given. No numbers that are not in the text. Simple words.",
                f"Company: {stock.name}\nProfile (source: Yahoo Finance):\n{summary[:2500]}",
                agent="company_intro",
                max_tokens=400,
            )
        return {
            "symbol": stock.symbol,
            "name": info.get("longName") or stock.name,
            "sector": info.get("sector") or stock.sector,
            "industry": info.get("industry"),
            "summary": summary,
            "intro": intro.model_dump()
            if intro
            else {"plain_intro": ". ".join(summary.split(". ")[:2]) + ".", "how_it_makes_money": "", "everyday_example": ""},
            "facts": {
                "founded": founded.group(1) if founded else None,
                "headquarters": hq.group(1).strip() if hq else ", ".join(x for x in (info.get("city"), info.get("state")) if x) or None,
                "employees": info.get("fullTimeEmployees"),
                "website": info.get("website"),
                "listed_on_nse": listed or None,
                "isin": row.get("isin"),
                "market_cap": info.get("marketCap"),
                "market_cap_relatable": _relatable(info.get("marketCap")),
            },
            "journey": {
                "series": [{"date": str(d.date()), "close": round(float(v), 2)} for d, v in monthly.items()],
                "moments": moments,
                "growth_multiple": round(growth, 2),
                "years": round(years, 1),
                "cagr": round(growth ** (1 / years) - 1, 4),
            },
            "milestones": milestones,
            "sources": {
                "profile": f"https://finance.yahoo.com/quote/{stock.yf}/profile",
                "listing": EQUITY_LIST_URL,
                "prices": f"https://finance.yahoo.com/quote/{stock.yf}/history",
                "filings": f"https://www.nseindia.com/get-quotes/equity?symbol={stock.symbol}",
            },
        }

    return cached("company_story", stock.symbol, 86400, build)
