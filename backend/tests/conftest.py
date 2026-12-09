"""Shared fixtures. Every unit test runs offline: no network, no LLM, no model downloads."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from app.guard import injection

# Rules-only guard in unit tests: never download the DeBERTa classifier.
injection._clf_state = "failed"

# Thirteen real universe symbols across five sectors, so position and sector caps are both feasible.
PORTFOLIO_SYMBOLS = [
    "HDFCBANK",
    "ICICIBANK",
    "SBIN",
    "TCS",
    "INFY",
    "HCLTECH",
    "HINDUNILVR",
    "ITC",
    "NESTLEIND",
    "SUNPHARMA",
    "DRREDDY",
    "RELIANCE",
    "ONGC",
]


@pytest.fixture(scope="session")
def synthetic_prices() -> pd.DataFrame:
    """Seeded geometric random walks (2012-2024 business days) with a shared market factor and a NIFTY column."""
    rng = np.random.default_rng(42)
    idx = pd.bdate_range("2012-01-02", "2024-12-31")
    market = rng.normal(0.0004, 0.010, len(idx))
    cols = {}
    for i, sym in enumerate(PORTFOLIO_SYMBOLS):
        beta = 0.6 + 0.05 * i
        idio = rng.normal(0.0001 * (i % 4), 0.012, len(idx))
        cols[sym] = 100 * np.exp(np.cumsum(beta * market + idio))
    px = pd.DataFrame(cols, index=idx)
    px["NIFTY"] = 100 * np.exp(np.cumsum(market))
    return px
