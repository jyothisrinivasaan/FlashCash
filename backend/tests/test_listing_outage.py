"""NSE's official equity list can refuse a client (HTTP 403 from cloud IPs). Every caller must degrade, never crash.

Regression: the refusal surfaced as an unhandled requests.HTTPError, so /api/company/{symbol} and the
unknown-symbol 404 both answered 500.
"""

from __future__ import annotations

import pytest
import requests

from app.agents import chat, screen
from app.data import listing, universe


def _refused() -> list[dict]:
    raise requests.HTTPError("403 Client Error: Forbidden for url: EQUITY_L.csv")


@pytest.fixture
def nse_list_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(listing, "equities", _refused)
    monkeypatch.setattr(listing, "resolve", lambda _msg: _refused())


@pytest.mark.usefixtures("nse_list_refused")
def test_an_unverifiable_symbol_is_a_clean_not_found() -> None:
    with pytest.raises(KeyError, match="official list"):
        universe.ensure("NOTAREALSYMBOL")


@pytest.mark.usefixtures("nse_list_refused")
def test_covered_symbols_never_need_the_list() -> None:
    assert universe.ensure("HDFCBANK").symbol == "HDFCBANK"


@pytest.mark.usefixtures("nse_list_refused")
def test_chat_does_not_guess_listing_status(monkeypatch: pytest.MonkeyPatch) -> None:
    started: list[str] = []
    monkeypatch.setattr(chat, "start_unlisted", started.append)
    assert chat._outside_universe("tell me about zomato stock", "tell me about zomato stock", "en", False, "") is None
    decision = chat.RouteDecision(intent="analyze", companies=["Zomato"])
    assert chat.route_decision(decision, "analyse Zomato", "en") is None
    assert started == []


def test_new_listings_screen_explains_instead_of_failing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(screen, "equities", _refused)
    monkeypatch.setattr(screen, "cached", lambda _ns, _key, _ttl, fn: fn())
    out = screen.new_listings()
    assert out["items"] == []
    assert "try again" in out["note"]
