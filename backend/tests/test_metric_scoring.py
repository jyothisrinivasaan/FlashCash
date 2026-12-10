"""Pillar scoring: universe percentiles are oriented so that 1.0 is always 'better', and
pillar scores are 0-100 averages that ignore missing data."""

from __future__ import annotations

import math

import pytest

from app.metrics import engine


def _metric(mid: str, value: float | None, better: str | None, pillar: str = "quality") -> dict:
    return {"id": mid, "value": value, "better": better, "pillar": pillar}


def _universe(values: dict[str, float | None], mid: str = "roe", better: str = "higher", pillar: str = "quality") -> dict[str, dict]:
    return {sym: {"metrics": [_metric(mid, v, better, pillar)]} for sym, v in values.items()}


def test_higher_is_better_ranks_the_largest_value_top() -> None:
    res = _universe({"A": 5.0, "B": 10.0, "C": 15.0, "D": 20.0, "E": 25.0})
    engine._assign_percentiles(res)
    pct = {s: r["metrics"][0]["percentile"] for s, r in res.items()}
    assert pct["E"] > pct["D"] > pct["C"] > pct["B"] > pct["A"]
    assert all(0 <= p <= 1 for p in pct.values())


def test_lower_is_better_inverts_the_ranking() -> None:
    res = _universe({"A": 8.0, "B": 15.0, "C": 22.0, "D": 40.0}, mid="pe", better="lower", pillar="valuation")
    engine._assign_percentiles(res)
    pct = {s: r["metrics"][0]["percentile"] for s, r in res.items()}
    assert pct["A"] > pct["D"]  # the cheapest stock scores best on valuation


def test_too_few_or_invalid_values_get_no_percentile() -> None:
    res = _universe({"A": 1.0, "B": float("nan"), "C": None, "D": 3.0, "E": math.inf})
    engine._assign_percentiles(res)
    assert all("percentile" not in r["metrics"][0] for r in res.values())  # only two valid values


def test_unranked_metrics_are_left_alone() -> None:
    res = _universe({s: float(i) for i, s in enumerate("ABCDE")}, better=None)
    engine._assign_percentiles(res)
    assert all("percentile" not in r["metrics"][0] for r in res.values())


def test_pillar_scores_cover_all_ten_pillars() -> None:
    metrics = [
        {**_metric("roe", 1, "higher", "quality"), "percentile": 0.8},
        {**_metric("roce", 1, "higher", "quality"), "percentile": 0.6},
        {**_metric("pe", 1, "lower", "valuation"), "percentile": 0.25},
        _metric("unscored", 1, None, "growth"),
    ]
    pillars = engine._pillar_scores(metrics)
    assert set(pillars) == {pid for pid, _, _ in engine.PILLARS}
    assert pillars["quality"]["score"] == 70
    assert pillars["quality"]["n"] == 2
    assert pillars["valuation"]["score"] == 25
    assert pillars["growth"]["score"] is None
    assert pillars["growth"]["n"] == 0


def test_average_pillars_ignores_missing_scores() -> None:
    results = [
        {"pillars": {"quality": {"score": 60}, "growth": {"score": None}}},
        {"pillars": {"quality": {"score": 80}, "growth": {"score": 40}}},
    ]
    assert engine._average_pillars(results) == {"quality": 70, "growth": 40}


@pytest.mark.parametrize("value", [None, float("nan"), float("inf"), -float("inf")])
def test_invalid_numbers_are_rejected(value: float | None) -> None:
    assert not engine.is_valid(value)


@pytest.mark.parametrize("value", [0, 0.0, -3.5, 1e9])
def test_valid_numbers_are_accepted(value: float) -> None:
    assert engine.is_valid(value)
