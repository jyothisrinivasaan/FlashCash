"""Metric engine: computes the Evidence Catalog (docs/METRICS.md) for a stock.

Every number is computed by code from a named source. Each metric carries:
id, pillar, name, value, display, better (higher/lower/None), why (plain words),
research (citation), source, source_url, as_of, and optionally a sparkline series.
Metrics become citable fact cards for the agents (numbers never come from an LLM).
"""

from __future__ import annotations

import logging
import math
import re
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass, field

import numpy as np
import pandas as pd
import yfinance as yf

from ..data import nse_extra as nse
from ..data.cache import cached
from ..data.documents import TIER_MAJOR, TIER_OFFICIAL, Document, make_doc_id
from ..data.prices import benchmark_history, stock_history
from ..data.universe import UNIVERSE, Stock, get_stock

log = logging.getLogger(__name__)

PILLARS = [
    ("growth", "Growth", "Is the business getting bigger?"),
    ("quality", "Quality", "Is it a good business?"),
    ("safety", "Safety", "Can it survive bad times?"),
    ("valuation", "Valuation", "Am I paying a fair price?"),
    ("momentum", "Momentum & Risk", "How has the price behaved?"),
    ("smart_money", "Smart Money", "Who else is buying?"),
    ("expectations", "Expectations", "What do professionals expect?"),
    ("news", "News & Attention", "What is being said?"),
    ("macro", "Macro & Sector", "What is the economy doing to it?"),
    ("governance", "Governance", "Can I trust the people running it?"),
]
FIN_SECTORS = {"Banking", "NBFC"}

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


@dataclass
class Metric:
    id: str
    pillar: str
    name: str
    value: float | None
    display: str
    better: str | None = None  # "higher" | "lower" | None
    why: str = ""
    research: str = ""
    source: str = ""
    source_url: str = ""
    as_of: str = ""
    series: list[dict] = field(default_factory=list)
    flag: str | None = None  # "good" | "warn" | "bad" | None
    percentile: float | None = None  # filled by universe scoring

    def to_dict(self) -> dict:
        return asdict(self)


# ------------------------------------------------------------------ helpers
def _pct(x: float | None, d: int = 1) -> str:
    return "—" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x * 100:.{d}f}%"


def _num(x: float | None, d: int = 2) -> str:
    return "—" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:,.{d}f}"


def _cr(x: float | None) -> str:
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "—"
    return f"₹{x / 1e7:,.0f} Cr"


def _ok(x: object) -> bool:
    return x is not None and not (isinstance(x, float) and (math.isnan(x) or math.isinf(x)))


def _row(df: pd.DataFrame | None, *names: str) -> pd.Series | None:
    if df is None or df.empty:
        return None
    for n in names:
        if n in df.index:
            s = df.loc[n]
            s = s[~s.index.duplicated()].sort_index()  # oldest -> newest
            s = pd.to_numeric(s, errors="coerce")
            if s.notna().any():
                return s
    return None


def _cagr(s: pd.Series | None) -> tuple[float | None, str]:
    if s is None:
        return None, ""
    s = s.dropna()
    if len(s) < 2 or s.iloc[0] <= 0 or s.iloc[-1] <= 0:
        return None, ""
    years = max(1, (s.index[-1] - s.index[0]).days / 365.25)
    return float((s.iloc[-1] / s.iloc[0]) ** (1 / years) - 1), f"FY{s.index[0].year}–FY{s.index[-1].year}"


def _last(s: pd.Series | None, k: int = -1) -> float | None:
    if s is None:
        return None
    s = s.dropna()
    return float(s.iloc[k]) if len(s) >= abs(k) else None


def _series(s: pd.Series | None, scale: float = 1.0) -> list[dict]:
    if s is None:
        return []
    return [{"x": str(i.date() if hasattr(i, "date") else i), "y": round(float(v) * scale, 4)} for i, v in s.dropna().items()]


def _yf_bundle(symbol: str) -> dict:
    """Statements + info + analyst data from yfinance, cached 1 day."""

    def fetch() -> dict:
        t = yf.Ticker(get_stock(symbol).yf)
        out = {}
        for k in ("financials", "balance_sheet", "cashflow", "quarterly_financials"):
            try:
                out[k] = getattr(t, k)
            except Exception:
                log.debug("fetch: degraded gracefully", exc_info=True)
                out[k] = None
        try:
            out["info"] = t.info or {}
        except Exception:
            log.debug("fetch: degraded gracefully", exc_info=True)
            out["info"] = {}
        try:
            out["recs"] = t.recommendations
        except Exception:
            log.debug("fetch: degraded gracefully", exc_info=True)
            out["recs"] = None
        try:
            out["earnings"] = t.earnings_dates
        except Exception:
            log.debug("fetch: degraded gracefully", exc_info=True)
            out["earnings"] = None
        return out

    return cached("yf_bundle", symbol, 86400, fetch)


YF_URL = "https://finance.yahoo.com/quote/{}/financials"


