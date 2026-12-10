"""Growth pillar: is the business getting bigger?"""

from __future__ import annotations

import pandas as pd

from ..common import AddMetric, cagr, fmt_pct, sparkline, statement_row


def growth_metrics(
    add: AddMetric,
    info: dict,
    inc: pd.DataFrame | None,
    bs: pd.DataFrame | None,
    cf: pd.DataFrame | None,
    q: pd.DataFrame | None,
    yf_src: str,
    yf_url: str,
    fy_asof: str,
) -> tuple[pd.Series | None, pd.Series | None, pd.Series | None, pd.Series | None]:
    """Pillar 1: is the business getting bigger?"""
    rev = statement_row(inc, "Total Revenue", "Operating Revenue")
    ni = statement_row(inc, "Net Income", "Net Income Common Stockholders")
    eps = statement_row(inc, "Diluted EPS", "Basic EPS")
    ebitda = statement_row(inc, "EBITDA", "Normalized EBITDA")
    for key, s, label in (
        ("rev_cagr", rev, "Revenue"),
        ("pat_cagr", ni, "Net profit"),
        ("eps_cagr", eps, "EPS"),
        ("ebitda_cagr", ebitda, "EBITDA"),
    ):
        v, span = cagr(s)
        add(
            id=key,
            pillar="growth",
            name=f"{label} CAGR ({span or 'n/a'})",
            value=v,
            display=fmt_pct(v),
            better="higher",
            why=f"How fast {label.lower()} grew per year, smoothed over several years.",
            research="Growth must be judged with quality and price (Chan, Karceski & Lakonishok 2003)",
            source=yf_src,
            source_url=yf_url,
            as_of=fy_asof,
            series=sparkline(s, 1e-7 if key != "eps_cagr" else 1),
            flag=None if v is None else "good" if v > 0.12 else "warn" if v > 0.03 else "bad",
        )
    bv = statement_row(bs, "Stockholders Equity", "Common Stock Equity")
    v, span = cagr(bv)
    add(
        id="bv_cagr",
        pillar="growth",
        name=f"Book value CAGR ({span or 'n/a'})",
        value=v,
        display=fmt_pct(v),
        better="higher",
        why="Is the owners' wealth inside the company compounding?",
        research="Compounding of shareholder equity (Buffett heuristic)",
        source=yf_src,
        source_url=yf_url,
        as_of=fy_asof,
        series=sparkline(bv, 1e-7),
    )
    v = info.get("revenueGrowth")
    add(
        id="rev_yoy_q",
        pillar="growth",
        name="Revenue growth YoY (latest quarter)",
        value=v,
        display=fmt_pct(v),
        better="higher",
        why="Recent sales momentum vs the same quarter last year.",
        research="Post-earnings drift (Bernard & Thomas 1989)",
        source="yfinance quote summary",
        source_url=yf_url,
    )
    v = info.get("earningsQuarterlyGrowth")
    add(
        id="eps_yoy_q",
        pillar="growth",
        name="Profit growth YoY (latest quarter)",
        value=v,
        display=fmt_pct(v),
        better="higher",
        why="Recent profit momentum.",
        research="Post-earnings drift (Bernard & Thomas 1989)",
        source="yfinance quote summary",
        source_url=yf_url,
    )
    if rev is not None and len(rev.dropna()) >= 3:
        g = rev.dropna().pct_change().dropna()
        v = float((g > 0).mean())
        add(
            id="growth_consistency",
            pillar="growth",
            name="Growth consistency (years with rising sales)",
            value=v,
            display=fmt_pct(v, 0),
            better="higher",
            why="Steady growers are more predictable than lumpy ones.",
            research="Earnings stability is a quality trait (Asness, Frazzini & Pedersen 2019)",
            source=yf_src,
            source_url=yf_url,
        )
    fcf = statement_row(cf, "Free Cash Flow")
    v, span = cagr(fcf)
    add(
        id="fcf_cagr",
        pillar="growth",
        name=f"Free cash flow CAGR ({span or 'n/a'})",
        value=v,
        display=fmt_pct(v),
        better="higher",
        why="Is real spare cash, not just accounting profit, growing?",
        research="Cash-based profitability (Ball et al. 2016)",
        source=yf_src,
        source_url=yf_url,
        series=sparkline(fcf, 1e-7),
    )
    qrev = statement_row(q, "Total Revenue", "Operating Revenue")
    if qrev is not None and len(qrev.dropna()) >= 2:
        s = qrev.dropna()
        v = float(s.iloc[-1] / s.iloc[-2] - 1)
        add(
            id="rev_qoq",
            pillar="growth",
            name="Revenue change QoQ",
            value=v,
            display=fmt_pct(v),
            better="higher",
            why="Quarter-on-quarter sales change (watch for seasonality).",
            research="—",
            source="yfinance quarterly statements",
            source_url=yf_url,
            series=sparkline(s, 1e-7),
        )
    return eps, fcf, ni, rev
