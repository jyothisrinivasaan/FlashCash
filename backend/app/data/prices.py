"""Price history via yfinance (cached)."""

from __future__ import annotations

import pandas as pd
import yfinance as yf

from ..config import FROZEN
from ..errors import NoPriceDataError
from .cache import cached
from .universe import BENCHMARK, UNIVERSE, get_stock

DAY = 24 * 3600


def history(yf_ticker: str, period: str = "10y") -> pd.DataFrame:
    """Daily OHLCV, index = date. Cached 6 hours. In frozen mode: the provided dataset only."""
    if FROZEN:
        from . import frozen

        return frozen.history(yf_ticker)

    def fetch() -> pd.DataFrame:
        df = yf.Ticker(yf_ticker).history(period=period, auto_adjust=True)
        if df.empty:
            raise NoPriceDataError(f"no price data for {yf_ticker}")
        df.index = pd.to_datetime(df.index).tz_localize(None).normalize()
        return df[["Open", "High", "Low", "Close", "Volume"]]

    return cached("prices", f"{yf_ticker}:{period}", 6 * 3600, fetch)


def stock_history(symbol: str, period: str = "10y") -> pd.DataFrame:
    return history(get_stock(symbol).yf, period)


def benchmark_history(period: str = "10y") -> pd.DataFrame:
    return history(BENCHMARK, period)


def closes(period: str = "10y") -> pd.DataFrame:
    """Wide frame of closes: one column per universe symbol + NIFTY."""
    cols = {s.symbol: stock_history(s.symbol, period)["Close"] for s in UNIVERSE}
    cols["NIFTY"] = benchmark_history(period)["Close"]
    return pd.DataFrame(cols).sort_index().ffill()


def company_info(symbol: str) -> dict:
    """Fundamentals snapshot from yfinance .info (cached 1 day)."""
    if FROZEN:
        from . import frozen

        c = frozen.load()["companies"].get(symbol.upper(), {})
        return {"longName": c.get("name"), "sector": c.get("sector")}
    keys = (
        "longName",
        "sector",
        "industry",
        "marketCap",
        "trailingPE",
        "forwardPE",
        "priceToBook",
        "returnOnEquity",
        "debtToEquity",
        "profitMargins",
        "revenueGrowth",
        "earningsGrowth",
        "dividendYield",
        "beta",
        "fiftyTwoWeekHigh",
        "fiftyTwoWeekLow",
        "longBusinessSummary",
    )

    def fetch() -> dict:
        info = yf.Ticker(get_stock(symbol).yf).info or {}
        return {k: info.get(k) for k in keys}

    return cached("info", symbol, DAY, fetch)