# ------------------------------------------------------------------ the engine
def _growth_metrics(
    add: Callable[..., None],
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
    rev = _row(inc, "Total Revenue", "Operating Revenue")
    ni = _row(inc, "Net Income", "Net Income Common Stockholders")
    eps = _row(inc, "Diluted EPS", "Basic EPS")
    ebitda = _row(inc, "EBITDA", "Normalized EBITDA")
    for key, s, label in (
        ("rev_cagr", rev, "Revenue"),
        ("pat_cagr", ni, "Net profit"),
        ("eps_cagr", eps, "EPS"),
        ("ebitda_cagr", ebitda, "EBITDA"),
    ):
        v, span = _cagr(s)
        add(
            id=key,
            pillar="growth",
            name=f"{label} CAGR ({span or 'n/a'})",
            value=v,
            display=_pct(v),
            better="higher",
            why=f"How fast {label.lower()} grew per year, smoothed over several years.",
            research="Growth must be judged with quality and price (Chan, Karceski & Lakonishok 2003)",
            source=yf_src,
            source_url=yf_url,
            as_of=fy_asof,
            series=_series(s, 1e-7 if key != "eps_cagr" else 1),
            flag=None if v is None else "good" if v > 0.12 else "warn" if v > 0.03 else "bad",
        )
    bv = _row(bs, "Stockholders Equity", "Common Stock Equity")
    v, span = _cagr(bv)
    add(
        id="bv_cagr",
        pillar="growth",
        name=f"Book value CAGR ({span or 'n/a'})",
        value=v,
        display=_pct(v),
        better="higher",
        why="Is the owners' wealth inside the company compounding?",
        research="Compounding of shareholder equity (Buffett heuristic)",
        source=yf_src,
        source_url=yf_url,
        as_of=fy_asof,
        series=_series(bv, 1e-7),
    )
    v = info.get("revenueGrowth")
    add(
        id="rev_yoy_q",
        pillar="growth",
        name="Revenue growth YoY (latest quarter)",
        value=v,
        display=_pct(v),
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
        display=_pct(v),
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
            display=_pct(v, 0),
            better="higher",
            why="Steady growers are more predictable than lumpy ones.",
            research="Earnings stability is a quality trait (Asness, Frazzini & Pedersen 2019)",
            source=yf_src,
            source_url=yf_url,
        )
    fcf = _row(cf, "Free Cash Flow")
    v, span = _cagr(fcf)
    add(
        id="fcf_cagr",
        pillar="growth",
        name=f"Free cash flow CAGR ({span or 'n/a'})",
        value=v,
        display=_pct(v),
        better="higher",
        why="Is real spare cash, not just accounting profit, growing?",
        research="Cash-based profitability (Ball et al. 2016)",
        source=yf_src,
        source_url=yf_url,
        series=_series(fcf, 1e-7),
    )
    qrev = _row(q, "Total Revenue", "Operating Revenue")
    if qrev is not None and len(qrev.dropna()) >= 2:
        s = qrev.dropna()
        v = float(s.iloc[-1] / s.iloc[-2] - 1)
        add(
            id="rev_qoq",
            pillar="growth",
            name="Revenue change QoQ",
            value=v,
            display=_pct(v),
            better="higher",
            why="Quarter-on-quarter sales change (watch for seasonality).",
            research="—",
            source="yfinance quarterly statements",
            source_url=yf_url,
            series=_series(s, 1e-7),
        )
    return eps, fcf, ni, rev


def _quality_metrics(
    add: Callable[..., None],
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
    ta = _row(bs, "Total Assets")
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
            display=_pct(val),
            better="higher",
            why=why,
            research=res,
            source="yfinance quote summary",
            source_url=yf_url,
            flag=None if not _ok(val) else "good" if val >= thr[0] else "warn" if val >= thr[1] else "bad",
        )
    ebit = _row(inc, "EBIT", "Operating Income")
    cl = _row(bs, "Current Liabilities")
    if not fin_sector and ebit is not None and ta is not None and cl is not None:
        ce = (ta - cl).dropna()
        v = _last(ebit) / _last(ce) if _ok(_last(ce)) and _last(ce) else None
        add(
            id="roce",
            pillar="quality",
            name="Return on capital employed (ROCE)",
            value=v,
            display=_pct(v),
            better="higher",
            why="Profit on ALL money used in the business, including debt.",
            research="Profitability factor (Fama & French 2015)",
            source=yf_src,
            source_url=yf_url,
            flag=None if v is None else "good" if v > 0.18 else "warn" if v > 0.1 else "bad",
        )
    cfo = _row(cf, "Operating Cash Flow")
    if cfo is not None and ni is not None and _ok(_last(ni)) and _last(ni):
        v = _last(cfo) / _last(ni)
        add(
            id="cash_conversion",
            pillar="quality",
            name="Cash conversion (operating cash ÷ profit)",
            value=v,
            display=_num(v),
            better="higher",
            why="Is reported profit turning into real cash? Below 0.8 is a warning sign.",
            research="Low-accrual firms outperform (Sloan 1996)",
            source=yf_src,
            source_url=yf_url,
            flag="good" if v >= 1 else "warn" if v >= 0.8 else "bad",
        )
        if ta is not None and _ok(_last(ta)):
            v2 = (_last(ni) - _last(cfo)) / _last(ta)
            add(
                id="accruals",
                pillar="quality",
                name="Accruals ratio",
                value=v2,
                display=_pct(v2),
                better="lower",
                why="Profit not backed by cash, as a share of assets. Lower is cleaner.",
                research="Sloan 1996",
                source=yf_src,
                source_url=yf_url,
            )
    if rev is not None and ta is not None and _ok(_last(ta)):
        v = _last(rev) / _last(ta)
        add(
            id="asset_turnover",
            pillar="quality",
            name="Asset turnover",
            value=v,
            display=_num(v),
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
            display=_pct(v),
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


def _distress_metrics(
    add: Callable[..., None],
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
                display=_num(z),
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
                display=_num(m),
                better="lower",
                why="Earnings-manipulation risk: above −1.78 suggests possible manipulation.",
                research="Beneish (1999)",
                source=yf_src,
                source_url=yf_url,
                flag="good" if m < -2.22 else "warn" if m < -1.78 else "bad",
            )


def _nse_safety_metrics(add: Callable[..., None], sym: str) -> None:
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
                display=_pct(v, 2),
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
                display=_pct(enc, 2),
                better="lower",
                why="All promoter shares tied up as collateral in any form.",
                research="Dou, Masulis & Zein (2019)",
                source="NSE pledged data",
                source_url=nse.nse_url("pledge", sym),
                as_of=pl.get("as_of", ""),
            )
    except Exception:
        log.debug("compute: degraded gracefully", exc_info=True)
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
    except Exception:
        log.debug("compute: degraded gracefully", exc_info=True)


def _safety_metrics(
    add: Callable[..., None],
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
    de = de / 100 if _ok(de) else None
    add(
        id="debt_equity",
        pillar="safety",
        name="Debt to equity",
        value=de,
        display=_num(de),
        better="lower",
        why="How much it borrows for every ₹1 the owners put in."
        + (" (Banks borrow by design: compare with peers.)" if fin_sector else ""),
        research="Leverage raises distress risk",
        source="yfinance quote summary",
        source_url=yf_url,
        flag=None if de is None or fin_sector else "good" if de < 0.5 else "warn" if de < 1.5 else "bad",
    )
    int_exp = _row(inc, "Interest Expense")
    if not fin_sector and ebit is not None and int_exp is not None and _ok(_last(int_exp)) and _last(int_exp):
        v = _last(ebit) / abs(_last(int_exp))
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
    ca = _row(bs, "Current Assets")
    if not fin_sector and ca is not None and cl is not None and _ok(_last(cl)) and _last(cl):
        v = _last(ca) / _last(cl)
        add(
            id="current_ratio",
            pillar="safety",
            name="Current ratio",
            value=v,
            display=_num(v),
            better="higher",
            why="Short-term assets vs short-term bills. Above 1 means bills are covered.",
            research="Piotroski (2000) component",
            source=yf_src,
            source_url=yf_url,
            flag="good" if v > 1.5 else "warn" if v > 1 else "bad",
        )
    debt, cash = info.get("totalDebt"), info.get("totalCash")
    eb = info.get("ebitda")
    if not fin_sector and _ok(debt) and _ok(cash) and _ok(eb) and eb:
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


def _valuation_metrics(
    add: Callable[..., None], sym: str, fin_sector: bool, info: dict, yf_url: str, eps: pd.Series | None, fcf: pd.Series | None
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
            value=val if _ok(val) and val > 0 else None,
            display=_num(val, 1) + ("×" if _ok(val) else ""),
            better="lower" if lower_is_better else "higher",
            why=why,
            research=res,
            source="yfinance quote summary",
            source_url=yf_url,
        )
    dy = info.get("dividendYield")
    if _ok(dy):
        dy = dy / 100 if dy > 1 else dy
    add(
        id="div_yield",
        pillar="valuation",
        name="Dividend yield",
        value=dy,
        display=_pct(dy, 2),
        better="higher",
        why="Yearly cash dividend as % of price.",
        research="Dividend-yield predictability (Fama & French 1988)",
        source="yfinance quote summary",
        source_url=yf_url,
    )
    pe = info.get("trailingPE")
    if _ok(pe) and pe > 0:
        ey = 1 / pe
        add(
            id="earnings_yield",
            pillar="valuation",
            name="Earnings yield (1 ÷ P/E)",
            value=ey,
            display=_pct(ey, 2),
            better="higher",
            why="Profit per ₹100 invested at today's price, comparable with an FD rate (~6.5%).",
            research="Earnings-yield vs bond-yield comparison (with caveats)",
            source="computed from yfinance P/E",
            source_url=yf_url,
        )
    fcf_last, mcap = _last(fcf), info.get("marketCap")
    if _ok(fcf_last) and _ok(mcap) and mcap:
        v = fcf_last / mcap
        add(
            id="fcf_yield",
            pillar="valuation",
            name="Free cash flow yield",
            value=v,
            display=_pct(v, 2),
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
    if _ok(tgt):
        v = tgt / float(close.iloc[-1]) - 1
        add(
            id="target_upside",
            pillar="valuation",
            name="Analyst target upside",
            value=v,
            display=_pct(v),
            better="higher",
            why="Gap between today's price and the average analyst target. Targets are often optimistic.",
            research="Analyst targets are biased upward (Bradshaw 2002)",
            source="yfinance analyst estimates",
            source_url=yf_url,
        )
    if _ok(info.get("trailingEps")) and _ok(info.get("bookValue")) and info["trailingEps"] > 0 and info["bookValue"] > 0:
        gn = math.sqrt(22.5 * info["trailingEps"] * info["bookValue"])
        v = float(close.iloc[-1]) / gn - 1
        add(
            id="graham",
            pillar="valuation",
            name="Price vs Graham number",
            value=v,
            display=f"{_pct(v)} (Graham no. ₹{gn:,.0f})",
            better="lower",
            why="Benjamin Graham's conservative fair-value estimate. Positive = price above it.",
            research="Graham, The Intelligent Investor",
            source="computed from yfinance EPS & book value",
            source_url=yf_url,
        )
    return close, px


def _momentum_metrics(add: Callable[..., None], stock: Stock, close: pd.Series, px: pd.DataFrame) -> tuple[str, pd.Series]:
    """Pillar 5: how has the price behaved (trend, volatility, drawdown, beta)?"""
    mkt = benchmark_history("10y")["Close"].reindex(close.index).ffill()
    r, rm = close.pct_change(), mkt.pct_change()
    last_date = str(close.index[-1].date())

    def pm(**kw: object) -> None:
        add(
            pillar="momentum",
            source="computed from NSE prices via yfinance",
            source_url=f"https://finance.yahoo.com/quote/{stock.yf}/history",
            as_of=last_date,
            **kw,
        )

    if len(close) > 260:
        v = float(close.iloc[-22] / close.iloc[-253] - 1)
        pm(
            id="mom_12_1",
            name="12-month momentum (skip last month)",
            value=v,
            display=_pct(v),
            better="higher",
            why="Last year's winners have tended to keep winning for a while.",
            research="Jegadeesh & Titman (1993); Carhart (1997)",
            series=_series(close.iloc[-260::5]),
        )
    v = float(close.iloc[-1] / close.iloc[-22] - 1)
    pm(
        id="ret_1m",
        name="1-month return",
        value=v,
        display=_pct(v),
        why="Very recent move; short-term moves often partly reverse.",
        research="Short-term reversal (Jegadeesh 1990)",
    )
    v = float(close.iloc[-1] / close.iloc[-64] - 1 - (mkt.iloc[-1] / mkt.iloc[-64] - 1))
    pm(
        id="rel_strength_3m",
        name="3-month return vs NIFTY",
        value=v,
        display=_pct(v),
        better="higher",
        why="Has it beaten the market recently?",
        research="Momentum (Jegadeesh & Titman 1993)",
        flag="good" if v > 0.03 else "bad" if v < -0.03 else None,
    )
    hi52 = float(close.iloc[-252:].max())
    v = float(close.iloc[-1] / hi52 - 1)
    pm(
        id="dist_52w_high",
        name="Distance from 52-week high",
        value=v,
        display=_pct(v),
        better="higher",
        why="Stocks near their 52-week high have tended to keep doing well.",
        research="George & Hwang (2004)",
    )
    v = float(close.iloc[-1] / close.iloc[-200:].mean() - 1)
    pm(
        id="ma200_gap",
        name="Price vs 200-day average",
        value=v,
        display=_pct(v),
        better="higher",
        why="Above its long-term average = uptrend.",
        research="Trend rules (Brock, Lakonishok & LeBaron 1992)",
    )
    vol1y = float(r.iloc[-252:].std() * math.sqrt(252))
    pm(
        id="vol_1y",
        name="Volatility (1 year, annualised)",
        value=vol1y,
        display=_pct(vol1y),
        better="lower",
        why="How bumpy the ride is. Higher = bigger swings both ways.",
        research="Low-volatility anomaly (Ang et al. 2006)",
        flag="good" if vol1y < 0.22 else "warn" if vol1y < 0.32 else "bad",
    )
    rr, mm = r.iloc[-252:].fillna(0), rm.iloc[-252:].fillna(0)
    beta = float(np.cov(rr, mm)[0, 1] / np.var(mm)) if np.var(mm) > 0 else None
    pm(
        id="beta",
        name="Beta vs NIFTY (1 year)",
        value=beta,
        display=_num(beta),
        better="lower",
        why="If NIFTY moves 1%, this tends to move about this much.",
        research="Betting against beta (Frazzini & Pedersen 2014)",
    )
    if beta is not None:
        idio = float((rr - beta * mm).std() * math.sqrt(252))
        pm(
            id="idio_vol",
            name="Company-specific volatility",
            value=idio,
            display=_pct(idio),
            better="lower",
            why="Bumpiness not explained by the market.",
            research="Ang, Hodrick, Xing & Zhang (2006)",
        )
    v = float(r.iloc[-21:].max())
    pm(
        id="max_day",
        name="Largest daily gain (1 month)",
        value=v,
        display=_pct(v),
        better="lower",
        why="'Lottery-like' spikes have historically been followed by weaker returns.",
        research="MAX effect (Bali, Cakici & Whitelaw 2011)",
    )
    for key, n, label in (("mdd_1y", 252, "1 year"), ("mdd_5y", 1260, "5 years")):
        c = close.iloc[-n:]
        dd = c / c.cummax() - 1
        v = float(dd.min())
        pm(
            id=key,
            name=f"Max drawdown ({label})",
            value=v,
            display=_pct(v),
            better="higher",
            why="The worst fall from a peak in this period. This is what holding it felt like at its worst.",
            research="Drawdown as experienced risk",
            series=_series(dd.iloc[::5]),
        )
    c5 = close.iloc[-1260:]
    trough = (c5 / c5.cummax() - 1).idxmin()
    peak_val = c5.loc[:trough].max()
    after = c5.loc[trough:]
    rec = after[after >= peak_val]
    days = int((rec.index[0] - trough).days) if len(rec) else None
    pm(
        id="recovery_days",
        name="Recovery time after worst fall (5y)",
        value=float(days) if days else None,
        display=f"{days} days" if days else "not yet recovered",
        better="lower",
        why="How long it took for the money to come back after the worst fall.",
        research="Drawdown duration",
    )
    v = float(-np.percentile(r.iloc[-504:].dropna(), 5))
    pm(
        id="var95",
        name="Value at Risk (95%, 1 day)",
        value=v,
        display=_pct(v, 2),
        better="lower",
        why="On 1 day in 20 you could lose at least this much.",
        research="Historical VaR",
    )
    tv = (px["Close"] * px["Volume"]).iloc[-60:]
    adv = float(tv.mean())
    pm(
        id="adv",
        name="Average daily traded value (3m)",
        value=adv,
        display=_cr(adv),
        better="higher",
        why="How easily shares can be bought or sold without moving the price.",
        research="Liquidity",
    )
    ami = float((r.iloc[-60:].abs() / tv.replace(0, np.nan)).mean() * 1e9)
    pm(
        id="amihud",
        name="Amihud illiquidity (×1e-9)",
        value=ami,
        display=_num(ami, 4),
        better="lower",
        why="Price impact per ₹ traded. Lower = more liquid.",
        research="Amihud (2002)",
    )
    lv = np.log1p(px["Volume"].replace(0, np.nan))
    vz = float((lv.iloc[-1] - lv.iloc[-21:-1].mean()) / (lv.iloc[-21:-1].std() or 1))
    pm(
        id="volume_z",
        name="Volume surprise today (z-score)",
        value=vz,
        display=_num(vz),
        why="Unusually high volume shows a burst of attention.",
        research="High-volume return premium (Gervais, Kaniel & Mingelgrin 2001)",
        flag="warn" if abs(vz) > 2.5 else None,
    )
    rsi = _rsi(close)
    pm(
        id="rsi",
        name="RSI (14 days)",
        value=rsi,
        display=_num(rsi, 0),
        why="Above 70 often called 'overbought', below 30 'oversold'. Weak evidence; shown with caution.",
        research="Technical indicator (limited academic support)",
        flag="warn" if rsi > 70 or rsi < 30 else None,
    )
    return last_date, r


def _shareholding_metrics(add: Callable[..., None], sym: str) -> None:
    """Promoter / FII / DII / retail holdings and their quarterly change, from NSE shareholding filings."""
    try:
        shp = nse.shareholding(sym)
        if shp:
            s = [x for x in shp if _ok(x.get("promoter"))]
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
                    display=_pct(now, 2),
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
    except Exception:
        log.debug("compute: degraded gracefully", exc_info=True)


def _insider_trade_metrics(add: Callable[..., None], sym: str) -> None:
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
            except Exception:
                log.debug("pm: degraded gracefully", exc_info=True)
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
            display=_cr(net),
            better="higher",
            why=f"Directors/employees buying with their own money: {n_b} buys vs {n_s} sells.",
            research="Insider trades are informative (Lakonishok & Lee 2001; Cohen, Malloy & Pomorski 2012)",
            source="NSE insider trading (SEBI PIT) disclosures",
            source_url=nse.nse_url("pit", sym),
            flag="good" if net > 0 and n_b >= 2 else "bad" if net < 0 and n_s >= 3 else None,
        )
    except Exception:
        log.debug("compute: degraded gracefully", exc_info=True)


def _smart_money_metrics(add: Callable[..., None], stock: Stock, sym: str, info: dict) -> None:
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
    except Exception:
        log.debug("compute: degraded gracefully", exc_info=True)
    hi = info.get("heldPercentInstitutions")
    add(
        id="institutional",
        pillar="smart_money",
        name="Institutional ownership (FII + DII)",
        value=hi,
        display=_pct(hi),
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
    except Exception:
        log.debug("compute: degraded gracefully", exc_info=True)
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
    except Exception:
        log.debug("compute: degraded gracefully", exc_info=True)


def _expectations_metrics(add: Callable[..., None], sym: str, b: dict, info: dict, yf_url: str, close: pd.Series) -> None:
    """Pillar 7: what do professional analysts expect?"""
    rm_ = info.get("recommendationMean")
    add(
        id="analyst_consensus",
        pillar="expectations",
        name="Analyst consensus (1 = strong buy, 5 = sell)",
        value=rm_,
        display=f"{_num(rm_)} · {info.get('recommendationKey', '—')}",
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
        display=_num(n_an, 0),
        why="How closely the company is watched.",
        research="Analyst coverage and information flow",
        source="yfinance analyst ratings",
        source_url=yf_url,
    )
    th, tl, tm = info.get("targetHighPrice"), info.get("targetLowPrice"), info.get("targetMeanPrice")
    if _ok(th) and _ok(tl) and _ok(tm) and tm:
        v = (th - tl) / tm
        add(
            id="target_dispersion",
            pillar="expectations",
            name="Analyst disagreement (target spread)",
            value=v,
            display=_pct(v),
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
                display=f"{_pct(v)} · beat {beats}/{len(s)}",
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
    except Exception:
        log.debug("compute: degraded gracefully", exc_info=True)


def _governance_metrics(add: Callable[..., None], sym: str, info: dict, bs: pd.DataFrame | None, yf_src: str, yf_url: str) -> None:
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
    except Exception:
        log.debug("compute: degraded gracefully", exc_info=True)
    sh = _row(bs, "Ordinary Shares Number", "Share Issued")
    if sh is not None and len(sh.dropna()) >= 2:
        s = sh.dropna()
        v = float(s.iloc[-1] / s.iloc[0] - 1)
        add(
            id="dilution",
            pillar="governance",
            name=f"Share count change ({s.index[0].year}–{s.index[-1].year})",
            value=v,
            display=_pct(v, 2),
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
        display=_pct(pr),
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
    except Exception:
        log.debug("compute: degraded gracefully", exc_info=True)
    try:
        from ..data.official import nse_announcements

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
    except Exception:
        log.debug("compute: degraded gracefully", exc_info=True)


def _macro_metrics(add: Callable[..., None], stock: Stock, sym: str, close: pd.Series, r: pd.Series) -> None:
    """Pillar 9: how exposed is it to rates, currency and crude?"""
    try:
        from ..risk.portfolio import rate_hike_sensitivity

        sens = cached("rate_sens", "all", 86400, rate_hike_sensitivity)
        v = sens.get(sym)
        add(
            id="rate_sensitivity",
            pillar="macro",
            name="Reaction to RBI rate hikes (avg 5-day excess return)",
            value=v,
            display=_pct(v, 2),
            better="higher",
            why="How this stock moved vs NIFTY in the 5 days after 6 real RBI hikes (2022–23).",
            research="Monetary-policy surprises move stocks (Bernanke & Kuttner 2005); event-study method",
            source="computed from yfinance prices + RBI policy dates",
            source_url="https://www.rbi.org.in/Scripts/BS_PressReleaseDisplay.aspx",
        )
    except Exception:
        log.debug("compute: degraded gracefully", exc_info=True)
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
            from ..data.prices import history

            si = history(sector_idx, "2y")["Close"]
            nm = benchmark_history("10y")["Close"].reindex(si.index).ffill()
            v = float(si.iloc[-1] / si.iloc[-64] - 1 - (nm.iloc[-1] / nm.iloc[-64] - 1))
            add(
                id="sector_strength",
                pillar="macro",
                name=f"{stock.sector} sector vs NIFTY (3 months)",
                value=v,
                display=_pct(v),
                better="higher",
                why="Is the whole industry in or out of favour?",
                research="Industry momentum (Moskowitz & Grinblatt 1999)",
                source=f"yfinance sector index {sector_idx}",
                source_url=f"https://finance.yahoo.com/quote/{sector_idx}",
            )
        except Exception:
            log.debug("pm: degraded gracefully", exc_info=True)

    for code, label, why in (
        ("INR=X", "USD/INR", "Exporters (IT, pharma) tend to gain when the rupee weakens; importers lose."),
        ("BZ=F", "Brent crude", "Oil prices hit fuel users (paints, auto, aviation) and help producers."),
    ):
        try:
            from ..data.prices import history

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
        except Exception:
            log.debug("pm: degraded gracefully", exc_info=True)


def _news_metrics(add: Callable[..., None], stock: Stock, sym: str) -> None:
    """Pillar 8: what is being said (news volume, tone, hype, source quality)?"""
    try:
        from ..data.news import company_news
        from ..guard.verify import HYPE
        from ..ml.sentiment import aggregate

        news = company_news(sym, limit=25)
        agg = aggregate(
            [
                {
                    "text": d.title,
                    "published": d.published,
                    "doc_id": d.doc_id,
                    "title": d.title,
                    "source": d.source,
                    "url": d.url,
                    "tier": d.tier,
                }
                for d in news
            ]
        )
        add(
            id="news_sentiment",
            pillar="news",
            name=f"News sentiment ({agg['model']}, recency-weighted)",
            value=agg["score"],
            display=f"{agg['score']:+.2f} · {agg.get('positive', 0)}↑ {agg.get('neutral', 0)}→ {agg.get('negative', 0)}↓",
            better="higher",
            why="The tone of the last 30 days of headlines, newer news counting more. Each headline links to its source.",
            research="Media tone predicts returns (Tetlock 2007); FinBERT (Araci 2019)",
            source="Google News RSS (30 days)",
            source_url=f"https://news.google.com/search?q={stock.search.replace(' ', '+')}",
            series=[{"x": i["title"][:90], "y": i["score"], "url": i["url"], "source": i["source"]} for i in agg["items"][:15]],
            flag="good" if agg["score"] > 0.15 else "bad" if agg["score"] < -0.15 else None,
        )
        add(
            id="news_volume",
            pillar="news",
            name="News volume (30 days)",
            value=float(len(news)),
            display=f"{len(news)} headlines",
            why="Sudden bursts of attention are often followed by reversals.",
            research="Attention-grabbing stocks (Barber & Odean 2008); attention (Da, Engelberg & Gao 2011)",
            source="Google News RSS",
            source_url=f"https://news.google.com/search?q={stock.search.replace(' ', '+')}",
        )
        hype = [d for d in news if HYPE.search(d.title)]
        v = len(hype) / len(news) if news else 0.0
        add(
            id="hype_share",
            pillar="news",
            name="Hype-language share of headlines",
            value=v,
            display=_pct(v, 0),
            better="lower",
            why="'Multibagger', 'sure-shot', 'target in 5 days': hype language is a classic pump signal.",
            research="Pump-and-dump patterns; SEBI actions against tip channels",
            source="computed from Google News RSS",
            source_url="",
            flag="bad" if v > 0.2 else None,
        )
        major = sum(1 for d in news if d.tier <= 2)
        v = major / len(news) if news else 0.0
        add(
            id="source_quality",
            pillar="news",
            name="Share of news from established outlets",
            value=v,
            display=_pct(v, 0),
            better="higher",
            why="Official and established sources are more reliable than unknown blogs.",
            research="Source-credibility rule (desk policy)",
            source="computed from Google News RSS",
            source_url="",
        )
    except Exception as e:
        log.debug("compute: degraded gracefully", exc_info=True)
        log.warning(f"[metrics] news for {sym} failed: {e!r}")


def compute(symbol: str) -> dict:
    stock = get_stock(symbol)
    sym = stock.symbol
    fin_sector = stock.sector in FIN_SECTORS
    b = _yf_bundle(sym)
    info = b.get("info") or {}
    inc, bs, cf, q = b.get("financials"), b.get("balance_sheet"), b.get("cashflow"), b.get("quarterly_financials")
    yf_src = "yfinance (Yahoo Finance) financial statements"
    yf_url = YF_URL.format(stock.yf)
    fy_asof = str(inc.columns.max().date()) if inc is not None and not inc.empty else ""
    metrics: list[Metric] = []

    def add(**kw: object) -> None:
        metrics.append(Metric(**kw))

    eps, fcf, ni, rev = _growth_metrics(add, info, inc, bs, cf, q, yf_src, yf_url, fy_asof)
    cl, ebit = _quality_metrics(add, fin_sector, info, inc, bs, cf, yf_src, yf_url, ni, rev)
    _safety_metrics(add, sym, fin_sector, info, inc, bs, cf, yf_src, yf_url, cl, ebit)
    close, px = _valuation_metrics(add, sym, fin_sector, info, yf_url, eps, fcf)
    last_date, r = _momentum_metrics(add, stock, close, px)
    _smart_money_metrics(add, stock, sym, info)
    _expectations_metrics(add, sym, b, info, yf_url, close)
    _governance_metrics(add, sym, info, bs, yf_src, yf_url)
    _macro_metrics(add, stock, sym, close, r)
    _news_metrics(add, stock, sym)

    return {
        "symbol": sym,
        "name": stock.name,
        "sector": stock.sector,
        "metrics": [m.to_dict() for m in metrics],
        "business_summary": info.get("longBusinessSummary"),
        "market_cap": info.get("marketCap"),
        "price": float(close.iloc[-1]),
        "price_date": last_date,
        "computed_at": time.time(),
    }


# ------------------------------------------------------------------ scores
def _rsi(close: pd.Series, n: int = 14) -> float:
    d = close.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return float(100 - 100 / (1 + up.iloc[-1] / dn.iloc[-1])) if dn.iloc[-1] else 100.0


def piotroski(inc: pd.DataFrame | None, bs: pd.DataFrame | None, cf: pd.DataFrame | None) -> tuple[int | None, dict]:
    try:
        ni, cfo, ta = _row(inc, "Net Income"), _row(cf, "Operating Cash Flow"), _row(bs, "Total Assets")
        if ni is None or cfo is None or ta is None or len(ta.dropna()) < 2 or len(ni.dropna()) < 2:
            return None, {}
        roa = (ni / ta).dropna()
        ltd = _row(bs, "Long Term Debt", "Long Term Debt And Capital Lease Obligation")
        ca, cl = _row(bs, "Current Assets"), _row(bs, "Current Liabilities")
        sh = _row(bs, "Ordinary Shares Number", "Share Issued")
        gp, rev = _row(inc, "Gross Profit"), _row(inc, "Total Revenue", "Operating Revenue")

        def up(s: pd.Series | None) -> bool | None:
            s = s.dropna() if s is not None else None
            return None if s is None or len(s) < 2 else bool(s.iloc[-1] > s.iloc[-2])

        checks = {
            "Profitable (ROA > 0)": bool(_last(roa) > 0),
            "Positive operating cash": bool(_last(cfo) > 0),
            "ROA improving": up(roa),
            "Cash > profit (quality)": bool(_last(cfo) > _last(ni)),
            "Debt ratio falling": (lambda x: None if x is None else not x)(up(ltd / ta) if ltd is not None else None),
            "Liquidity improving": up(ca / cl) if ca is not None and cl is not None else None,
            "No new shares issued": (lambda x: None if x is None else not x)(up(sh) if sh is not None else None),
            "Gross margin improving": up(gp / rev) if gp is not None and rev is not None else None,
            "Asset turnover improving": up(rev / ta) if rev is not None else None,
        }
        known = {k: v for k, v in checks.items() if v is not None}
        if len(known) < 6:
            return None, {}
        # scale to 9 if a few checks are unavailable
        score = round(sum(known.values()) * 9 / len(known))
        return int(score), known
    except Exception:
        log.debug("piotroski: degraded gracefully", exc_info=True)
        return None, {}


def altman_z(inc: pd.DataFrame | None, bs: pd.DataFrame | None, info: dict) -> float | None:
    try:
        ta = _last(_row(bs, "Total Assets"))
        wc = _last(_row(bs, "Working Capital"))
        re_ = _last(_row(bs, "Retained Earnings"))
        ebit = _last(_row(inc, "EBIT", "Operating Income"))
        tl = _last(_row(bs, "Total Liabilities Net Minority Interest"))
        sales = _last(_row(inc, "Total Revenue"))
        mve = info.get("marketCap")
        if not all(_ok(x) for x in (ta, wc, ebit, tl, sales, mve)) or not ta or not tl:
            return None
        re_ = re_ if _ok(re_) else 0.0
        return float(1.2 * wc / ta + 1.4 * re_ / ta + 3.3 * ebit / ta + 0.6 * mve / tl + 1.0 * sales / ta)
    except Exception:
        log.debug("altman_z: degraded gracefully", exc_info=True)
        return None


def beneish_m(inc: pd.DataFrame | None, bs: pd.DataFrame | None, cf: pd.DataFrame | None) -> float | None:
    """8-variable Beneish M-score from the last two fiscal years."""
    try:

        def g(df: pd.DataFrame | None, *n: str) -> pd.Series:
            return _row(df, *n).dropna()

        rev, cogs = g(inc, "Total Revenue"), g(inc, "Cost Of Revenue", "Reconciled Cost Of Revenue")
        rec = g(bs, "Accounts Receivable", "Receivables")
        ca, ppe, ta = g(bs, "Current Assets"), g(bs, "Net PPE"), g(bs, "Total Assets")
        dep = g(cf, "Depreciation And Amortization", "Depreciation")
        sga = g(inc, "Selling General And Administration")
        tl = g(bs, "Total Liabilities Net Minority Interest")
        ni, cfo = g(inc, "Net Income"), g(cf, "Operating Cash Flow")
        t, p = -1, -2
        dsri = (rec.iloc[t] / rev.iloc[t]) / (rec.iloc[p] / rev.iloc[p])
        gmi = ((rev.iloc[p] - cogs.iloc[p]) / rev.iloc[p]) / ((rev.iloc[t] - cogs.iloc[t]) / rev.iloc[t])
        aqi = (1 - (ca.iloc[t] + ppe.iloc[t]) / ta.iloc[t]) / (1 - (ca.iloc[p] + ppe.iloc[p]) / ta.iloc[p])
        sgi = rev.iloc[t] / rev.iloc[p]
        depi = (dep.iloc[p] / (dep.iloc[p] + ppe.iloc[p])) / (dep.iloc[t] / (dep.iloc[t] + ppe.iloc[t]))
        sgai = (sga.iloc[t] / rev.iloc[t]) / (sga.iloc[p] / rev.iloc[p])
        lvgi = (tl.iloc[t] / ta.iloc[t]) / (tl.iloc[p] / ta.iloc[p])
        tata = (ni.iloc[t] - cfo.iloc[t]) / ta.iloc[t]
        m = -4.84 + 0.92 * dsri + 0.528 * gmi + 0.404 * aqi + 0.892 * sgi + 0.115 * depi - 0.172 * sgai + 4.679 * tata - 0.327 * lvgi
        return float(m) if math.isfinite(m) else None
    except Exception:
        log.debug("beneish_m: degraded gracefully", exc_info=True)
        return None


def pe_band(close: pd.Series, eps: pd.Series | None) -> dict | None:
    if eps is None or len(eps.dropna()) < 2:
        return None
    e = eps.dropna()
    e = e[e > 0]
    if len(e) < 2:
        return None
    # EPS known ~2 months after fiscal year end; step function forward
    ev = pd.Series(e.values, index=e.index + pd.Timedelta(days=60))
    stepped = ev.reindex(close.index, method="ffill")
    pe = (close / stepped).dropna()
    pe = pe[pe.index >= e.index[0] + pd.Timedelta(days=60)]
    if len(pe) < 120:
        return None
    now = float(pe.iloc[-1])
    return {
        "now": now,
        "min": float(pe.min()),
        "max": float(pe.max()),
        "percentile": float((pe < now).mean()),
        "series": [{"x": str(i.date()), "y": round(float(v), 2)} for i, v in pe.iloc[::10].items()],
    }


def fact_documents(result: dict) -> list[Document]:
    """Turn metrics into citable, accepted fact cards for the evidence store."""
    docs = []
    for m in result["metrics"]:
        if m["display"] in ("—", "") or m["display"].startswith("—"):
            continue
        tier = TIER_OFFICIAL if m["source"].startswith("NSE") or "RBI" in m["source"] else TIER_MAJOR
        text = (
            f"{result['name']} {m['name']}: {m['display']}. {m['why']} "
            f"Source: {m['source']}" + (f", as of {m['as_of']}" if m.get("as_of") else "") + "."
        )
        docs.append(
            Document(
                doc_id=make_doc_id("fact", result["symbol"], m["id"], m["display"]),
                kind="fact",
                title=f"{result['name']}: {m['name']}",
                text=text,
                source=m["source"],
                url=m["source_url"],
                published=m.get("as_of", ""),
                tier=tier,
                tickers=[result["symbol"]],
                status="accepted",
            )
        )
    return docs


# ------------------------------------------------------------------ universe scoring
def compute_cached(symbol: str) -> dict:
    return cached("metrics", get_stock(symbol).symbol, 6 * 3600, lambda: compute(symbol))


def score_against_universe(res: dict) -> dict:
    """Percentiles + pillar scores for a stock outside the core universe, vs the 20 core stocks."""
    us = universe_scores()
    values: dict[str, list[float]] = {}
    better: dict[str, str] = {}
    for r in us["stocks"].values():
        for m in r["metrics"]:
            if m["better"] and _ok(m["value"]):
                values.setdefault(m["id"], []).append(m["value"])
                better[m["id"]] = m["better"]
    for m in res["metrics"]:
        vals = values.get(m["id"])
        if vals and _ok(m["value"]) and m["id"] in better:
            arr = np.array(vals)
            pctl = float((arr < m["value"]).mean() + 0.5 * (arr == m["value"]).mean())
            m["percentile"] = round(pctl if better[m["id"]] == "higher" else 1 - pctl, 3)
    res["pillars"] = _pillar_scores(res["metrics"])
    return res


def _load_universe() -> dict[str, dict]:
    results = {}
    for s in UNIVERSE:
        try:
            results[s.symbol] = compute_cached(s.symbol)
        except Exception as e:
            log.warning("metrics for %s failed: %r", s.symbol, e, exc_info=True)
    return results


def _assign_percentiles(results: dict[str, dict]) -> None:
    """Percentile of every metric across the universe, oriented so that 1.0 is always 'better'."""
    values: dict[str, dict[str, float]] = {}
    better: dict[str, str] = {}
    for sym, res in results.items():
        for m in res["metrics"]:
            if m["better"] and _ok(m["value"]):
                values.setdefault(m["id"], {})[sym] = m["value"]
                better[m["id"]] = m["better"]
    for sym, res in results.items():
        for m in res["metrics"]:
            vals = values.get(m["id"])
            if vals and sym in vals and len(vals) >= 4:
                arr = np.array(list(vals.values()))
                pctl = float((arr < vals[sym]).mean() + 0.5 * (arr == vals[sym]).mean() - 0.5 / len(arr))
                m["percentile"] = round(pctl if better[m["id"]] == "higher" else 1 - pctl, 3)


def _pillar_scores(metrics: list[dict]) -> dict:
    """0-100 score per pillar = mean percentile of the pillar's metrics."""
    pillars = {}
    for pid, label, q in PILLARS:
        ps = [m["percentile"] for m in metrics if m["pillar"] == pid and m.get("percentile") is not None]
        pillars[pid] = {"label": label, "question": q, "score": round(100 * float(np.mean(ps))) if ps else None, "n": len(ps)}
    return pillars


def _average_pillars(results: list[dict]) -> dict[str, int]:
    scores: dict[str, list[int]] = {}
    for res in results:
        for pid, p in res["pillars"].items():
            if p["score"] is not None:
                scores.setdefault(pid, []).append(p["score"])
    return {p: round(float(np.mean(v))) for p, v in scores.items()}


def universe_scores() -> dict:
    """Pillar scores (0–100) for every stock: percentile of each metric across the universe."""

    def build() -> dict:
        results = _load_universe()
        _assign_percentiles(results)
        for res in results.values():
            res["pillars"] = _pillar_scores(res["metrics"])
        by_sector: dict[str, list[dict]] = {}
        for res in results.values():
            by_sector.setdefault(res["sector"], []).append(res)
        sector_avg = {sec: avg for sec, rs in by_sector.items() if (avg := _average_pillars(rs))}
        universe_avg = _average_pillars(list(results.values()))
        return {"stocks": results, "sector_avg": sector_avg, "universe_avg": universe_avg, "pillars": PILLARS, "computed_at": time.time()}

    return cached("universe_scores", "v1", 6 * 3600, build)
