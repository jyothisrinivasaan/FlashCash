"""Quality pillar: is it a good business?"""

from __future__ import annotations

import pandas as pd

from ..common import AddMetric, fmt_num, fmt_pct, is_valid, last_value, statement_row
from ..scores import piotroski


def quality_metrics(
    add: AddMetric,
    fin_sector: bool,
    info: dict,
    inc: pd.DataFrame | None,
    bs: pd.DataFrame | None,
    cf: pd.DataFrame | None,
    yf_src: str,
    yf_url: str,
    ni: pd.Series | None,
    rev: pd.Series | None,
) -> tuple[pd.Series | None, pd.Series | None]:
    """Pillar 2: is it a good business (returns, margins, cash conversion)?"""
    ta = statement_row(bs, "Total Assets")
    for key, val, name, why, res, thr in (
        (
            "roe",
            info.get("returnOnEquity"),
            "Return on equity (ROE)",
            "Profit earned on every ₹100 of shareholders' money.",
            "Profitability factor (Fama & French 2015)",
            (0.15, 0.08),
        ),
        (
            "roa",
            info.get("returnOnAssets"),
            "Return on assets (ROA)",
            "Profit earned on every ₹100 of assets.",
            "Profitability factor (Fama & French 2015)",
            (0.08 if not fin_sector else 0.012, 0.03 if not fin_sector else 0.006),
        ),
        (
            "gross_margin",
            None if fin_sector else info.get("grossMargins"),
            "Gross margin",
            "Pricing power: what's left after direct costs.",
            "Gross profitability premium (Novy-Marx 2013)",
            (0.4, 0.2),
        ),
        (
            "op_margin",
            info.get("operatingMargins"),
            "Operating margin",
            "How efficiently it runs the business.",
            "Quality minus junk (Asness, Frazzini & Pedersen 2019)",
            (0.18, 0.08),
        ),
        (
            "net_margin",
            info.get("profitMargins"),
            "Net profit margin",
            "Share of every ₹ of sales kept as profit.",
            "Quality minus junk (Asness, Frazzini & Pedersen 2019)",
            (0.12, 0.05),
        ),
    ):
        add(
            id=key,
            pillar="quality",
            name=name,
            value=val,
            display=fmt_pct(val),
            better="higher",
            why=why,
            research=res,
            source="yfinance quote summary",
            source_url=yf_url,
            flag=None if not is_valid(val) else "good" if val >= thr[0] else "warn" if val >= thr[1] else "bad",
        )
    ebit = statement_row(inc, "EBIT", "Operating Income")
    cl = statement_row(bs, "Current Liabilities")
    if not fin_sector and ebit is not None and ta is not None and cl is not None:
        ce = (ta - cl).dropna()
        v = last_value(ebit) / last_value(ce) if is_valid(last_value(ce)) and last_value(ce) else None
        add(
            id="roce",
            pillar="quality",
            name="Return on capital employed (ROCE)",
            value=v,
            display=fmt_pct(v),
            better="higher",
            why="Profit on ALL money used in the business, including debt.",
            research="Profitability factor (Fama & French 2015)",
            source=yf_src,
            source_url=yf_url,
            flag=None if v is None else "good" if v > 0.18 else "warn" if v > 0.1 else "bad",
        )
    cfo = statement_row(cf, "Operating Cash Flow")
    if cfo is not None and ni is not None and is_valid(last_value(ni)) and last_value(ni):
        v = last_value(cfo) / last_value(ni)
        add(
            id="cash_conversion",
            pillar="quality",
            name="Cash conversion (operating cash ÷ profit)",
            value=v,
            display=fmt_num(v),
            better="higher",
            why="Is reported profit turning into real cash? Below 0.8 is a warning sign.",
            research="Low-accrual firms outperform (Sloan 1996)",
            source=yf_src,
            source_url=yf_url,
            flag="good" if v >= 1 else "warn" if v >= 0.8 else "bad",
        )
        if ta is not None and is_valid(last_value(ta)):
            v2 = (last_value(ni) - last_value(cfo)) / last_value(ta)
            add(
                id="accruals",
                pillar="quality",
                name="Accruals ratio",
                value=v2,
                display=fmt_pct(v2),
                better="lower",
                why="Profit not backed by cash, as a share of assets. Lower is cleaner.",
                research="Sloan 1996",
                source=yf_src,
                source_url=yf_url,
            )
    if rev is not None and ta is not None and is_valid(last_value(ta)):
        v = last_value(rev) / last_value(ta)
        add(
            id="asset_turnover",
            pillar="quality",
            name="Asset turnover",
            value=v,
            display=fmt_num(v),
            better="higher",
            why="Sales generated per ₹1 of assets.",
            research="DuPont analysis; Piotroski (2000) component",
            source=yf_src,
            source_url=yf_url,
        )
    if ta is not None and len(ta.dropna()) >= 2:
        s = ta.dropna()
        v = float(s.iloc[-1] / s.iloc[-2] - 1)
        add(
            id="asset_growth",
            pillar="quality",
            name="Asset growth (last year)",
            value=v,
            display=fmt_pct(v),
            better="lower",
            why="Very fast asset growth has historically been followed by weaker returns.",
            research="Asset-growth anomaly (Cooper, Gulen & Schill 2008)",
            source=yf_src,
            source_url=yf_url,
        )
    fscore, checks = piotroski(inc, bs, cf)
    if fscore is not None:
        add(
            id="piotroski",
            pillar="quality",
            name="Piotroski F-score (0–9)",
            value=float(fscore),
            display=f"{fscore}/9",
            better="higher",
            why="Nine yes/no health checks on profit, cash, debt and efficiency in one number.",
            research="High F-score firms beat low F-score firms (Piotroski 2000)",
            source=yf_src,
            source_url=yf_url,
            series=[{"x": k, "y": int(v)} for k, v in checks.items()],
            flag="good" if fscore >= 7 else "warn" if fscore >= 4 else "bad",
        )
    return cl, ebit
