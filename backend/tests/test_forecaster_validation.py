"""Forecast validation: purged walk-forward splits never leak future labels, and the
reliability table reports calibration honestly."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

pytest.importorskip("lightgbm")
pytest.importorskip("sklearn")

from app.config import HORIZON_DAYS
from app.ml.forecaster import _reliability, walk_forward_splits


@pytest.fixture(scope="module")
def panel_dates() -> pd.Series:
    """A stock-by-date panel: three symbols on every business day for eight years."""
    days = pd.bdate_range("2015-01-01", "2022-12-30")
    return pd.Series(np.tile(days.values, 3))


def test_produces_the_requested_number_of_folds(panel_dates: pd.Series) -> None:
    assert len(list(walk_forward_splits(panel_dates, n_folds=6))) == 6


def test_training_ends_before_the_purge_and_embargo_gap(panel_dates: pd.Series) -> None:
    udates = np.sort(panel_dates.unique())
    for train, test in walk_forward_splits(panel_dates):
        last_train = panel_dates[train].max()
        first_test = panel_dates[test].min()
        gap = np.searchsorted(udates, first_test) - np.searchsorted(udates, last_train)
        # a 20-day label from the last training row must finish before the test block starts
        assert gap > HORIZON_DAYS + 5


def test_test_blocks_are_disjoint_and_move_forward(panel_dates: pd.Series) -> None:
    seen: set = set()
    previous_end = None
    for _, test in walk_forward_splits(panel_dates):
        block = set(panel_dates[test].unique())
        assert not (block & seen)
        seen |= block
        if previous_end is not None:
            assert min(block) > previous_end
        previous_end = max(block)


def test_training_window_expands(panel_dates: pd.Series) -> None:
    sizes = [train.sum() for train, _ in walk_forward_splits(panel_dates)]
    assert sizes == sorted(sizes)
    assert sizes[0] > 0


def test_reliability_bins_are_populated_and_bounded() -> None:
    rng = np.random.default_rng(0)
    p = rng.uniform(0, 1, 20_000)
    y = (rng.uniform(0, 1, p.size) < p).astype(int)  # perfectly calibrated by construction
    table = _reliability(y, p)
    assert len(table) == 10
    for row in table:
        assert row["n"] >= 30
        assert abs(row["observed"] - row["predicted"]) < 0.05


def test_reliability_skips_sparse_bins() -> None:
    p = np.array([0.55] * 40 + [0.95] * 5)
    y = np.array([1, 0] * 20 + [1] * 5)
    table = _reliability(y, p)
    assert len(table) == 1  # the five-sample bin is too thin to report
    assert table[0]["n"] == 40
