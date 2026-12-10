"""Governance pillar: can I trust the people running it?"""

from __future__ import annotations

import logging
import re

import pandas as pd

from ...data import nse_extra as nse
from ...data.official import nse_announcements
from ...errors import DATA_ERRORS
from ..common import AddMetric, fmt_pct, statement_row

log = logging.getLogger(__name__)


def governance_metrics(add: AddMetric, sym: str, info: dict, bs: pd.DataFrame | None, yf_src: str, yf_url: str) -> None:
    """Pillar 10: can I trust the people running it?"""
    try:
        acts = nse.corporate_actions(sym)
        divs = [a for a in acts if "dividend" in (a.get("subject") or "").lower()]
        years = {str(a.get("ex_date", ""))[-4:] for a in divs if a.get("ex_date")}
        add(
            id="dividend_record",
            pillar="governance",
            name="Dividend record (years with a dividend, recent filings)",
            value=float(len(years)),
            display=f"{len(years)} years · latest: {divs[0]['subject'] if divs else 'none'}",
            better="higher",
            why="Consistent dividends signal real cash and shareholder-friendly management.",
            research="Dividend smoothing (Lintner 1956)",
            source="NSE corporate actions",
            source_url=nse.nse_url("actions", sym),
        )
    except DATA_ERRORS:
        log.debug("NSE corporate actions unavailable for %s", sym, exc_info=True)
    sh = statement_row(bs, "Ordinary Shares Number", "Share Issued")
    if sh is not None and len(sh.dropna()) >= 2:
        s = sh.dropna()
        v = float(s.iloc[-1] / s.iloc[0] - 1)
        add(
            id="dilution",
            pillar="governance",
            name=f"Share count change ({s.index[0].year}–{s.index[-1].year})",
            value=v,
            display=fmt_pct(v, 2),
            better="lower",
            why="New shares shrink your slice; buybacks grow it.",
            research="Issuers underperform (Loughran & Ritter 1995)",
            source=yf_src,
            source_url=yf_url,
        )
    pr = info.get("payoutRatio")
    add(
        id="payout",
        pillar="governance",
        name="Dividend payout ratio",
        value=pr,
        display=fmt_pct(pr),
        why="Share of profit paid out as dividends.",
        research="Payout policy",
        source="yfinance quote summary",
        source_url=yf_url,
    )
    try:
        asm = nse.surveillance()
        on = sym in asm
        add(
            id="surveillance",
            pillar="governance",
            name="On NSE surveillance (ASM) list",
            value=1.0 if on else 0.0,
            display="YES: exchange flagged unusual activity" if on else "No",
            better="lower",
            why="The exchange puts stocks with unusual price/volume moves under extra surveillance.",
            research="Exchange surveillance for manipulation",
            source="NSE ASM report",
            source_url=nse.nse_url("asm", sym),
            flag="bad" if on else "good",
        )
    except DATA_ERRORS:
        log.debug("NSE surveillance list unavailable", exc_info=True)
    try:
        anns = nse_announcements(sym, limit=40)
        red = [a for a in anns if re.search(r"auditor|resign|cessation|sebi|penalt|show cause|forensic", a.text + a.title, re.I)]
        add(
            id="red_flag_filings",
            pillar="governance",
            name="Red-flag filings (auditor/resignation/regulator mentions)",
            value=float(len(red)),
            display=f"{len(red)} of last {len(anns)} filings" + (f": {red[0].title[:60]}" if red else ""),
            better="lower",
            why="Auditor changes, key resignations and regulator actions are classic warning signs.",
            research="Governance red flags; tunnelling (Johnson et al. 2000)",
            source="NSE corporate announcements",
            source_url=nse.nse_url("results", sym),
            flag="warn" if len(red) >= 3 else None,
        )
    except DATA_ERRORS:
        log.debug("NSE announcements unavailable for %s", sym, exc_info=True)
