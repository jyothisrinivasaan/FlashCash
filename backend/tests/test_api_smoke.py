"""End-to-end API smoke test: every parameter-free GET route answers without a server error,
returns strict JSON and carries the security and disclosure headers.

Needs the full backend stack (LightGBM, NetworkX, a trained forecaster and the market-data
cache), so it is skipped in CI and runs locally / in the container after `python -m app.ml.forecaster`.
"""

import json

import pytest

pytest.importorskip("lightgbm")
pytest.importorskip("networkx")
pytest.importorskip("langgraph")

from app.config import MODELS_DIR

if not (MODELS_DIR / "forecaster.joblib").exists():
    pytest.skip("needs a trained forecaster: run `python -m app.ml.forecaster` first", allow_module_level=True)

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

SAMPLE = {"{symbol}": "HDFCBANK", "{node:path}": "co:TCS"}
SKIP = ("stream", "{run_id}", "/api/kg/path")  # live-run state or required query params


def _get_routes():
    """Every GET operation in the OpenAPI spec (the routers in app/api/ all publish there)."""
    for path, ops in app.openapi()["paths"].items():
        if "get" not in ops or any(s in path for s in SKIP):
            continue
        for k, v in SAMPLE.items():
            path = path.replace(k, v)
        yield path


@pytest.mark.parametrize("path", list(_get_routes()))
def test_get_routes_answer_with_strict_json(path) -> None:
    r = client.get(path)
    assert r.status_code < 500, r.text[:300]
    if r.headers.get("content-type", "").startswith("application/json"):
        json.loads(r.text, parse_constant=lambda c: pytest.fail(f"non-standard JSON constant {c} in {path}"))


def test_health_reports_mode_and_disclosure() -> None:
    body = client.get("/api/health").json()
    assert body["ok"] is True
    assert "Research and education" in body["disclosure"]
    assert "Paper trading only" in body["disclosure"]


def test_security_and_disclosure_headers_are_set() -> None:
    h = client.get("/api/health").headers
    assert h["X-Content-Type-Options"] == "nosniff"
    assert h["X-Frame-Options"] == "DENY"
    assert "Referrer-Policy" in h
    assert "Research and education" in h["X-Disclosure"]


def test_cors_rejects_unknown_origins() -> None:
    r = client.options("/api/health", headers={"Origin": "https://evil.example", "Access-Control-Request-Method": "GET"})
    assert r.headers.get("access-control-allow-origin") != "https://evil.example"


def test_every_api_route_is_registered() -> None:
    assert len(app.openapi()["paths"]) == 29  # 28 + /api/logo/{symbol}
    assert "/api/logo/{symbol}" in app.openapi()["paths"]


def test_spa_fallback_does_not_shadow_unknown_api_paths() -> None:
    assert client.get("/api/does-not-exist").status_code == 404


def test_unknown_symbol_is_a_clean_404() -> None:
    assert client.get("/api/company/NOTASTOCK").status_code == 404


def test_knowledge_graph_path_between_company_and_macro_factor() -> None:
    body = client.get("/api/kg/path", params={"src": "co:TCS", "dst": "macro:repo"}).json()
    assert "path" in body


def test_oversized_and_empty_inputs_are_rejected_before_reaching_the_llm() -> None:
    assert client.post("/api/chat", json={"message": "x" * 8_001}).status_code == 422
    assert client.post("/api/chat", json={"message": ""}).status_code == 422
    assert client.post("/api/feed", json={"title": "t" * 301, "text": "body"}).status_code == 422
    assert client.post("/api/feed", json={"title": "ok", "text": "body", "tickers": ["TCS"] * 21}).status_code == 422
