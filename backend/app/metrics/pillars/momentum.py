"""Momentum and risk pillar: how has the price behaved?"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

from ...data.prices import benchmark_history
from ...data.universe import Stock
from ..common import AddMetric, fmt_crore, fmt_num, fmt_pct, sparkline
from ..scores import wilder_rsi


def momentum_metrics(add: AddMetric, stock: Stock, close: pd.Series, px: pd.DataFrame) -> tuple[str, pd.Series]:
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
            display=fmt_pct(v),
            better="higher",
            why="Last year's winners have tended to keep winning for a while.",
            research="Jegadeesh & Titman (1993); Carhart (1997)",
            series=sparkline(close.iloc[-260::5]),
        )
    v = float(close.iloc[-1] / close.iloc[-22] - 1)
    pm(
        id="ret_1m",
        name="1-month return",
        value=v,
        display=fmt_pct(v),
        why="Very recent move; short-term moves often partly reverse.",
        research="Short-term reversal (Jegadeesh 1990)",
    )
    v = float(close.iloc[-1] / close.iloc[-64] - 1 - (mkt.iloc[-1] / mkt.iloc[-64] - 1))
    pm(
        id="rel_strength_3m",
        name="3-month return vs NIFTY",
        value=v,
        display=fmt_pct(v),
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
        display=fmt_pct(v),
        better="higher",
        why="Stocks near their 52-week high have tended to keep doing well.",
        research="George & Hwang (2004)",
    )
    v = float(close.iloc[-1] / close.iloc[-200:].mean() - 1)
    pm(
        id="ma200_gap",
        name="Price vs 200-day average",
        value=v,
        display=fmt_pct(v),
        better="higher",
        why="Above its long-term average = uptrend.",
        research="Trend rules (Brock, Lakonishok & LeBaron 1992)",
    )
    vol1y = float(r.iloc[-252:].std() * math.sqrt(252))
    pm(
        id="vol_1y",
        name="Volatility (1 year, annualised)",
        value=vol1y,
        display=fmt_pct(vol1y),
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
        display=fmt_num(beta),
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
            display=fmt_pct(idio),
            better="lower",
            why="Bumpiness not explained by the market.",
            research="Ang, Hodrick, Xing & Zhang (2006)",
        )
    v = float(r.iloc[-21:].max())
    pm(
        id="max_day",
        name="Largest daily gain (1 month)",
        value=v,
        display=fmt_pct(v),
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
            display=fmt_pct(v),
            better="higher",
            why="The worst fall from a peak in this period. This is what holding it felt like at its worst.",
            research="Drawdown as experienced risk",
            series=sparkline(dd.iloc[::5]),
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
        display=fmt_pct(v, 2),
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
        display=fmt_crore(adv),
        better="higher",
        why="How easily shares can be bought or sold without moving the price.",
        research="Liquidity",
    )
    ami = float((r.iloc[-60:].abs() / tv.replace(0, np.nan)).mean() * 1e9)
    pm(
        id="amihud",
        name="Amihud illiquidity (×1e-9)",
        value=ami,
        display=fmt_num(ami, 4),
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
        display=fmt_num(vz),
        why="Unusually high volume shows a burst of attention.",
        research="High-volume return premium (Gervais, Kaniel & Mingelgrin 2001)",
        flag="warn" if abs(vz) > 2.5 else None,
    )
    rsi = wilder_rsi(close)
    pm(
        id="rsi",
        name="RSI (14 days)",
        value=rsi,
        display=fmt_num(rsi, 0),
        why="Above 70 often called 'overbought', below 30 'oversold'. Weak evidence; shown with caution.",
        research="Technical indicator (limited academic support)",
        flag="warn" if rsi > 70 or rsi < 30 else None,
    )
    return last_date, r
