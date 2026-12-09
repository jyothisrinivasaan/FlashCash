"""Risk Manager: hard limits, risk metrics, stress tests and the rate-hike event study.

Runs on seeded synthetic prices, so it is deterministic and needs no market data.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from app.config import CASH_FLOOR, MAX_DRAWDOWN, MAX_POSITION, MAX_SECTOR
from app.risk import portfolio


def test_profile_can_only_tighten_limits() -> None:
    loose = portfolio._limits({"max_position": 0.9, "max_sector": 0.9, "max_drawdown": 0.9, "cash_floor": 0.0})
    assert loose == {"max_position": MAX_POSITION, "max_sector": MAX_SECTOR, "max_drawdown": MAX_DRAWDOWN, "cash_floor": CASH_FLOOR}

    tight = portfolio._limits({"max_position": 0.05, "max_sector": 0.15, "max_drawdown": 0.05, "cash_floor": 0.4})
    assert tight == {"max_position": 0.05, "max_sector": 0.15, "max_drawdown": 0.05, "cash_floor": 0.4}


def test_default_limits_match_config() -> None:
    assert portfolio._limits(None) == portfolio._limits({})
    assert portfolio._limits(None)["max_position"] == MAX_POSITION


def _symbols(px: pd.DataFrame) -> list[str]:
    return [c for c in px.columns if c != "NIFTY"]


def test_risk_metrics_are_coherent(synthetic_prices: pd.DataFrame) -> None:
    weights = dict.fromkeys(_symbols(synthetic_prices)[:5], 0.18)
    m = portfolio.risk_metrics(weights, synthetic_prices)
    assert m["cvar95_daily"] >= m["var95_daily"] > 0  # expected shortfall is never smaller than VaR
    assert m["max_drawdown_2y"] <= 0
    assert m["vol_annual"] > 0
    assert 0 < m["beta"] < 2
    assert m["equity_curve"] and {"date", "value"} <= set(m["equity_curve"][0])


def test_rate_hike_event_study_detects_sensitivity() -> None:
    idx = pd.bdate_range("2021-01-01", "2023-12-29")
    px = pd.DataFrame({"NIFTY": 100.0, "SENSITIVE": 100.0, "NEUTRAL": 100.0}, index=idx)
    for d in portfolio.RBI_HIKES:
        pos = idx.searchsorted(pd.Timestamp(d))
        px.iloc[pos:, px.columns.get_loc("SENSITIVE")] *= 0.97  # falls 3% on every hike day
    sens = portfolio.rate_hike_sensitivity(px, window=5)
    assert sens["NEUTRAL"] == pytest.approx(0.0, abs=1e-9)
    assert sens["SENSITIVE"] == pytest.approx(-0.03, abs=1e-9)


def test_stress_tests_cover_history_and_rate_hike(synthetic_prices: pd.DataFrame) -> None:
    held = _symbols(synthetic_prices)[:4]
    weights = {**dict.fromkeys(held, 0.2), "CASH": 0.2}
    out = portfolio.stress_tests(weights, synthetic_prices)
    names = {s["scenario"] for s in out}
    assert {"covid_crash_2020", "rate_hikes_2022", "taper_2013", "rate_hike_50bp"} <= names
    for s in out:
        if "portfolio_return" in s:
            seg = synthetic_prices.loc[portfolio.SCENARIOS[s["scenario"]][0] : portfolio.SCENARIOS[s["scenario"]][1]]
            expected = sum(0.2 * (seg[k].iloc[-1] / seg[k].iloc[0] - 1) for k in held)
            assert s["portfolio_return"] == pytest.approx(expected, abs=1e-4)  # cash contributes nothing


@pytest.fixture
def forecasts(monkeypatch: pytest.MonkeyPatch, synthetic_prices: pd.DataFrame) -> dict[str, float]:
    """Offline market (synthetic prices, fixed market caps) plus forecasts from 40% to 64%."""
    pytest.importorskip("pypfopt")
    syms = _symbols(synthetic_prices)
    monkeypatch.setattr(portfolio, "closes", lambda _period="10y": synthetic_prices)
    monkeypatch.setattr(portfolio, "company_info", lambda sym: {"marketCap": 1e12 * (1 + syms.index(sym) % 3)})
    return {s: 0.40 + 0.02 * i for i, s in enumerate(syms)}


def test_portfolio_respects_every_hard_limit(forecasts: dict[str, float]) -> None:
    out = portfolio.build_portfolio(forecasts, capital=1_000_000)
    w = out["weights"]
    held = {k: v for k, v in w.items() if k != "CASH"}
    assert out["limit_breaches"] == []
    assert max(held.values()) <= MAX_POSITION + 1e-6
    assert max(out["sectors"].values()) <= MAX_SECTOR + 1e-6
    assert w["CASH"] >= CASH_FLOOR - 1e-3
    assert sum(w.values()) == pytest.approx(1.0, abs=1e-3)
    assert sum(out["amounts_inr"].values()) == pytest.approx(1_000_000, rel=1e-3)
    assert any(s["scenario"] == "rate_hike_50bp" for s in out["stress"])


def test_cautious_profile_tightens_the_book(forecasts: dict[str, float]) -> None:
    profile = {"max_position": 0.10, "max_sector": 0.30, "cash_floor": 0.25}
    out = portfolio.build_portfolio(forecasts, profile=profile)
    held = {k: v for k, v in out["weights"].items() if k != "CASH"}
    assert max(held.values()) <= 0.10 + 1e-6
    assert max(out["sectors"].values()) <= 0.30 + 1e-6
    assert out["weights"]["CASH"] >= 0.25 - 1e-3
    assert out["limits"]["max_position"] == 0.10


def test_views_follow_forecast_direction(forecasts: dict[str, float]) -> None:
    out = portfolio.build_portfolio(forecasts)
    views = out["views"]
    lowest, highest = min(forecasts, key=forecasts.get), max(forecasts, key=forecasts.get)
    assert views[lowest] < 0 < views[highest]  # below 50% is a negative view
    assert all(np.isfinite(v) for v in views.values())
