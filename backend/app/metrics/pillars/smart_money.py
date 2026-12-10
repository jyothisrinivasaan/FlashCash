"""Smart money pillar: who else is buying? Shareholding pattern, insider trades, marquee holders."""

from __future__ import annotations

import logging

import pandas as pd

from ...data import nse_extra as nse
from ...data.universe import Stock
from ...errors import DATA_ERRORS, PARSE_ERRORS
from ..common import AddMetric, fmt_crore, fmt_pct, is_valid

log = logging.getLogger(__name__)

MARQUEE = [
    "life insurance corporation",
    "lic ",
    "sbi mutual",
    "hdfc mutual",
    "icici prudential",
    "nippon life",
    "kotak mahindra mutual",
    "axis mutual",
    "government of singapore",
    "gic ",
    "vanguard",
    "blackrock",
    "norges",
    "abu dhabi investment",
    "capital group",
    "fidelity",
    "rare enterprises",
    "jhunjhunwala",
    "damani",
    "kacholia",
    "kedia",
    "dolly khanna",
    "mukul agrawal",
    "goldman sachs",
    "morgan stanley",
]


def _shareholding_metrics(add: AddMetric, sym: str) -> None:
    """Promoter / FII / DII / retail holdings and their quarterly change, from NSE shareholding filings."""
    try:
        shp = nse.shareholding(sym)
        if shp:
            s = [x for x in shp if is_valid(x.get("promoter"))]
            if s:
                now = s[0]["promoter"] / 100
                chg_q = (s[0]["promoter"] - s[1]["promoter"]) / 100 if len(s) > 1 else None
                chg_y = (s[0]["promoter"] - s[4]["promoter"]) / 100 if len(s) > 4 else None
                series = [{"x": x["date"], "y": x["promoter"]} for x in reversed(s[:24])]
                add(
                    id="promoter_holding",
                    pillar="smart_money",
                    name="Promoter holding",
                    value=now,
                    display=fmt_pct(now, 2),
                    better="higher",
                    why="How much of the company its founders/owners hold.",
                    research="Owner skin-in-the-game; insider ownership",
                    source="NSE shareholding pattern",
                    source_url=nse.nse_url("shareholding", sym),
                    as_of=s[0]["date"],
                    series=series,
                )
                add(
                    id="promoter_chg_q",
                    pillar="smart_money",
                    name="Promoter stake change (last quarter)",
                    value=chg_q,
                    display=(f"{chg_q * 100:+.2f} pts" if chg_q is not None else "—"),
                    better="higher",
                    why="Owners raising their stake signals confidence; cutting it can be a warning.",
                    research="Insider purchases predict returns (Lakonishok & Lee 2001)",
                    source="NSE shareholding pattern",
                    source_url=nse.nse_url("shareholding", sym),
                    as_of=s[0]["date"],
                    flag=None if chg_q is None else "good" if chg_q > 0.001 else "bad" if chg_q < -0.005 else None,
                )
                add(
                    id="promoter_chg_y",
                    pillar="smart_money",
                    name="Promoter stake change (1 year)",
                    value=chg_y,
                    display=(f"{chg_y * 100:+.2f} pts" if chg_y is not None else "—"),
                    better="higher",
                    why="The longer trend in owners' commitment.",
                    research="Lakonishok & Lee (2001)",
                    source="NSE shareholding pattern",
                    source_url=nse.nse_url("shareholding", sym),
                    as_of=s[0]["date"],
                )
    except DATA_ERRORS:
        log.debug("NSE shareholding unavailable for %s", sym, exc_info=True)


def _insider_trade_metrics(add: AddMetric, sym: str) -> None:
    """Net insider buying over the last 12 months (SEBI PIT disclosures)."""
    try:
        pit = nse.insider_trades(sym)
        cutoff = pd.Timestamp.now() - pd.Timedelta(days=365)
        buys = sells = 0.0
        n_b = n_s = 0
        names = []
        for t in pit:
            try:
                d = pd.to_datetime(t["date"], dayfirst=True, errors="coerce")
            except (KeyError, *PARSE_ERRORS):
                d = None
            if d is None or pd.isna(d) or d < cutoff:
                continue
            typ = (t.get("type") or "").lower()
            if "buy" in typ:
                buys += t.get("value_inr") or 0
                n_b += 1
                names.append(t.get("name"))
            elif "sell" in typ:
                sells += t.get("value_inr") or 0
                n_s += 1
        net = buys - sells
        add(
            id="insider_net",
            pillar="smart_money",
            name="Insider net buying (12 months)",
            value=net,
            display=fmt_crore(net),
            better="higher",
            why=f"Directors/employees buying with their own money: {n_b} buys vs {n_s} sells.",
            research="Insider trades are informative (Lakonishok & Lee 2001; Cohen, Malloy & Pomorski 2012)",
            source="NSE insider trading (SEBI PIT) disclosures",
            source_url=nse.nse_url("pit", sym),
            flag="good" if net > 0 and n_b >= 2 else "bad" if net < 0 and n_s >= 3 else None,
        )
    except DATA_ERRORS:
        log.debug("NSE insider trades unavailable for %s", sym, exc_info=True)


