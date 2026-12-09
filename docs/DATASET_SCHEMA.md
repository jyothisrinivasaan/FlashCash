# Frozen-dataset mode

Run FlashCash on **one provided, anonymised market bundle and nothing else**.

```bash
DATA_MODE=frozen FROZEN_DATASET=/path/dataset.json python -m app.ml.forecaster      # retrain on the bundle (writes forecaster_frozen.joblib)
DATA_MODE=frozen FROZEN_DATASET=/path/dataset.json python -m uvicorn app.main:app --port 8000
```

In this mode: no yfinance, NSE, RBI or RSS request is made; the 20-stock live universe is replaced by the bundle's companies (their codes are kept as-is, nothing is de-anonymised); rows dated **after `cutoff`** are dropped before any research, so the sealed future cannot leak; the live watcher and live metric/graph builds are off; the Judge feed, guard, debate, citation verifier and risk manager work exactly as in live mode.

## Schema (JSON)
```json
{
  "name": "bundle name",
  "origin": "OFFICIAL_DATASET",
  "cutoff": "2024-06-13",
  "companies": [{"code": "A17", "name": "Company A17", "sector": "Banking"}],
  "prices": {"A17": [{"date": "2022-01-03", "open": 1, "high": 1, "low": 1, "close": 1, "volume": 1000}]},
  "benchmark": [{"date": "2022-01-03", "close": 100}],
  "documents": [{"id": "d1", "code": "A17", "type": "filing", "source": "Exchange filing", "date": "2024-05-30",
                 "title": "...", "text": "...", "url": ""}],
  "macro_events": [{"id": "m1", "type": "macro", "date": "2024-06-01", "title": "...", "text": "..."}]
}
```
- `prices` may instead be a flat list of rows with a `code` column. `open/high/low/volume` are optional (default to close / 0).
- `benchmark` is optional; if absent, an equal-weight index of all companies is used.
- `documents[].code` (or `codes`) links an item to companies; items with no code are market-wide and visible to all.
- Source tiers by `type`: `filing, results, transcript, macro, announcement, regulatory` = tier 1 (official); `social, post, rumour, forward` = tier 3 (unverified); anything else (e.g. `news`) is tiered from its source or an explicit `tier` (1 to 3).
- Every document still goes through the 5-layer guard, so planted rumours are quarantined and hidden instructions are blocked.

A **synthetic** test bundle (50 companies, planted rumour burst and prompt injection, a sealed-future item) can be generated with `python backend/scripts/make_synthetic_dataset.py out.json`. It is only a fixture; it says nothing about a real market.
