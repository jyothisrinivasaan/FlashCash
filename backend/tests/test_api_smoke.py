"""End-to-end API smoke test: every parameter-free GET route answers without a server error,
returns strict JSON and carries the security and disclosure headers.

Needs the full backend stack (LightGBM, NetworkX, market data cache), so it is skipped in the
lightweight CI job and runs locally / in the container.
"""

import json

import pytest

pytest.importorskip("lightgbm")
pytest.importorskip("networkx")

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

SAMPLE = {"{symbol}": "HDFCBANK", "{node:path}": "co:TCS"}
SKIP = ("stream", "{run_id}", "/api/kg/path")  # live-run state or required query params


def _get_routes():
    for r in app.routes:
        path = getattr(r, "path", "")
        if "GET" not in getattr(r, "methods", set()) or not path.startswith("/api") or any(s in path for s in SKIP):
            continue
        for k, v in SAMPLE.items():
            path = path.replace(k, v)
        yield path


@pytest.mark.parametrize("path", list(_get_routes()))
def test_get_routes_answer_with_strict_json(path):
    r = client.get(path)
    assert r.status_code < 500, r.text[:300]
    if r.headers.get("content-type", "").startswith("application/json"):
        json.loads(r.text, parse_constant=lambda c: pytest.fail(f"non-standard JSON constant {c} in {path}"))


def test_health_reports_mode_and_disclosure():
    body = client.get("/api/health").json()
    assert body["ok"] is True
    assert "not investment advice" in body["disclosure"]


def test_security_and_disclosure_headers_are_set():
    h = client.get("/api/health").headers
    assert h["X-Content-Type-Options"] == "nosniff"
    assert h["X-Frame-Options"] == "DENY"
    assert "Referrer-Policy" in h
    assert "not investment advice" in h["X-Disclosure"]


def test_cors_rejects_unknown_origins():
    r = client.options("/api/health", headers={"Origin": "https://evil.example", "Access-Control-Request-Method": "GET"})
    assert r.headers.get("access-control-allow-origin") != "https://evil.example"


def test_unknown_symbol_is_a_clean_404():
    assert client.get("/api/company/NOTASTOCK").status_code == 404


def test_knowledge_graph_path_between_company_and_macro_factor():
    body = client.get("/api/kg/path", params={"src": "co:TCS", "dst": "macro:repo"}).json()
    assert "path" in body


def test_oversized_and_empty_inputs_are_rejected_before_reaching_the_llm():
    assert client.post("/api/chat", json={"message": "x" * 8_001}).status_code == 422
    assert client.post("/api/chat", json={"message": ""}).status_code == 422
    assert client.post("/api/feed", json={"title": "t" * 301, "text": "body"}).status_code == 422
    assert client.post("/api/feed", json={"title": "ok", "text": "body", "tickers": ["TCS"] * 21}).status_code == 422
