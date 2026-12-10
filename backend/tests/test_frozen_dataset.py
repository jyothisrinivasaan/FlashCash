"""Offline tests for the frozen-dataset mode (no network, no LLM). Run: python -m pytest backend/tests/test_frozen_dataset.py -q"""

import importlib
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path
from types import ModuleType

import pytest

ROOT = Path(__file__).resolve().parents[2]


def _app_modules() -> list[str]:
    return [m for m in sys.modules if m == "app" or m.startswith("app.")]


@pytest.fixture
def frozen(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[ModuleType]:
    """Re-import the app in frozen mode for one test, then restore the live-mode modules and environment,
    so no later test runs against frozen-mode code."""
    ds = tmp_path / "ds.json"
    subprocess.run([sys.executable, str(ROOT / "backend/scripts/make_synthetic_dataset.py"), str(ds), "6", "400"], check=True)
    monkeypatch.setenv("DATA_MODE", "frozen")
    monkeypatch.setenv("FROZEN_DATASET", str(ds))
    monkeypatch.syspath_prepend(str(ROOT / "backend"))
    live = {m: sys.modules.pop(m) for m in _app_modules()}
    try:
        yield importlib.import_module("app.data.frozen")
    finally:
        for m in _app_modules():
            del sys.modules[m]
        sys.modules.update(live)


def test_cutoff_blocks_the_sealed_future_and_codes_are_normalised(frozen: ModuleType) -> None:
    fz = frozen
    ds = fz.load()
    assert ds["origin"] == "SYNTHETIC_TEST_FIXTURE"
    assert all(d.title != "SEALED FUTURE" for d in ds["documents"])
    assert max(df.index.max() for df in ds["prices"].values()) <= __import__("pandas").Timestamp(ds["cutoff"])
    assert "COMPANYA01" in ds["companies"]


def test_universe_is_replaced_and_prices_come_only_from_the_bundle(frozen: ModuleType) -> None:
    fz = frozen
    fz.activate()
    from app.data import prices, universe

    assert [s.symbol for s in universe.UNIVERSE][:1] == ["COMPANYA01"]
    assert len(prices.stock_history("COMPANYA01")) > 100
    assert len(prices.benchmark_history()) > 100


def test_documents_tiers_and_market_wide_visibility(frozen: ModuleType) -> None:
    fz = frozen
    docs = {d.doc_id: d for d in fz.documents("COMPANYA01")}
    assert docs["fil-A01"].tier == 1  # filings are official
    assert docs["rum-1"].tier == 3  # social is unverified
    assert all(i != "fil-A02" for i in docs)  # other companies' filings are not mixed in
