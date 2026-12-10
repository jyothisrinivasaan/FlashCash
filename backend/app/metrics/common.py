"""Shared building blocks of the metric engine: the Metric record, the ten pillars, number
formatting, financial-statement helpers and the cached yfinance bundle."""

from __future__ import annotations

import logging
import math
from collections.abc import Callable
from dataclasses import asdict, dataclass, field

import pandas as pd
import yfinance as yf

from ..data.cache import cached
from ..data.universe import get_stock
from ..errors import DATA_ERRORS

log = logging.getLogger(__name__)

AddMetric = Callable[..., None]  # `add(**fields)`: appends one Metric to the catalogue being built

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


def fmt_pct(x: float | None, d: int = 1) -> str:
    return "—" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x * 100:.{d}f}%"


def fmt_num(x: float | None, d: int = 2) -> str:
    return "—" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:,.{d}f}"


def fmt_crore(x: float | None) -> str:
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "—"
    return f"₹{x / 1e7:,.0f} Cr"


def is_valid(x: object) -> bool:
    return x is not None and not (isinstance(x, float) and (math.isnan(x) or math.isinf(x)))


def statement_row(df: pd.DataFrame | None, *names: str) -> pd.Series | None:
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


def cagr(s: pd.Series | None) -> tuple[float | None, str]:
    if s is None:
        return None, ""
    s = s.dropna()
    if len(s) < 2 or s.iloc[0] <= 0 or s.iloc[-1] <= 0:
        return None, ""
    years = max(1, (s.index[-1] - s.index[0]).days / 365.25)
    return float((s.iloc[-1] / s.iloc[0]) ** (1 / years) - 1), f"FY{s.index[0].year}–FY{s.index[-1].year}"


def last_value(s: pd.Series | None, k: int = -1) -> float | None:
    if s is None:
        return None
    s = s.dropna()
    return float(s.iloc[k]) if len(s) >= abs(k) else None


def sparkline(s: pd.Series | None, scale: float = 1.0) -> list[dict]:
    if s is None:
        return []
    return [{"x": str(i.date() if hasattr(i, "date") else i), "y": round(float(v) * scale, 4)} for i, v in s.dropna().items()]


def yf_bundle(symbol: str) -> dict:
    """Statements + info + analyst data from yfinance, cached 1 day."""

    def fetch() -> dict:
        t = yf.Ticker(get_stock(symbol).yf)
        out = {}
        for k in ("financials", "balance_sheet", "cashflow", "quarterly_financials"):
            try:
                out[k] = getattr(t, k)
            except DATA_ERRORS:
                log.debug("yfinance %s unavailable for %s", k, symbol, exc_info=True)
                out[k] = None
        try:
            out["info"] = t.info or {}
        except DATA_ERRORS:
            log.debug("yfinance info unavailable for %s", symbol, exc_info=True)
            out["info"] = {}
        try:
            out["recs"] = t.recommendations
        except DATA_ERRORS:
            log.debug("yfinance recommendations unavailable for %s", symbol, exc_info=True)
            out["recs"] = None
        try:
            out["earnings"] = t.earnings_dates
        except DATA_ERRORS:
            log.debug("yfinance earnings dates unavailable for %s", symbol, exc_info=True)
            out["earnings"] = None
        return out

    return cached("yf_bundle", symbol, 86400, fetch)


YF_URL = "https://finance.yahoo.com/quote/{}/financials"
