"""Configuration is resolved from the environment once at import, so each case runs in a fresh interpreter."""

import json
import os
import subprocess
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
KEYS = ("OPENROUTER_API_KEY", "DEEPSEEK_API", "LLM_BASE_URL", "MODEL_FAST", "MODEL_STRONG", "CORS_ORIGINS", "DATA_MODE")


def _config(**env: str) -> dict:
    # Explicit empty strings stop python-dotenv from filling these from a developer's local .env.
    clean = dict.fromkeys(KEYS, "")
    clean.update(env)
    code = (
        "import json; from app import config as c; print(json.dumps({"
        "'key': c.OPENROUTER_API_KEY, 'base': c.OPENROUTER_BASE_URL, 'fast': c.MODEL_FAST, "
        "'strong': c.MODEL_STRONG, 'cors': c.CORS_ORIGINS, 'frozen': c.FROZEN}))"
    )
    out = subprocess.run([sys.executable, "-c", code], cwd=BACKEND, env={**os.environ, **clean}, capture_output=True, text=True, check=True)
    return json.loads(out.stdout.strip().splitlines()[-1])


def test_deepseek_key_alias_points_at_deepseek_endpoint() -> None:
    c = _config(DEEPSEEK_API="sk-test", MODEL_FAST="deepseek-flash")
    assert c["key"] == "sk-test"
    assert c["base"] == "https://api.deepseek.com"
    assert c["strong"] == "deepseek-flash"  # strong tier falls back to the fast model


def test_openrouter_key_keeps_openrouter_endpoint() -> None:
    c = _config(OPENROUTER_API_KEY="or-test", DEEPSEEK_API="sk-ignored", MODEL_FAST="a", MODEL_STRONG="b")
    assert c["key"] == "or-test"
    assert c["base"] == "https://openrouter.ai/api/v1"
    assert (c["fast"], c["strong"]) == ("a", "b")


def test_no_key_means_no_billable_provider() -> None:
    c = _config()
    assert c["key"] == ""
    assert c["fast"] == ""


def test_cors_origins_are_parsed_and_trimmed() -> None:
    assert _config(CORS_ORIGINS=" https://a.example , ,https://b.example ")["cors"] == ["https://a.example", "https://b.example"]
    assert _config()["cors"] == ["http://localhost:5173", "http://127.0.0.1:5173"]


def test_live_mode_is_the_default() -> None:
    assert _config()["frozen"] is False
