"""Live data contains NaN/inf; the API must still emit strict, browser-parseable JSON."""

import json
import math

from app.jsonsafe import SafeJSONResponse, json_safe


def test_non_finite_floats_become_null() -> None:
    assert json_safe(float("nan")) is None
    assert json_safe(float("inf")) is None
    assert json_safe(float("-inf")) is None


def test_finite_values_and_other_types_are_untouched() -> None:
    assert json_safe(0.25) == 0.25
    assert json_safe(0.0) == 0.0
    assert json_safe(7) == 7
    assert json_safe("NaN") == "NaN"  # strings are data, not numbers
    assert json_safe(None) is None
    assert json_safe(True) is True


def test_nested_structures_are_cleaned_recursively() -> None:
    raw = {"pagerank": [0.1, float("nan")], "node": {"beta": float("inf"), "name": "TCS"}, "pair": (1.0, float("nan"))}
    assert json_safe(raw) == {"pagerank": [0.1, None], "node": {"beta": None, "name": "TCS"}, "pair": [1.0, None]}


def test_response_renders_strict_json() -> None:
    body = SafeJSONResponse({"p": float("nan"), "ok": 0.508, "label": "₹13.37 L Cr"}).body
    text = body.decode("utf-8")
    assert "NaN" not in text and "Infinity" not in text
    parsed = json.loads(text)
    assert parsed["p"] is None
    assert math.isclose(parsed["ok"], 0.508)
    assert parsed["label"] == "₹13.37 L Cr"  # non-ASCII kept readable, not \u-escaped