def smart_money_metrics(add: AddMetric, stock: Stock, sym: str, info: dict) -> None:
    """Pillar 6: who else is buying (promoters, institutions, insiders, deals)?"""
    _shareholding_metrics(add, sym)
    _insider_trade_metrics(add, sym)
    try:
        sa = nse.sast(sym)
        if sa:
            marquee = [x for x in sa if any(m in (x.get("acquirer") or "").lower() + " " for m in MARQUEE)]
            last = sa[0]
            add(
                id="sast_latest",
                pillar="smart_money",
                name="Latest 5%+ holder disclosure (SAST)",
                value=last.get("stake_after_pct"),
                display=f"{last.get('acquirer')}: {last.get('type')} → {last.get('stake_after_pct')}% ({last.get('date', '')[:11]})",
                why="Big investors must disclose when they cross 5% or move 2%. This is the official 'who's buying'.",
                research="Large-holder disclosures and takeover premia",
                source="NSE SAST Regulation 29 disclosures",
                source_url=nse.nse_url("sast", sym),
                as_of=last.get("date", ""),
                flag="good" if (last.get("type") or "").lower().startswith("acq") else "warn",
            )
            add(
                id="marquee_investors",
                pillar="smart_money",
                name="Marquee investors with disclosed stakes",
                value=float(len({m["acquirer"] for m in marquee})),
                display=", ".join(sorted({m["acquirer"] for m in marquee})[:4]) or "none disclosed",
                better="higher",
                why="Well-known funds/investors holding 5%+. Followers of famous investors' disclosed buys earned abnormal returns.",
                research="Martin & Puthenpurackal (2008), Berkshire imitation",
                source="NSE SAST disclosures",
                source_url=nse.nse_url("sast", sym),
            )
    except DATA_ERRORS:
        log.debug("NSE SAST disclosures unavailable for %s", sym, exc_info=True)
    hi = info.get("heldPercentInstitutions")
    add(
        id="institutional",
        pillar="smart_money",
        name="Institutional ownership (FII + DII)",
        value=hi,
        display=fmt_pct(hi),
        better="higher",
        why="Share held by professional institutions.",
        research="Institutional ownership and returns",
        source="yfinance holders",
        source_url=f"https://finance.yahoo.com/quote/{stock.yf}/holders",
    )
    try:
        deals = nse.large_deals()
        mine = [d for d in deals["bulk"] + deals["block"] if d["symbol"] == sym]
        net_qty = sum(d["qty"] * (1 if d["side"] == "BUY" else -1) for d in mine)
        add(
            id="bulk_deals_today",
            pillar="smart_money",
            name="Bulk/block deals (latest session)",
            value=float(len(mine)),
            display="; ".join(f"{d['client']} {d['side']} {d['qty']:,.0f}" for d in mine[:3]) or "none today",
            why="Large named trades on the exchange.",
            research="Block-trade information (Holthausen, Leftwich & Mayers 1990)",
            source="NSE large deals",
            source_url=nse.nse_url("deals", sym),
            as_of=deals.get("as_on", ""),
            flag="good" if net_qty > 0 else "warn" if net_qty < 0 else None,
        )
    except DATA_ERRORS:
        log.debug("NSE bulk/block deals unavailable", exc_info=True)
    try:
        acts = nse.corporate_actions(sym)
        bb = [a for a in acts if "buy" in (a.get("subject") or "").lower()]
        add(
            id="buyback",
            pillar="smart_money",
            name="Buyback in recent corporate actions",
            value=float(len(bb)),
            display=bb[0]["subject"] if bb else "none recently",
            better="higher",
            why="The company buying back its own shares: management thinks they're good value.",
            research="Buyback announcements are followed by outperformance (Ikenberry, Lakonishok & Vermaelen 1995)",
            source="NSE corporate actions",
            source_url=nse.nse_url("actions", sym),
        )
    except DATA_ERRORS:
        log.debug("NSE corporate actions unavailable for %s", sym, exc_info=True)
