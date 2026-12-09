"""Feature engineering for the 'beat NIFTY in 4 weeks' forecaster.

Pooled cross-sectional panel: one row per (date, symbol). All features use only
information available at the close of `date` (no look-ahead).
"""

from __future__ import annotations

import logging

import numpy as np
import pandas as pd

from ..config import HORIZON_DAYS
from ..data.prices import benchmark_history, history, stock_history
from ..data.universe import UNIVERSE

log = logging.getLogger(__name__)

BASE_FEATURES = [
    "ret_5",
    "ret_20",
    "ret_60",
    "mom_12_1",
    "vol_20",
    "vol_60",
    "rsi_14",
    "macd_hist",
    "volume_z",
    "rel_strength_60",
    "beta_120",
    "dist_52w_high",
    "mkt_ret_20",
    "mkt_vol_20",
    "mkt_trend_200",
]
RANKED: list[str] = []  # cross-sectional ranks tested: worse out-of-sample (AUC 0.507), so dropped
FEATURES = BASE_FEATURES

# Extra NIFTY 50 names used ONLY to enlarge the training set (more rows, same features).
TRAIN_EXTRA = [
    "ASIANPAINT",
    "AXISBANK",
    "BAJAJ-AUTO",
    "BAJAJFINSV",
    "BRITANNIA",
    "CIPLA",
    "COALINDIA",
    "DIVISLAB",
    "EICHERMOT",
    "GRASIM",
    "HEROMOTOCO",
    "HINDALCO",
    "INDUSINDBK",
    "JSWSTEEL",
    "LT",
    "NTPC",
    "POWERGRID",
    "SBILIFE",
    "HDFCLIFE",
    "TECHM",
    "TITAN",
    "ULTRACEMCO",
    "WIPRO",
    "ADANIENT",
    "ADANIPORTS",
    "APOLLOHOSP",
    "TATACONSUM",
    "BPCL",
    "SHRIRAMFIN",
    "TRENT",
]

FEATURE_LABELS = {
    "ret_5": "1-week price change",
    "ret_20": "1-month price change",
    "ret_60": "3-month price change",
    "mom_12_1": "12-month momentum",
    "vol_20": "recent volatility",
    "vol_60": "3-month volatility",
    "rsi_14": "RSI (overbought/oversold)",
    "macd_hist": "MACD trend signal",
    "volume_z": "unusual trading volume",
    "rel_strength_60": "3-month strength vs NIFTY",
    "beta_120": "sensitivity to the market (beta)",
    "dist_52w_high": "distance from 52-week high",
    "mkt_ret_20": "NIFTY 1-month trend",
    "mkt_vol_20": "market volatility",
    "mkt_trend_200": "NIFTY vs its 200-day average",
    "ret_5_xs": "1-week change vs other stocks",
    "ret_20_xs": "1-month change vs other stocks",
    "mom_12_1_xs": "12-month momentum vs other stocks",
    "vol_60_xs": "volatility vs other stocks",
    "dist_52w_high_xs": "nearness to 52w high vs other stocks",
    "beta_120_xs": "beta vs other stocks",
    "volume_z_xs": "unusual volume vs other stocks",
}


def _rsi(close: pd.Series, n: int = 14) -> pd.Series:
    d = close.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    rs = up / dn.replace(0, np.nan)
    return 100 - 100 / (1 + rs)


def _market_frame(period: str) -> pd.DataFrame:
    m = benchmark_history(period)["Close"]
    r = m.pct_change()
    return pd.DataFrame(
        {
            "mkt_close": m,
            "mkt_ret": r,
            "mkt_ret_20": m.pct_change(20),
            "mkt_vol_20": r.rolling(20).std() * np.sqrt(252),
            "mkt_trend_200": m / m.rolling(200).mean() - 1,
        }
    )


def symbol_features(symbol: str, mkt: pd.DataFrame, period: str = "10y") -> pd.DataFrame:
    px = stock_history(symbol, period) if symbol in {s.symbol for s in UNIVERSE} else history(f"{symbol}.NS", period)
    c, v = px["Close"], px["Volume"]
    r = c.pct_change()
    df = pd.DataFrame(index=px.index)
    df["ret_5"] = c.pct_change(5)
    df["ret_20"] = c.pct_change(20)
    df["ret_60"] = c.pct_change(60)
    df["mom_12_1"] = c.shift(21) / c.shift(252) - 1
    df["vol_20"] = r.rolling(20).std() * np.sqrt(252)
    df["vol_60"] = r.rolling(60).std() * np.sqrt(252)
    df["rsi_14"] = _rsi(c)
    ema12, ema26 = c.ewm(span=12).mean(), c.ewm(span=26).mean()
    macd = ema12 - ema26
    df["macd_hist"] = (macd - macd.ewm(span=9).mean()) / c
    lv = np.log1p(v.replace(0, np.nan))
    df["volume_z"] = (lv - lv.rolling(20).mean()) / lv.rolling(20).std()
    df["dist_52w_high"] = c / c.rolling(252).max() - 1

    df = df.join(mkt, how="left")
    df["rel_strength_60"] = df["ret_60"] - df["mkt_close"].pct_change(60)
    cov = r.rolling(120).cov(df["mkt_ret"])
    df["beta_120"] = cov / df["mkt_ret"].rolling(120).var()

    # Label: excess return over the next HORIZON_DAYS trading days
    fwd_stock = c.shift(-HORIZON_DAYS) / c - 1
    fwd_mkt = df["mkt_close"].shift(-HORIZON_DAYS) / df["mkt_close"] - 1
    df["fwd_excess"] = fwd_stock - fwd_mkt
    df["label"] = (df["fwd_excess"] > 0).astype(float)
    df.loc[df["fwd_excess"].isna(), "label"] = np.nan

    df["symbol"] = symbol
    df["close"] = c
    df.index.name = "date"
    return df


def build_panel(period: str = "10y", training: bool = False) -> pd.DataFrame:
    mkt = _market_frame(period)
    frames = []
    symbols = [s.symbol for s in UNIVERSE] + (TRAIN_EXTRA if training else [])
    for sym in symbols:
        try:
            frames.append(symbol_features(sym, mkt, period))
        except Exception as e:  # one bad ticker must not kill training
            log.debug("build_panel: degraded gracefully", exc_info=True)
            log.info(f"[features] skip {sym}: {e}")
    panel = pd.concat(frames)
    panel.index.name = "date"
    panel = panel.reset_index()
    panel = panel.dropna(subset=[f for f in BASE_FEATURES if f != "mom_12_1"])
    # Cross-sectional ranks per date (0..1): removes the market-wide component so the model
    # learns which stocks beat the others, which is what 'beat the index' needs.
    for f in RANKED:
        panel[f + "_xs"] = panel.groupby("date")[f].rank(pct=True)
    return panel
