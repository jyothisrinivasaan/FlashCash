# Evaluation map: where each scoring criterion is met

FlashCash is scored twice: by the Hack2Skill AI evaluator in Round 1, and by the technical jury against the handbook's criteria in Round 2. This page maps both to evidence in the repository.

## Round 1: engineering criteria

| Criterion | Evidence | Where to look |
|---|---|---|
| Code quality | Layered packages; one API router per area (`app/api/`); one metric module per pillar (`app/metrics/pillars/`); named exception groups (`app/errors.py`); typed agent contracts and typed API responses (`frontend/src/types.ts`, 0 `any`); central config; ruff with 15 rule sets incl. type annotations and McCabe complexity ≤ 10, 0 issues; ruff format; strict TypeScript + oxlint + Prettier | `backend/pyproject.toml`, `backend/app/`, `frontend/src/types.ts`, `frontend/tsconfig.app.json` |
| Security | Threat model mapping each threat to mitigation, code and test; input limits, headers, CORS, strict JSON, secrets via env, non-root container | [SECURITY.md](../SECURITY.md) |
| Efficiency | Rules-first routing, parallel analysts and debaters, TTL disk caches, LLM response cache, code-split frontend, SSE streaming, measured timings | README "How the evaluation criteria are addressed" |
| Testing | 211 offline tests (170 backend, 41 frontend); CI on Python 3.11–3.13 with coverage | `backend/tests/`, `frontend/src/*.test.ts`, `.github/workflows/ci.yml` |
| Accessibility | Three languages, read-aloud, skip link, landmarks, labels, live regions, focus ring, AA contrast, chart text alternatives, reduced motion | [ACCESSIBILITY.md](../ACCESSIBILITY.md) |
| Problem statement alignment | All 8 requirements and 3 Market Shocks mapped to code and tests; every rule of the brief | [PROBLEM_STATEMENT.md](PROBLEM_STATEMENT.md), README |

## Round 2: handbook criteria

| Criterion (weight) | What we do | Where to look |
|---|---|---|
| Forecast calibration, Brier (20%) | Calibrated LightGBM (peer-rank calibration, ranking skill reported), shrinkage, purged walk-forward; Brier and reliability reported honestly | `backend/app/ml/forecaster.py`, `GET /api/forecast/metrics` |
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

See the table in the root [README](../README.md#the-eight-requirements-and-where-each-one-lives).
