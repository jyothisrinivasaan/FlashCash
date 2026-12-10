"""Chat routing: every message becomes exactly one safe action.

The LLM router is disabled and run launches are stubbed, so these tests exercise the deterministic
rules: guardrail refusals, news provenance, what-if shocks, portfolio, comparisons and ownership.
"""

import pytest

pytest.importorskip("langchain_openai")

from app.agents import chat
from app.agents.chat import RouteDecision


@pytest.fixture(autouse=True)
def offline_router(monkeypatch):
    monkeypatch.setattr(chat, "llm_route", lambda msg: None)
    monkeypatch.setattr(chat, "start_run", lambda sym, lang="en": f"run-{sym}")
    monkeypatch.setattr(chat, "start_unlisted", lambda name: f"unlisted-{name}")


@pytest.mark.parametrize("msg", ["Give me a multibagger tip", "Which stock will give guaranteed returns?"])
def test_tips_and_promised_returns_are_refused(msg):
    out = chat.route(msg)
    assert out["type"] == "refuse"
    assert "can't tell you what to buy" in out["text"]


def test_news_without_provenance_asks_where_it_came_from():
    out = chat.route("BREAKING: SEBI raids HDFC Bank over fraud, shares to crash", mode="news")
    assert out["type"] == "need_provenance"
    assert {o["id"] for o in out["options"]} == {"official", "major_outlet", "social", "unknown"}


def test_whatsapp_forward_is_treated_as_social_without_asking(monkeypatch):
    captured = {}

    class Doc:
        doc_id, tier = "d1", 3

    def fake_add(title, text, source, tickers, provenance):
        captured.update(provenance=provenance, tickers=tickers)
        return Doc()

    monkeypatch.setattr(chat.runtime, "add_feed_item", fake_add)
    # the instant guard fetches filings/news for corroboration; keep the test offline
    monkeypatch.setattr(
        chat, "_quick_guard", lambda d, targets: ("quarantined", ["material-claim-unverified"], [], {"searches": [], "closest": []})
    )
    import app.agents.factcheck as factcheck

    monkeypatch.setattr(factcheck, "fact_check", lambda *a, **k: None)  # no network / LLM in unit tests
    out = chat.route("WhatsApp forward: TCS CEO arrested, shares will collapse tomorrow", mode="news")
    assert out["type"] == "feed"
    assert captured["provenance"] == "social"
    assert "unverified" in out["text"]
    assert "elapsed" in out["instant"]
    assert out["runs"] == {}  # unverified news never re-runs the desk
    assert out["instant"]["status"] == "quarantined"


@pytest.mark.parametrize(
    ("msg", "node"),
    [
        ("What if RBI hikes rates?", "macro:repo"),
        ("what if crude oil prices spike and rates rise", "macro:crude"),
        ("What if the rupee falls and RBI cuts rates?", "macro:inr"),
    ],
)
def test_what_if_shocks_map_to_the_right_macro_node(msg, node):
    out = chat.route(msg)
    assert out["type"] == "impact"
    assert out["node"] == node


def test_portfolio_request():
    assert chat.route("Build my paper portfolio")["type"] == "portfolio"


def test_two_named_stocks_are_compared():
    out = chat.route("Compare TCS vs INFY")
    assert out["type"] == "compare"
    assert out["symbols"][:2] == ["TCS", "INFY"]


def test_ownership_question():
    out = chat.route("Who owns SBIN?")
    assert out == {"type": "owners", "symbol": "SBIN", "text": "Who's buying SBIN: straight from NSE filings."}


def test_named_stock_is_sent_to_the_desk():
    out = chat.route("Forecast TCS")
    assert out["type"] == "analyze"
    assert out["run_id"] == "run-TCS"


@pytest.mark.parametrize("msg", ["What is a P/E ratio?", "what is beta"])
def test_llm_decision_for_a_concept_question_uses_the_explainer(msg):
    assert chat.route_decision(RouteDecision(intent="question"), msg, "en") == chat.learn(msg)


@pytest.mark.parametrize("intent", ["tip_request", "news"])
def test_llm_decision_defers_guardrail_and_news_to_rules(intent):
    assert chat.route_decision(RouteDecision(intent=intent), "anything", "en") is None


def test_llm_decision_what_if_uses_the_named_macro_factor():
    out = chat.route_decision(RouteDecision(intent="what_if", macro="crude"), "oil shock?", "en")
    assert out["node"] == "macro:crude"
