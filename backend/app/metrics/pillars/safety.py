"""Safety pillar: can it survive bad times? Balance-sheet strength, distress scores, promoter pledges."""

from __future__ import annotations

import logging

import pandas as pd

from ...data import nse_extra as nse
from ...errors import DATA_ERRORS
from ..common import AddMetric, fmt_num, fmt_pct, is_valid, last_value, statement_row
from ..scores import altman_z, beneish_m

log = logging.getLogger(__name__)


def _distress_metrics(
    add: AddMetric,
    fin_sector: bool,
    inc: pd.DataFrame | None,
    bs: pd.DataFrame | None,
    cf: pd.DataFrame | None,
    info: dict,
    yf_src: str,
    yf_url: str,
) -> None:
    """Altman Z (bankruptcy risk) and Beneish M (earnings manipulation); not meaningful for lenders."""
    if not fin_sector:
        z = altman_z(inc, bs, info)
        if z is not None:
            add(
                id="altman_z",
                pillar="safety",
                name="Altman Z-score",
                value=z,
                display=fmt_num(z),
                better="higher",
                why="Bankruptcy-risk score: above 3 safe, 1.8–3 grey zone, below 1.8 distress.",
                research="Altman (1968)",
                source=yf_src,
                source_url=yf_url,
                flag="good" if z > 3 else "warn" if z > 1.8 else "bad",
            )
        m = beneish_m(inc, bs, cf)
        if m is not None:
            add(
                id="beneish_m",
                pillar="safety",
                name="Beneish M-score",
                value=m,
                display=fmt_num(m),
                better="lower",
                why="Earnings-manipulation risk: above −1.78 suggests possible manipulation.",
                research="Beneish (1999)",
                source=yf_src,
                source_url=yf_url,
                flag="good" if m < -2.22 else "warn" if m < -1.78 else "bad",
            )


def _nse_safety_metrics(add: AddMetric, sym: str) -> None:
    """Promoter pledging / encumbrance and the latest credit-rating action, from NSE disclosures."""
    try:
        pl = nse.pledge(sym)
        if pl:
            v = (pl.get("pledged_pct_of_promoter") or 0) / 100
            add(
                id="promoter_pledge",
                pillar="safety",
                name="Promoter shares pledged",
                value=v,
                display=fmt_pct(v, 2),
                better="lower",
                why="Owners borrowing against their shares. In a fall, lenders may force-sell.",
                research="Insider pledging raises crash risk (Dou, Masulis & Zein 2019)",
                source="NSE pledged data",
                source_url=nse.nse_url("pledge", sym),
                as_of=pl.get("as_of", ""),
                flag="good" if v < 0.01 else "warn" if v < 0.2 else "bad",
            )
            enc = (pl.get("encumbered_pct") or 0) / 100
            add(
                id="encumbered",
                pillar="safety",
                name="Promoter shares encumbered (incl. NDU)",
                value=enc,
                display=fmt_pct(enc, 2),
                better="lower",
                why="All promoter shares tied up as collateral in any form.",
                research="Dou, Masulis & Zein (2019)",
                source="NSE pledged data",
                source_url=nse.nse_url("pledge", sym),
                as_of=pl.get("as_of", ""),
            )
    except DATA_ERRORS:
        log.debug("NSE pledge data unavailable for %s", sym, exc_info=True)
    try:
        cr = nse.credit_ratings(sym)
        if cr:
            last = cr[0]
            act = (last.get("action") or "").lower()
            add(
                id="credit_rating",
                pillar="safety",
                name=f"Credit rating ({last.get('agency')})",
                value=None,
                display=f"{last.get('rating')} · {last.get('action')} · {last.get('outlook') or ''}".strip(" ·"),
                why="A professional agency's view of how safe the company's debt is.",
                research="Downgrades are followed by negative returns (Holthausen & Leftwich 1986)",
                source="NSE credit rating disclosures",
                source_url=nse.nse_url("ratings", sym),
                as_of=last.get("date", ""),
                flag="bad" if "downgrad" in act else "good" if "upgrad" in act else None,
            )
    except DATA_ERRORS:
        log.debug("NSE credit ratings unavailable for %s", sym, exc_info=True)


def safety_metrics(
    add: AddMetric,
    sym: str,
    fin_sector: bool,
    info: dict,
    inc: pd.DataFrame | None,
    bs: pd.DataFrame | None,
    cf: pd.DataFrame | None,
    yf_src: str,
    yf_url: str,
    cl: pd.Series | None,
    ebit: pd.Series | None,
) -> None:
    """Pillar 3: can it survive bad times (leverage, liquidity, distress scores)?"""
    de = info.get("debtToEquity")
    de = de / 100 if is_valid(de) else None
    add(
        id="debt_equity",
        pillar="safety",
        name="Debt to equity",
        value=de,
        display=fmt_num(de),
        better="lower",
        why="How much it borrows for every ₹1 the owners put in."
        + (" (Banks borrow by design: compare with peers.)" if fin_sector else ""),
        research="Leverage raises distress risk",
        source="yfinance quote summary",
        source_url=yf_url,
        flag=None if de is None or fin_sector else "good" if de < 0.5 else "warn" if de < 1.5 else "bad",
    )
    int_exp = statement_row(inc, "Interest Expense")
    if not fin_sector and ebit is not None and int_exp is not None and is_valid(last_value(int_exp)) and last_value(int_exp):
        v = last_value(ebit) / abs(last_value(int_exp))
        add(
            id="interest_cover",
            pillar="safety",
            name="Interest coverage (EBIT ÷ interest)",
            value=v,
            display=f"{v:,.1f}×",
            better="higher",
            why="How many times over it can pay its interest bill.",
            research="Credit-analysis standard",
            source=yf_src,
            source_url=yf_url,
            flag="good" if v > 5 else "warn" if v > 2 else "bad",
        )
    ca = statement_row(bs, "Current Assets")
    if not fin_sector and ca is not None and cl is not None and is_valid(last_value(cl)) and last_value(cl):
        v = last_value(ca) / last_value(cl)
        add(
            id="current_ratio",
            pillar="safety",
            name="Current ratio",
            value=v,
            display=fmt_num(v),
            better="higher",
            why="Short-term assets vs short-term bills. Above 1 means bills are covered.",
            research="Piotroski (2000) component",
            source=yf_src,
            source_url=yf_url,
            flag="good" if v > 1.5 else "warn" if v > 1 else "bad",
        )
    debt, cash = info.get("totalDebt"), info.get("totalCash")
    eb = info.get("ebitda")
    if not fin_sector and is_valid(debt) and is_valid(cash) and is_valid(eb) and eb:
        v = (debt - cash) / eb
        add(
            id="net_debt_ebitda",
            pillar="safety",
            name="Net debt ÷ EBITDA",
            value=v,
            display=f"{v:,.1f}×",
            better="lower",
            why="Years of operating profit needed to clear debt. Negative means more cash than debt.",
            research="Credit-analysis standard",
            source="yfinance quote summary",
            source_url=yf_url,
            flag="good" if v < 1 else "warn" if v < 3 else "bad",
        )
    _distress_metrics(add, fin_sector, inc, bs, cf, info, yf_src, yf_url)
    _nse_safety_metrics(add, sym)
