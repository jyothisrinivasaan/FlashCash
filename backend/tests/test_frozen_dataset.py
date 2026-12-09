"""Offline tests for the frozen-dataset mode (no network, no LLM). Run: python -m pytest backend/tests/test_frozen_dataset.py -q"""

import importlib
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _load(tmp_path):
    ds = tmp_path / "ds.json"
    subprocess.run([sys.executable, str(ROOT / "backend/scripts/make_synthetic_dataset.py"), str(ds), "6", "400"], check=True)
    os.environ.update(DATA_MODE="frozen", FROZEN_DATASET=str(ds))
    sys.path.insert(0, str(ROOT / "backend"))
    for m in [m for m in sys.modules if m == "app" or m.startswith("app.")]:
        del sys.modules[m]
    return importlib.import_module("app.data.frozen")


def test_cutoff_blocks_the_sealed_future_and_codes_are_normalised(tmp_path) -> None:
    fz = _load(tmp_path)
    ds = fz.load()
    assert ds["origin"] == "SYNTHETIC_TEST_FIXTURE"
    assert all(d.title != "SEALED FUTURE" for d in ds["documents"])
    assert max(df.index.max() for df in ds["prices"].values()) <= __import__("pandas").Timestamp(ds["cutoff"])
    assert "COMPANYA01" in ds["companies"]


def test_universe_is_replaced_and_prices_come_only_from_the_bundle(tmp_path) -> None:
    fz = _load(tmp_path)
    fz.activate()
    from app.data import prices, universe

    assert [s.symbol for s in universe.UNIVERSE][:1] == ["COMPANYA01"]
    assert len(prices.stock_history("COMPANYA01")) > 100
    assert len(prices.benchmark_history()) > 100


def test_documents_tiers_and_market_wide_visibility(tmp_path) -> None:
    fz = _load(tmp_path)
    docs = {d.doc_id: d for d in fz.documents("COMPANYA01")}
    assert docs["fil-A01"].tier == 1  # filings are official
    assert docs["rum-1"].tier == 3  # social is unverified
    assert all(i != "fil-A02" for i in docs)  # other companies' filings are not mixed in
