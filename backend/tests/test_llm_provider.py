"""Provider selection: an explicit override wins, then a configured API key, then local Claude Code, then offline."""

import pytest

pytest.importorskip("langchain_openai")

from app import llm


@pytest.fixture
def no_override(monkeypatch) -> None:
    monkeypatch.delenv("LLM_PROVIDER", raising=False)
    monkeypatch.delenv("CLAUDE_BIN", raising=False)
    monkeypatch.setattr(llm, "_claude_bin", lambda: None)


def test_forced_provider_wins(monkeypatch) -> None:
    monkeypatch.setenv("LLM_PROVIDER", "offline")
    monkeypatch.setattr(llm, "OPENROUTER_API_KEY", "sk-real")
    monkeypatch.setattr(llm, "MODEL_FAST", "deepseek-flash")
    assert llm.provider() == "offline"
    assert llm.llm_available() is False


def test_unknown_override_is_ignored(monkeypatch, no_override) -> None:
    monkeypatch.setenv("LLM_PROVIDER", "something-else")
    monkeypatch.setattr(llm, "OPENROUTER_API_KEY", "")
    assert llm.provider() == "offline"


def test_api_key_needs_a_model_id(monkeypatch, no_override) -> None:
    monkeypatch.setattr(llm, "OPENROUTER_API_KEY", "sk-real")
    monkeypatch.setattr(llm, "MODEL_FAST", "")
    assert llm.provider() == "offline"
    monkeypatch.setattr(llm, "MODEL_FAST", "deepseek-flash")
    assert llm.provider() == "openrouter"


def test_placeholder_key_is_not_used(monkeypatch, no_override) -> None:
    monkeypatch.setattr(llm, "OPENROUTER_API_KEY", "sk-or-your-key-here")
    monkeypatch.setattr(llm, "MODEL_FAST", "x")
    assert llm.provider() == "offline"


def test_claude_code_is_the_local_fallback(monkeypatch, no_override) -> None:
    monkeypatch.setattr(llm, "OPENROUTER_API_KEY", "")
    monkeypatch.setattr(llm, "_claude_bin", lambda: "/usr/bin/claude")
    assert llm.provider() == "claude_code"
    assert llm.model_names() == ("claude-code:haiku", "claude-code:sonnet")


def test_extract_json_handles_fenced_and_chatty_output() -> None:
    assert llm._extract_json('Sure!\n```json\n{"a": 1}\n```') == '{"a": 1}'
    assert llm._extract_json('noise {"b": [1, 2]} trailing') == '{"b": [1, 2]}'
