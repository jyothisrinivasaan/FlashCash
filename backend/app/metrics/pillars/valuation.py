"""Valuation pillar: am I paying a fair price?"""

from __future__ import annotations

import math

import pandas as pd

from ...data.prices import stock_history
from ..common import AddMetric, fmt_num, fmt_pct, is_valid, last_value
from ..scores import pe_band


def valuation_metrics(
    add: AddMetric, sym: str, fin_sector: bool, info: dict, yf_url: str, eps: pd.Series | None, fcf: pd.Series | None
) -> tuple[pd.Series, pd.DataFrame]:
    """Pillar 4: am I paying a fair price?"""
    px = stock_history(sym, "10y")
    close = px["Close"]
    for key, val, name, why, res, lower_is_better in (
        (
            "pe",
            info.get("trailingPE"),
            "P/E (trailing)",
            "₹ you pay for every ₹1 of yearly profit.",
            "Value effect (Basu 1977; Fama & French 1992)",
            True,
        ),
        ("fwd_pe", info.get("forwardPE"), "P/E (forward)", "Price vs next year's expected profit.", "Fama & French (1992)", True),
        (
            "peg",
            info.get("trailingPegRatio") or info.get("pegRatio"),
            "PEG ratio",
            "P/E adjusted for growth. Around 1 is often called fair.",
            "Peter Lynch heuristic",
            True,
        ),
        (
            "pb",
            info.get("priceToBook"),
            "Price to book (P/B)",
            "Price vs the net assets on the books.",
            "HML value factor (Fama & French 1993)",
            True,
        ),
        (
            "ev_ebitda",
            None if fin_sector else info.get("enterpriseToEbitda"),
            "EV / EBITDA",
            "Whole-company price vs operating profit.",
            "Loughran & Wellman (2011)",
            True,
        ),
        (
            "ps",
            info.get("priceToSalesTrailing12Months") or info.get("enterpriseToRevenue"),
            "Price to sales",
            "Price vs yearly sales.",
            "Relative valuation",
            True,
        ),
    ):
        add(
            id=key,
            pillar="valuation",
            name=name,
            value=val if is_valid(val) and val > 0 else None,
            display=fmt_num(val, 1) + ("×" if is_valid(val) else ""),
            better="lower" if lower_is_better else "higher",
            why=why,
            research=res,
            source="yfinance quote summary",
            source_url=yf_url,
        )
    dy = info.get("dividendYield")
    if is_valid(dy):
        dy = dy / 100 if dy > 1 else dy
    add(
        id="div_yield",
        pillar="valuation",
        name="Dividend yield",
        value=dy,
        display=fmt_pct(dy, 2),
        better="higher",
        why="Yearly cash dividend as % of price.",
        research="Dividend-yield predictability (Fama & French 1988)",
        source="yfinance quote summary",
        source_url=yf_url,
    )
    pe = info.get("trailingPE")
    if is_valid(pe) and pe > 0:
        ey = 1 / pe
        add(
            id="earnings_yield",
            pillar="valuation",
            name="Earnings yield (1 ÷ P/E)",
            value=ey,
            display=fmt_pct(ey, 2),
            better="higher",
            why="Profit per ₹100 invested at today's price, comparable with an FD rate (~6.5%).",
            research="Earnings-yield vs bond-yield comparison (with caveats)",
            source="computed from yfinance P/E",
            source_url=yf_url,
        )
    fcf_last, mcap = last_value(fcf), info.get("marketCap")
    if is_valid(fcf_last) and is_valid(mcap) and mcap:
        v = fcf_last / mcap
        add(
            id="fcf_yield",
            pillar="valuation",
            name="Free cash flow yield",
            value=v,
            display=fmt_pct(v, 2),
            better="higher",
            why="Spare cash generated per ₹100 of market value.",
            research="Cash-flow yield as a value measure",
            source="computed from yfinance",
            source_url=yf_url,
        )
    band = pe_band(close, eps)
    if band:
        add(
            id="pe_band",
            pillar="valuation",
            name="P/E vs its own history (percentile)",
            value=band["percentile"],
            display=f"{band['percentile'] * 100:.0f}th pct · now {band['now']:.1f}× (range {band['min']:.0f}–{band['max']:.0f}×)",
            better="lower",
            why="Is it expensive compared with its own past? High percentile = pricier than usual.",
            research="Valuation multiples mean-revert (Campbell & Shiller 1998)",
            source="computed: price ÷ annual EPS (yfinance)",
            source_url=yf_url,
            series=band["series"],
            flag="good" if band["percentile"] < 0.35 else "warn" if band["percentile"] < 0.75 else "bad",
        )
    tgt = info.get("targetMeanPrice")
    if is_valid(tgt):
        v = tgt / float(close.iloc[-1]) - 1
        add(
            id="target_upside",
            pillar="valuation",
            name="Analyst target upside",
            value=v,
            display=fmt_pct(v),
            better="higher",
            why="Gap between today's price and the average analyst target. Targets are often optimistic.",
            research="Analyst targets are biased upward (Bradshaw 2002)",
            source="yfinance analyst estimates",
            source_url=yf_url,
        )
    if is_valid(info.get("trailingEps")) and is_valid(info.get("bookValue")) and info["trailingEps"] > 0 and info["bookValue"] > 0:
        gn = math.sqrt(22.5 * info["trailingEps"] * info["bookValue"])
        v = float(close.iloc[-1]) / gn - 1
        add(
            id="graham",
            pillar="valuation",
            name="Price vs Graham number",
            value=v,
            display=f"{fmt_pct(v)} (Graham no. ₹{gn:,.0f})",
            better="lower",
            why="Benjamin Graham's conservative fair-value estimate. Positive = price above it.",
            research="Graham, The Intelligent Investor",
            source="computed from yfinance EPS & book value",
            source_url=yf_url,
        )
    return close, px
