"""A price source that answers with no rows must cost one metric, never the whole request.

Regression: Yahoo Finance answers a throttled client with an empty frame. That used to surface as a
bare RuntimeError outside DATA_ERRORS, so one missing sector index (^CNXFIN) failed /api/metrics.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
import pytest

from app.data import prices
from app.data.universe import get_stock
from app.errors import DATA_ERRORS, NoPriceDataError
from app.metrics.pillars import macro


class _EmptyTicker:
    def __init__(self, _ticker: str) -> None:
        pass

    def history(self, **_kwargs: Any) -> pd.DataFrame:
        return pd.DataFrame()


def _closes(n: int = 300, seed: int = 7) -> pd.Series:
    idx = pd.bdate_range("2024-01-01", periods=n)
    walk = np.exp(np.cumsum(np.random.default_rng(seed).normal(0.0005, 0.01, n)))
    return pd.Series(100 * walk, index=idx)


def test_an_empty_price_response_raises_a_named_data_error(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(prices, "FROZEN", False)
    monkeypatch.setattr(prices.yf, "Ticker", _EmptyTicker)
    monkeypatch.setattr(prices, "cached", lambda _ns, _key, _ttl, fn: fn())
    with pytest.raises(NoPriceDataError, match=r"\^CNXFIN"):
        prices.history("^CNXFIN", "2y")
    assert issubclass(NoPriceDataError, DATA_ERRORS)


def test_a_missing_sector_index_skips_only_that_metric(monkeypatch: pytest.MonkeyPatch) -> None:
    close = _closes()
    bench = pd.DataFrame({"Close": _closes(seed=11)})

    def history(ticker: str, _period: str = "10y") -> pd.DataFrame:
        if ticker == "^CNXFIN":
            raise NoPriceDataError(f"no price data for {ticker}")
        return pd.DataFrame({"Close": _closes(seed=3)})

    monkeypatch.setattr(macro, "cached", lambda *_args: {"BAJFINANCE": 0.004})
    monkeypatch.setattr(macro, "history", history)
    monkeypatch.setattr(macro, "benchmark_history", lambda _period="10y": bench)

    added: list[str] = []
    macro.macro_metrics(lambda **m: added.append(m["id"]), get_stock("BAJFINANCE"), "BAJFINANCE", close, close.pct_change())

    assert "sector_strength" not in added
    assert {"rate_sensitivity", "sens_inr", "sens_bz="} <= set(added)


def test_only_isolated_misprints_are_dropped() -> None:
    from app.api.market import drop_misprints

    idx = pd.bdate_range("2020-01-01", periods=30)
    close = pd.Series(np.linspace(33.0, 36.0, 30), index=idx)
    close.iloc[10] = 0.34  # a one-day vendor misprint at 1% of the price
    close.iloc[20] *= 0.85  # a genuine 15% fall stays exactly as reported
    clean = drop_misprints(close)
    assert idx[10] not in clean.index
    assert len(clean) == 29
    assert clean.loc[idx[20]] == close.loc[idx[20]]
