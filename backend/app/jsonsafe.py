"""Strict-JSON responses for live market data.

Live feeds routinely contain NaN or infinity (a missing price, an empty filing, a zero-variance
calibration bin). Python's json module would emit the non-standard tokens `NaN`/`Infinity`, which
browsers reject, and Starlette refuses them outright. Every API response goes through
`SafeJSONResponse`, which turns non-finite floats into `null` so one bad datapoint never breaks a page.
"""

from __future__ import annotations

import json
import math
from typing import Any

from fastapi.responses import JSONResponse


def json_safe(value: Any) -> Any:
    """Recursively replace NaN / +inf / -inf floats with None; leave everything else unchanged."""
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, dict):
        return {k: json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_safe(v) for v in value]
    return value


class SafeJSONResponse(JSONResponse):
    """JSONResponse that always produces standards-compliant JSON."""

    def render(self, content: Any) -> bytes:
        return json.dumps(json_safe(content), ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode("utf-8")
