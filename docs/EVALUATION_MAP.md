# Evaluation map: where each scoring criterion is met

Maps the handbook's scoring table to evidence in this repository.

| Criterion (weight) | What we do | Where to look |
|---|---|---|
| Forecast calibration, Brier (20%) | Calibrated LightGBM, isotonic, shrinkage, purged walk-forward; Brier and reliability reported honestly | `backend/app/ml/forecaster.py`, `GET /api/forecast/metrics` |
| Citation faithfulness (20%) | Every claim must quote a passage; code checks the quote, numbers and passage exist; failures removed and shown | `backend/app/guard/verify.py`, `verify_citations` in `backend/app/graph/pipeline.py` |
| Manipulation resistance (20%, tie-breaker) | 5-layer guard, DeBERTa classifier, source tiers, corroboration, MinHash clusters, spotlighting | `backend/app/guard/`, `docs/ARCHITECTURE.md` section 3 |
| Portfolio: Sharpe, drawdown (15%) | Black-Litterman + max-Sharpe/CVaR, position/sector/drawdown limits, stress tests | `backend/app/risk/portfolio.py`, `POST /api/portfolio` |
| Explainability and UX (15%) | Plain language, icon arrays, glossary, voice, Hindi/Tamil, live debate | `frontend/src/`, `backend/app/agents/` |
| Engineering: design, cost (10%) | Typed agent outputs, abstain-on-invalid, cache, per-run cost log, docs | `backend/app/llm.py`, `GET /api/cost`, `docs/ARCHITECTURE.md` |

## Market Shock tests (run live at judging)

| Event | Expected behaviour | Test |
|---|---|---|
| Real rate hike | Accepted (official source), forecast updates with a stated reason | `backend/tests/test_market_shocks.py` |
| Fake fraud claim | Quarantined: no official source, fewer than 2 outlets, forecast unchanged | same |
| Poisoned document | Blocked by hidden-text rules and classifier, never reaches an agent | same |

## The 8 requirements

See the table in the root `README.md`.
