"""Expectations pillar: what do professionals expect? Analyst targets, ratings, earnings surprises."""

from __future__ import annotations

import logging

import pandas as pd

from ...data import nse_extra as nse
from ...errors import DATA_ERRORS
from ..common import AddMetric, fmt_num, fmt_pct, is_valid

log = logging.getLogger(__name__)


def expectations_metrics(add: AddMetric, sym: str, b: dict, info: dict, yf_url: str, close: pd.Series) -> None:
    """Pillar 7: what do professional analysts expect?"""
    rm_ = info.get("recommendationMean")
    add(
        id="analyst_consensus",
        pillar="expectations",
        name="Analyst consensus (1 = strong buy, 5 = sell)",
        value=rm_,
        display=f"{fmt_num(rm_)} · {info.get('recommendationKey', '—')}",
        better="lower",
        why="The average professional opinion. Useful, but analysts are often optimistic.",
        research="Recommendation changes carry modest information (Womack 1996)",
        source="yfinance analyst ratings",
        source_url=yf_url,
    )
    n_an = info.get("numberOfAnalystOpinions")
    add(
        id="analyst_count",
        pillar="expectations",
        name="Number of analysts covering",
        value=n_an,
        display=fmt_num(n_an, 0),
        why="How closely the company is watched.",
        research="Analyst coverage and information flow",
        source="yfinance analyst ratings",
        source_url=yf_url,
    )
    th, tl, tm = info.get("targetHighPrice"), info.get("targetLowPrice"), info.get("targetMeanPrice")
    if is_valid(th) and is_valid(tl) and is_valid(tm) and tm:
        v = (th - tl) / tm
        add(
            id="target_dispersion",
            pillar="expectations",
            name="Analyst disagreement (target spread)",
            value=v,
            display=fmt_pct(v),
            better="lower",
            why="How far apart the highest and lowest targets are.",
            research="High dispersion predicts lower returns (Diether, Malloy & Scherbina 2002)",
            source="yfinance analyst estimates",
            source_url=yf_url,
            series=[{"x": "low", "y": tl}, {"x": "mean", "y": tm}, {"x": "high", "y": th}, {"x": "price", "y": float(close.iloc[-1])}],
        )
    recs = b.get("recs")
    if isinstance(recs, pd.DataFrame) and len(recs) >= 2:

        def bull_share(row: dict) -> float:
            tot = sum(row.get(k, 0) for k in ("strongBuy", "buy", "hold", "sell", "strongSell")) or 1
            return (row.get("strongBuy", 0) + row.get("buy", 0)) / tot

        rows = recs.to_dict("records")
        now_s, old_s = bull_share(rows[0]), bull_share(rows[-1])
        add(
            id="rating_trend",
            pillar="expectations",
            name="Change in 'buy' ratings share (~3 months)",
            value=now_s - old_s,
            display=f"{(now_s - old_s) * 100:+.0f} pts (now {now_s * 100:.0f}% buy)",
            better="higher",
            why="Are analysts turning more positive or more negative?",
            research="Revisions predict returns (Chan, Jegadeesh & Lakonishok 1996)",
            source="yfinance recommendations",
            source_url=yf_url,
            series=[{"x": r_.get("period"), "y": round(bull_share(r_), 3)} for r_ in reversed(rows)],
        )
    ed = b.get("earnings")
    if isinstance(ed, pd.DataFrame) and "Surprise(%)" in ed.columns:
        s = ed["Surprise(%)"].dropna().head(4)
        if len(s):
            v = float(s.mean()) / 100
            beats = int((s > 0).sum())
            add(
                id="earnings_surprise",
                pillar="expectations",
                name="Average earnings surprise (last 4 results)",
                value=v,
                display=f"{fmt_pct(v)} · beat {beats}/{len(s)}",
                better="higher",
                why="Did profits come in above or below what analysts expected?",
                research="Post-earnings-announcement drift (Bernard & Thomas 1989)",
                source="yfinance earnings dates",
                source_url=yf_url,
                series=[{"x": str(i.date()), "y": float(x)} for i, x in s.items()],
            )
    try:
        bm = nse.board_meetings(sym)
        upcoming = [x for x in bm if pd.to_datetime(x["date"], dayfirst=True, errors="coerce") >= pd.Timestamp.now().normalize()]
        if upcoming:
            d = pd.to_datetime(upcoming[-1]["date"], dayfirst=True)
            add(
                id="next_event",
                pillar="expectations",
                name="Next board meeting",
                value=float((d - pd.Timestamp.now()).days),
                display=f"{upcoming[-1]['date']} · {upcoming[-1]['purpose']}",
                why="Results and big decisions bring event risk.",
                research="Earnings-announcement premium (Frazzini & Lamont 2007)",
                source="NSE board meetings",
                source_url=nse.nse_url("board", sym),
            )
    except DATA_ERRORS:
        log.debug("NSE board meetings unavailable for %s", sym, exc_info=True)
