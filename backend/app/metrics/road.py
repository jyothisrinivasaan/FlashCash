"""'The road ahead' for a stock: a 4-week probability fan + upcoming events on the timeline.

Fan: 5,000 bootstrap paths of 20 trading days, resampling the stock's own last-2-years daily
returns (keeps fat tails), with the drift tilted by the desk forecast's implied excess return.
Events: upcoming NSE board meetings and corporate actions (ex-dates).
"""

from __future__ import annotations

import logging

import numpy as np
import pandas as pd

from ..config import HORIZON_DAYS
from ..data import nse_extra as nse
from ..data.prices import stock_history
from ..data.universe import get_stock
from ..errors import DATA_ERRORS

log = logging.getLogger(__name__)


def road_ahead(symbol: str, prob: float | None = None, n_paths: int = 5000) -> dict:
    sym = get_stock(symbol).symbol
    close = stock_history(sym, "10y")["Close"]
    rets = close.pct_change().dropna().iloc[-504:].values
    last = float(close.iloc[-1])
    rng = np.random.default_rng(7)
    sample = rng.choice(rets - rets.mean(), size=(n_paths, HORIZON_DAYS))  # de-meaned, then tilted
    # forecast tilt: 60% -> about +1% excess over 4 weeks (small, honest)
    tilt = ((prob if prob is not None else 0.5) - 0.5) * 0.10 / HORIZON_DAYS
    paths = last * np.cumprod(1 + sample + tilt + max(rets.mean(), 0) * 0.5, axis=1)
    bdays = pd.bdate_range(close.index[-1] + pd.Timedelta(days=1), periods=HORIZON_DAYS)
    qs = np.percentile(paths, [5, 25, 50, 75, 95], axis=0)
    fan = [
        {
            "date": str(d.date()),
            "p5": round(float(qs[0, i]), 2),
            "p25": round(float(qs[1, i]), 2),
            "p50": round(float(qs[2, i]), 2),
            "p75": round(float(qs[3, i]), 2),
            "p95": round(float(qs[4, i]), 2),
        }
        for i, d in enumerate(bdays)
    ]
    history = [{"date": str(d.date()), "close": round(float(v), 2)} for d, v in close.iloc[-40:].items()]
    end = paths[:, -1]
    events = []
    now = pd.Timestamp.now().normalize()
    horizon_end = bdays[-1] + pd.Timedelta(days=30)
    try:
        for b in nse.board_meetings(sym):
            d = pd.to_datetime(b["date"], dayfirst=True, errors="coerce")
            if pd.notna(d) and now <= d <= horizon_end:
                events.append(
                    {
                        "date": str(d.date()),
                        "type": "board",
                        "label": b["purpose"] or "Board meeting",
                        "detail": (b.get("desc") or "")[:200],
                        "url": nse.nse_url("board", sym),
                    }
                )
    except DATA_ERRORS:
        log.debug("NSE board meetings unavailable for %s", sym, exc_info=True)
    try:
        for a in nse.corporate_actions(sym):
            d = pd.to_datetime(a.get("ex_date"), dayfirst=True, errors="coerce")
            if pd.notna(d) and now <= d <= horizon_end:
                events.append({"date": str(d.date()), "type": "action", "label": a["subject"], "url": nse.nse_url("actions", sym)})
    except DATA_ERRORS:
        log.debug("NSE corporate actions unavailable for %s", sym, exc_info=True)
    events.append({"date": fan[-1]["date"], "type": "horizon", "label": "Forecast horizon (4 weeks): graded on the Report Card"})
    return {
        "symbol": sym,
        "last": last,
        "last_date": str(close.index[-1].date()),
        "history": history,
        "fan": fan,
        "events": sorted(events, key=lambda e: e["date"]),
        "odds": {
            "up": float((end > last).mean()),
            "up_5": float((end > last * 1.05).mean()),
            "down_5": float((end < last * 0.95).mean()),
            "down_10": float((end < last * 0.90).mean()),
        },
        "range_90": [round(float(np.percentile(end, 5)), 2), round(float(np.percentile(end, 95)), 2)],
        "method": "5,000 bootstrap paths from the stock's own last 2 years of daily returns, tilted by the desk forecast",
    }
