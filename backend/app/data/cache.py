"""Tiny disk cache with TTL, so sources aren't hammered and the demo survives outages."""

from __future__ import annotations

import hashlib
import json
import pickle
import time
from collections.abc import Callable
from pathlib import Path
from typing import TypeVar

from ..config import CACHE_DIR, SNAPSHOT_DIR

T = TypeVar("T")


def _path(namespace: str, key: str, ext: str) -> Path:
    h = hashlib.sha1(key.encode(), usedforsecurity=False).hexdigest()[:16]
    d = CACHE_DIR / namespace
    d.mkdir(parents=True, exist_ok=True)
    return d / f"{h}.{ext}"


def cached(namespace: str, key: str, ttl_seconds: int, fn: Callable[[], T]) -> T:
    """Return a cached value if fresh; otherwise call fn. On failure, fall back to stale cache
    or the committed snapshot."""
    p = _path(namespace, key, "pkl")
    if p.exists() and time.time() - p.stat().st_mtime < ttl_seconds:
        return pickle.loads(p.read_bytes())  # noqa: S301 - only our own cache/snapshot files, never user input
    try:
        value = fn()
        p.write_bytes(pickle.dumps(value))
        return value
    except Exception:
        # any failure of the producer: serve the stale copy or snapshot, else re-raise
        if p.exists():
            return pickle.loads(p.read_bytes())  # noqa: S301 - only our own cache/snapshot files, never user input
        snap = SNAPSHOT_DIR / namespace / p.name
        if snap.exists():
            return pickle.loads(snap.read_bytes())  # noqa: S301 - only our own cache/snapshot files, never user input
        raise


def write_json(path: Path, obj: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, default=str), encoding="utf-8")
