"""Disk cache: fresh values are reused, stale values are refreshed, and a failing source falls
back to the last good copy or the committed snapshot instead of breaking the demo."""

from __future__ import annotations

import json
import os
import time
from pathlib import Path

import pytest

from app.data import cache


@pytest.fixture(autouse=True)
def isolated_dirs(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    monkeypatch.setattr(cache, "CACHE_DIR", tmp_path / "cache")
    monkeypatch.setattr(cache, "SNAPSHOT_DIR", tmp_path / "snapshot")
    return tmp_path


class Counter:
    def __init__(self, value: object = "fresh") -> None:
        self.calls = 0
        self.value = value

    def __call__(self) -> object:
        self.calls += 1
        return self.value


def _boom() -> object:
    raise ConnectionError("source is down")


def test_fresh_value_is_served_from_cache() -> None:
    fn = Counter({"price": 101.5})
    assert cache.cached("ns", "k", 60, fn) == {"price": 101.5}
    assert cache.cached("ns", "k", 60, fn) == {"price": 101.5}
    assert fn.calls == 1


def test_expired_value_is_recomputed() -> None:
    fn = Counter()
    cache.cached("ns", "k", 60, fn)
    p = cache._path("ns", "k", "pkl")
    old = time.time() - 120
    os.utime(p, (old, old))
    cache.cached("ns", "k", 60, fn)
    assert fn.calls == 2


def test_keys_and_namespaces_are_isolated() -> None:
    cache.cached("prices", "TCS", 60, Counter("tcs"))
    cache.cached("prices", "INFY", 60, Counter("infy"))
    cache.cached("news", "TCS", 60, Counter("news"))
    assert cache.cached("prices", "TCS", 60, _boom) == "tcs"
    assert cache.cached("news", "TCS", 60, _boom) == "news"


def test_outage_falls_back_to_stale_copy() -> None:
    cache.cached("ns", "k", 60, Counter("last good"))
    assert cache.cached("ns", "k", 0, _boom) == "last good"


def test_outage_falls_back_to_committed_snapshot(isolated_dirs: Path) -> None:
    import pickle

    name = cache._path("ns", "k", "pkl").name
    snap = isolated_dirs / "snapshot" / "ns" / name
    snap.parent.mkdir(parents=True)
    snap.write_bytes(pickle.dumps("snapshot value"))
    assert cache.cached("ns", "k", 60, _boom) == "snapshot value"


def test_outage_with_no_fallback_raises() -> None:
    with pytest.raises(ConnectionError):
        cache.cached("ns", "missing", 60, _boom)


def test_write_json_creates_parents(isolated_dirs: Path) -> None:
    target = isolated_dirs / "out" / "deep" / "x.json"
    cache.write_json(target, {"a": 1, "when": time})
    assert json.loads(target.read_text(encoding="utf-8"))["a"] == 1
