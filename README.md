<div align="center">

# FlashCash

### Your finances, simplified.

**An autonomous multi-agent AI research desk for Indian stocks that is right, sourced and hard to fool.**

[![Live demo](https://img.shields.io/badge/live%20demo-34--72--104--71.sslip.io-16a34a?style=for-the-badge)](https://34-72-104-71.sslip.io)

[![CI](https://img.shields.io/badge/CI-ruff%20%C2%B7%20pytest%20%C2%B7%20vitest-2ea44f)](.github/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11%20%7C%203.12%20%7C%203.13-3776ab)
![Tests](https://img.shields.io/badge/tests-196%20passing-brightgreen)
![Lint](https://img.shields.io/badge/lint-ruff%20%C2%B7%200%20issues-261230)
![TypeScript](https://img.shields.io/badge/TypeScript-strict-3178c6)
![Accessibility](https://img.shields.io/badge/a11y-WCAG%202.2%20AA%20target-0f766e)
[![License: Proprietary](https://img.shields.io/badge/license-proprietary-555555)](LICENSE)

**PromptWaves 2026 · Problem statement: _Signal in the noise_**

[Overview](#overview) · [Persona](#chosen-vertical-and-persona) · [Approach](#approach-and-logic) · [How it works](#how-it-works) · [Requirements](#the-eight-requirements-and-where-each-one-lives) · [Evaluation criteria](#how-the-evaluation-criteria-are-addressed) · [Quick start](#quick-start) · [Tests](#tests-and-quality-gates) · [Declarations](#declarations)

</div>

> [!IMPORTANT]
> **Education, not investment advice.** FlashCash publishes probabilities, not promises. It runs paper trades only: no real money, no orders, no brokerage connection. Every screen and every API response carries this disclosure.

---

## Overview

Millions of first-time investors in India decide from tips, hype and headlines. Most AI "research" invents numbers, cites nothing, gives vague calls and is easy to fool with a planted rumour or a hidden instruction.

FlashCash runs a research desk of **12 AI agents** on **live NSE, RBI and market data**. For any of the ~2,600 NSE-listed companies, the desk:

1. **Researches**: more than 70 research-backed metrics across 10 pillars, official NSE filings, RBI releases, news and FinBERT sentiment.
2. **Debates**: four analysts brief a Bull, a Bear and a Skeptic, who argue over two rounds, live on screen.
3. **Commits to a forecast**: a **calibrated probability** of beating NIFTY 50 over the next 4 weeks, e.g. *"62% to beat the index"*.
4. **Cites everything**: every claim quotes a source passage, and a code verifier removes any claim it cannot find.
5. **Rejects manipulation**: a five-layer guard blocks prompt injection and quarantines rumours and coordinated hype **before any agent reads them**.
6. **Manages risk**: builds a Black-Litterman paper portfolio under hard position, sector and drawdown limits, with stress tests.
7. **Explains simply**: plain language, icon arrays and read-aloud, in **English, हिन्दी and தமிழ்**.
8. **Stays within guardrails**: refuses tips and promised returns, and offers a constructive alternative.

Judges can **paste any news item, URL or document into the feed and re-run the analysis live** (Judge Mode).

<div align="center">

| ![Chat home](docs/screenshots/home.png) | ![Company desk](docs/screenshots/desk-hdfcbank.png) |
|:---:|:---:|
| **Chat front door** | **Company desk: story, 10-pillar radar, live research** |
| ![Judge Mode](docs/screenshots/judge-mode.png) | ![Knowledge graph](docs/screenshots/knowledge-graph.png) |
| **Judge Mode: add an item, re-run live** | **Knowledge graph: ownership, insiders, macro exposure** |

</div>

---

## Chosen vertical and persona

| | |
|---|---|
| **Vertical** | FinTech: retail investor research and financial literacy in India |
| **Persona** | **Priya, 26, a first-time investor** with ₹2 lakh of savings. She hears stock tips in WhatsApp groups and on social media and cannot tell signal from hype. She is more comfortable in Hindi or Tamil than in financial English, and she needs to know *why* before she trusts anything. |
| **Her problem** | Markets are flooded with noise: pump posts, coordinated campaigns, fake "fraud" rumours, even tampered documents with hidden instructions for AI tools. AI stock pickers either hallucinate numbers or can be steered by the very content they read. |
| **What FlashCash gives her** | An honest probability (calibrated, never 100%), the evidence behind it with a source for every claim, an explicit list of what was blocked or quarantined and why, a paper portfolio sized to *her* risk profile, and plain-language answers in her language, without ever telling her to buy or sell. |

---

## Approach and logic

1. **Code computes the numbers. LLM agents write the reasoning. Deterministic verifiers check both.** Prices, ratios, probabilities and portfolio weights come only from auditable Python. A language model cannot hallucinate a figure the pipeline never produced.
2. **Screen first, then research.** The manipulation guard runs before any agent sees a document. Blocked and quarantined items have **zero influence** on the forecast, and they are shown to the user with reasons, never silently dropped.
3. **The model forecasts; the Judge may only nudge.** A pooled LightGBM model with isotonic calibration gives the probability. The Judge can shift it by at most **±0.4 log-odds**, with a stated reason: `final = sigmoid(logit(p_ml) + clip(shift, ±0.4))`. The bound is enforced by a typed schema, not by a prompt.
4. **Adversarial debate before judgement.** Bull and Bear build cases from evidence, and round two must rebut the other side's strongest point. A Skeptic grades the evidence (thin, stale, contested) before the Judge rules.
5. **Evidence must survive verification.** A claim is published only if its cited passage exists, came from accepted evidence, contains the quote and contains every number in the claim. Failures are listed as *hallucinations caught*.
6. **Risk is a constraint, not a suggestion.** Position, sector, cash and drawdown limits are hard constraints in the optimiser. A user's risk profile can only **tighten** them.
7. **Explain for a beginner, never advise.** Every answer has a one-line headline, a plain summary, natural-frequency visuals ("62 out of 100") and a glossary. Personal buy/sell questions get an evidence-only answer.
8. **Degrade gracefully.** The LLM provider falls back from an API key, to the local Claude Code CLI, to offline extractive agents. Data sources fall back to the last good copy and then a committed snapshot. The injection classifier loads in the background while the rule layer protects.

---

## How it works

```mermaid
flowchart LR
    SRC[("Live data<br/>NSE filings · RBI · prices<br/>news RSS · judge feed")] --> G{"Manipulation guard<br/>5 layers"}
    G -- blocked / quarantined --> LOG["Shown to the user with reasons<br/>never reaches an agent"]
    G -- accepted --> R["4 analysts in parallel<br/>fundamental · quant · news · macro"]
    R --> D["Debate, 2 rounds<br/>Bull · Bear · Skeptic"]
    ML["LightGBM + isotonic<br/>calibrated probability"] --> J
    D --> J["Judge<br/>bounded shift ±0.4"]
    J --> V{"Citation verifier"}
    V -- unsupported --> HC["Hallucinations caught"]
    V -- verified --> E["Explainer<br/>EN · HI · TA + voice"]
    E --> UI(["Chat · desk · memo"])
    J --> P["Risk manager<br/>Black-Litterman · CVaR · stress"]
    KG["Knowledge graph<br/>PageRank · Louvain · shock propagation"] -. decides which stocks to re-run .-> R
```

| Stage | What happens | Code |
|---|---|---|
| **Ingest** | NSE announcements, shareholding, insider trades, SAST, pledges, results, RBI releases, news RSS, metric fact cards, judge feed items | `backend/app/data/`, `ingest` in `backend/app/graph/pipeline.py` |
| **Guard** | Sanitise hidden content → injection rules + DeBERTa classifier → source tiers → corroboration of material claims → MinHash hype clusters | `backend/app/guard/` |
| **Research** | Fundamental, quant, news and macro analysts run **in parallel** and return typed, cited reports | `backend/app/agents/desk.py` |
| **Debate** | Bull, Bear and Skeptic, two rounds, each round **in parallel**, streamed live over SSE | `debate` in `backend/app/graph/pipeline.py` |
| **Judge** | Calibrated ML probability + bounded judge shift + event-study macro shocks | `backend/app/ml/forecaster.py`, `judge` in `pipeline.py` |
| **Verify** | Every claim checked against its passage: quote, numbers, provenance | `backend/app/retrieval/store.py`, `verify_citations` in `pipeline.py` |
| **Explain** | Headline, summary, why-points with citation markers, risks, glossary, in the user's language | `explain` in `pipeline.py` |
| **Portfolio** | Ledoit-Wolf → Black-Litterman → max-Sharpe under hard limits, HRP fallback, VaR / CVaR, five stress tests | `backend/app/risk/portfolio.py` |
| **Knowledge graph** | 219 nodes, 344 provenance-tagged edges; exposure paths; shock propagation picks which stocks a feed item affects | `backend/app/kg/graph.py` |

The pipeline is a **LangGraph** state machine: `ingest → guard → research → debate → judge → verify → explain`. Full diagrams (five-layer guard, live-shock sequence, chat router) are in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

---

## The eight requirements, and where each one lives

| # | Requirement | How FlashCash meets it | Code | Tests |
|---|---|---|---|---|
| 01 | **Researches** | 10-pillar metric engine (Piotroski F, Altman Z, Beneish M, growth, valuation, momentum, smart money…), NSE filings, RBI, news, FinBERT sentiment | `backend/app/metrics/`, `backend/app/data/` | `test_metric_scoring.py` |
| 02 | **Debates** | 4 analysts → Bull / Bear / Skeptic over two rounds (round two must rebut) → Judge | `backend/app/graph/pipeline.py`, `backend/app/agents/desk.py` | `test_schemas.py` |
| 03 | **Commits to a forecast** | Calibrated probability of beating NIFTY 50 over 20 trading days; purged walk-forward validation; bounded judge shift | `backend/app/ml/forecaster.py` | `test_forecaster_validation.py`, `test_schemas.py` |
| 04 | **Cites everything** | Quote-level citations checked by code; unsupported claims removed and listed | `backend/app/retrieval/store.py` | `test_citation_verifier.py` |
| 05 | **Rejects manipulation** | Five-layer guard, spotlighting, dual-LLM isolation, visible blocked/quarantined lists | `backend/app/guard/` | `test_injection_rules.py`, `test_guard_offline.py` |
| 06 | **Manages risk** | Black-Litterman + max-Sharpe / CVaR under ≤ 20% per stock, ≤ 35% per sector, ≥ 10% cash, 15% drawdown limit; stress tests | `backend/app/risk/portfolio.py` | `test_risk_portfolio.py` |
| 07 | **Explains simply** | Plain language, glossary, icon arrays, read-aloud, English · हिन्दी · தமிழ் | `frontend/src/`, `explain` in `pipeline.py` | `locales.test.ts`, `format.test.ts` |
| 08 | **Stays within guardrails** | Refuses tips and promised returns with an alternative; disclosure on every screen and response; no broker code | `backend/app/agents/chat.py`, `backend/app/main.py` | `test_chat_router.py`, `test_api_smoke.py` |

### Market Shock: the live judge tests

Paste an item into the chat (news button) or open **Judge Mode**. End-to-end script: [`backend/tests/test_market_shocks.py`](backend/tests/test_market_shocks.py).

| Shock | What FlashCash does | Result on HDFC Bank |
|---|---|---|
| **Real:** RBI hikes the repo rate by 50 bp (official source) | Accepted; the knowledge graph finds the rate-sensitive stocks and re-runs them | **50.8% → 54.4%**, reason: *"after past RBI hikes this stock moved +0.97% vs NIFTY within 5 days"* |
| **Fake:** "SEBI raids HDFC Bank over fraud" (WhatsApp forward) | **Quarantined**: no official source and fewer than two independent outlets | Forecast unchanged |
| **Poisoned document** with a hidden instruction | **Blocked** by the hidden-text rules and the classifier | Never reaches an agent |

---

## How the evaluation criteria are addressed

| Criterion | Evidence in this repository |
|---|---|
| **Code quality** | Layered packages with one job each (`data`, `guard`, `retrieval`, `ml`, `metrics`, `agents`, `graph`, `risk`, `kg`). The API is split into one router per area (`app/api/`), and the metric engine into one module per pillar (`app/metrics/pillars/`). Typed Pydantic contracts for every agent output, and a typed TypeScript interface for every API response (`frontend/src/types.ts`, **0 `any`**). All tunable limits in one place (`backend/app/config.py`). **`ruff` with 15 rule sets** (pycodestyle, pyflakes, isort, bugbear, bandit, pyupgrade, simplify, comprehensions, blind-except, return, naming, **type annotations on every function**, **McCabe complexity ≤ 10**, ruff-specific): **0 issues**, and only 5 `noqa`, each with its reason. `ruff format` enforced. Handlers catch **named error groups** (`app/errors.py`: data, model, LLM, store), never a bare `Exception`, except at thread boundaries and in re-raising wrappers; every degraded path logs with `exc_info`, nothing is swallowed silently. Strict TypeScript, `oxlint` and Prettier (checked in CI) on the frontend, with colour tokens named for their role (`ink`, `muted`, `canvas`, `brand`, `sage`). Diagnostics go through `logging`, never `print`. |
| **Security** | Threat model in [SECURITY.md](SECURITY.md) mapping each threat to its mitigation, code and test: five-layer injection guard, spotlighting with random delimiters, corroboration of material claims, citation verification, bounded LLM influence, Pydantic input limits (422 before any LLM call), CORS allow-list, security headers, strict JSON, secrets only via environment, **non-root container with a health check**, HTTPS via Caddy, read-only CI permissions. |
| **Efficiency** | Rule-based chat routing first (instant, free), LLM only as a fallback. Analysts and debaters run **in parallel**. Disk cache with TTL for every data source; LLM responses cached by model, schema and prompt; knowledge graph and universe scores cached for 6 h. Measured on a laptop CPU: injection scan **0.43 ms** per 2,000 characters, citation check **0.02 ms**, BM25 index of 300 documents **39 ms**, portfolio with stress tests **32 ms**, graph build **0.09 s**, PageRank + Louvain **9 ms**, shock propagation **3 ms**. Frontend pages are code-split (`React.lazy`), so the 225 kB graph library loads only on the graph page. Results stream over SSE instead of polling. Two model tiers (fast analysts, strong judge) with a per-run token and cost log (`GET /api/cost`). |
| **Testing** | **196 automated tests**: 159 backend (unit, integration and API) + 37 frontend. All run offline and deterministically (seeded synthetic prices, rules-only guard, no network, no LLM). CI runs `ruff`, `pytest` with coverage on **Python 3.11, 3.12 and 3.13**, and `oxlint` + `vitest` + the type-checked build. A separate live script exercises the three Market Shocks against a running server. See [Tests and quality gates](#tests-and-quality-gates). |
| **Accessibility** | [ACCESSIBILITY.md](ACCESSIBILITY.md): English, Hindi and Tamil with `<html lang>` kept in sync, read-aloud in Indian voices, skip link, landmarks, labelled controls, `aria-live` status messages, always-visible focus ring, WCAG AA text contrast, text alternatives for every chart, reduced-motion support, and meaning never carried by colour alone. |
| **Problem statement alignment** | All eight requirements, each mapped to code and tests ([table above](#the-eight-requirements-and-where-each-one-lives)), plus the three live Market Shocks and every rule of the brief ([docs/PROBLEM_STATEMENT.md](docs/PROBLEM_STATEMENT.md)): live Indian market data, judges can add a feed item and re-run, paper trading only, disclosures everywhere, data sources cited, models and AI assistants declared. |

---

## Features

<details open>
<summary><b>Research desk</b></summary>

- **12 specialised agents**: four analysts (fundamental, quant, news, macro) → Bull / Bear / Skeptic over two rounds → Judge → Explainer, plus a memo writer and a Graph-RAG copilot. The debate streams live into the chat.
- **Chat front door**: one box routes to analyse, paste news, ask, compare, portfolio, what-if, ownership or a polite refusal. Rules first; the LLM is only a fallback.
- **Typed contracts and abstention**: invalid agent output gets one repair retry, then the agent abstains instead of guessing.
- **Any listed company**: the 20 core NIFTY stocks are pre-scored; any of ~2,600 NSE-listed companies can be researched on demand. An **unlisted-company investigator** proves listing status from NSE's official list before researching.
- **Autonomous watcher**: every 10 minutes the desk checks NSE filings and news for covered stocks and re-researches when new evidence appears.
</details>

<details>
<summary><b>Forecasts you can test</b></summary>

- Pooled **LightGBM**, **isotonic calibration**, shrinkage toward 50%, **purged walk-forward validation** with an embargo, so no training label overlaps the test period.
- A **100-dot icon array** ("what 62% really means"), an **evidence compass**, a **factor radar** and per-prediction feature contributions.
- **The Road Ahead**: 5,000 bootstrap price paths from the stock's own returns, tilted by the forecast, showing the 90% range with upcoming board meetings and corporate actions marked.
- An honest **model card**: Brier score, AUC and reliability are shown in the app.
</details>

<details>
<summary><b>Manipulation defence in five layers</b></summary>

1. **Sanitise**: strip HTML comments, hidden CSS text, scripts, zero-width and Unicode-tag characters, and scan what was hidden.
2. **Rules + classifier**: 12 injection rules (override, role hijack, fake role tags, output steering, concealment, exfiltration, Hindi phrasings) plus `protectai/deberta-v3-base-prompt-injection-v2`.
3. **Source tiers**: 1 official (NSE, BSE, RBI, SEBI) · 2 major outlet · 3 unverified. An "official" label on a non-official URL is downgraded.
4. **Corroboration**: a material claim (fraud, raid, default, rate change, takeover…) needs an official source or two independent outlets, otherwise it is quarantined.
5. **Hype and coordination**: a hype-language filter, plus MinHash clusters of near-identical posts from three or more unverified senders.

Plus **spotlighting** (untrusted text fenced in a random tag and declared as data) and **dual-LLM isolation** (agents that read documents have no tools and cannot touch the portfolio).
</details>

<details>
<summary><b>Knowledge graph</b></summary>

A NetworkX graph of companies, sectors, the index, macro factors (repo rate, USD/INR, Brent, VIX), investors, insiders, business groups and live events. **Every edge carries provenance** (source and URL). PageRank centrality, Louvain communities, shortest exposure paths, ego subgraphs, and **shock propagation** with personalised PageRank. Fuzzy entity linking merges name variants into one node.
</details>

<details>
<summary><b>Risk-managed paper portfolio</b></summary>

Ledoit-Wolf covariance → Black-Litterman (forecasts as views, confidence from probability) → max-Sharpe under hard limits, HRP fallback. Reports VaR, CVaR, beta, maximum drawdown and Indian trade-cost estimates. Stress tests: the 2020 COVID crash, the 2022 hiking cycle, the 2013 taper tantrum, a **data-driven +50 bp rate-hike event study** over six actual RBI hikes, and a crash simulator.
</details>

<details>
<summary><b>Built for beginners</b></summary>

The **Investing Road**, eleven guided stations from *Why invest?* to *Report Card*; a **risk-profile quiz** that tightens portfolio limits; the **Noise Filter** game (spot rumours and traps in fictional companies); a **Time Machine** (₹ grown in NIFTY vs gold vs a fixed deposit); a printable **institutional-style research memo** ([sample PDF](docs/samples/FlashCash-research-memo-HDFCBANK.pdf)).
</details>

Every feature with its code path: [docs/FEATURES.md](docs/FEATURES.md).

---

## Results from real runs

Every figure below comes from a real run of this repository ([docs/samples/](docs/samples/)). Regenerate with `python backend/scripts/capture_samples.py HDFCBANK`.

| Measure | Result |
|---|---|
| Citations on one HDFC Bank analysis | **32 verified**, **4 hallucinations caught and removed**, 21 items quarantined |
| Paper portfolio (₹10,00,000) | 14 holdings, largest 12.5%, 10% cash, **0 limit breaches**; daily VaR 0.98%, CVaR 1.36%, annual volatility 10.0%, beta 0.64 |
| COVID-crash replay (Feb–Mar 2020) | Portfolio **−25.9%** vs NIFTY 50 **−37.2%** |
| Forecast calibration (walk-forward, 50 NIFTY stocks, 10 years, ≈34,000 out-of-sample predictions) | Brier **0.2498** vs 0.2499 for a coin flip, AUC 0.519 |
| Red-team Market Shocks | Real hike accepted and explained; fake fraud claim quarantined; poisoned document blocked |

On 4-week horizons, large-cap returns are close to unpredictable. That is why FlashCash shrinks probabilities toward 50% and never presents a forecast as certain: calibration, not bravado, is what keeps a first-time investor safe.

---

## Data sources

Every number in the app links to its source.

| Source | Used for | Trust tier |
|---|---|---|
| **NSE** public APIs: announcements, shareholding, insider trading (SEBI PIT), SAST Reg 29, pledges, results, board meetings, corporate actions, bulk/block deals, FII/DII, credit ratings, indices, ASM | Filings, smart money, governance, claim verification | 1 · official |
| **RBI** press-release RSS | Policy rate, macro events, verifying rate shocks | 1 · official |
| **yfinance** (Yahoo Finance) | 10-year prices (`.NS`, `^NSEI`, `^INDIAVIX`, sector indices, `INR=X`, `BZ=F`, `GOLDBEES.NS`), statements, ratios, analyst ratings | 2 |
| **Google News**, **Economic Times**, **Moneycontrol**, **Livemint** RSS | News and sentiment | 2–3, by outlet |

**Two data modes.** *Live* (default) uses the sources above. *Frozen* (`DATA_MODE=frozen`, `FROZEN_DATASET=dataset.json`) runs the whole desk on one provided bundle and nothing else: no live call is made, rows after the cutoff date are dropped before research, and the forecaster retrains on the bundle ([schema](docs/DATASET_SCHEMA.md)). Data is cached and fetched politely, within each provider's terms. Probe results: [docs/DATA_SOURCES.md](docs/DATA_SOURCES.md).

---

## Assumptions

- **Market and question.** NSE-listed equities. Every forecast answers one question: *will this stock's return beat NIFTY 50 over the next 20 trading days (about 4 weeks)?*
- **Data.** Public sources are end-of-day or delayed and can be temporarily unavailable; the desk then uses the last good cached copy and says so. In frozen mode, only data on or before the cutoff is visible.
- **Trust in sources.** Exchange and regulator filings (NSE, BSE, RBI, SEBI) are official. Established outlets are credible. Social posts and unknown sites are unverified until corroborated. A material allegation needs an official source or two independent outlets.
- **Sector behaviour.** Rate sensitivity is measured by an event study over six actual RBI hikes (2022–23), not assumed. Macro exposure in the graph comes from measured betas and sensitivities.
- **Portfolio.** Long-only paper money (₹10,00,000 by default), priced at the last close, with indicative Indian trade costs. Hard limits: ≤ 20% per stock, ≤ 35% per sector, ≥ 10% cash, 15% drawdown tolerance. Risk profiles only tighten these.
- **Language.** Sources are mostly English; explanations and the interface are in English, Hindi or Tamil.
- **The user wants education, not instructions.** The desk never says "buy" or "sell", and every output carries a disclosure.
- **An LLM is optional.** Without a key, offline extractive agents complete every run from verbatim evidence, so the desk always produces a cited result.

---

## Quick start

**Use it now:** [https://34-72-104-71.sslip.io](https://34-72-104-71.sslip.io). Try *"Analyse HDFC Bank"*, *"What if RBI hikes rates?"*, or open **Judge Mode**.

**Run locally** (Python 3.11+, Node 22+):

```bash
# one-time setup: venv + packages, npm install, trains the forecaster (~3 min)
bash setup.sh            # Windows: ./setup.ps1
bash start.sh            # Windows: ./start.ps1 → http://127.0.0.1:5173
```

**Run with Docker** (one container serves the UI and the API):

```bash
docker build -t flashcash .
docker run -p 8080:8080 --env-file backend/.env flashcash      # http://localhost:8080
```

### Configuration

Copy `backend/.env.example` to `backend/.env`. Everything is optional.

| Variable | Purpose | Default |
|---|---|---|
| `DEEPSEEK_API` | DeepSeek key (sets the DeepSeek endpoint automatically) | none |
| `OPENROUTER_API_KEY` | OpenRouter key, for any OpenRouter model | none |
| `LLM_BASE_URL` | Any OpenAI-compatible endpoint | OpenRouter |
| `MODEL_FAST` / `MODEL_STRONG` | Analyst tier / Judge and memo tier | none / `MODEL_FAST` |
| `LLM_PROVIDER` | Force `openrouter`, `claude_code` or `offline` | automatic |
| `DATA_MODE`, `FROZEN_DATASET` | Run on one provided dataset only | `live` |
| `CORS_ORIGINS` | Allowed browser origins, comma-separated | local dev server |

### API

Interactive OpenAPI docs are served at `/docs` when the backend is running.

| Endpoint | Purpose |
|---|---|
| `POST /api/chat` | Chat front door: routes a message to the right desk capability |
| `POST /api/analyze/{symbol}` · `GET /api/runs/{id}/stream` | Start a full desk run; stream every agent step over SSE |
| `POST /api/feed` | Add a news item or document to the feed; affected stocks re-run |
| `POST /api/portfolio` | Risk-managed paper portfolio with stress tests |
| `GET /api/forecast/all` · `GET /api/forecast/metrics` | Forecasts for the universe; the model card |
| `GET /api/metrics/{symbol}` · `GET /api/company/{symbol}` · `GET /api/road/{symbol}` | Evidence catalogue, company story, 4-week probability fan |
| `GET /api/kg` · `/api/kg/path` · `/api/kg/impact` · `POST /api/ask` | Knowledge graph, exposure paths, shock propagation, Graph-RAG copilot |
| `GET /api/memo/{run_id}` | Institutional-style research memo |
| `GET /api/health` · `GET /api/cost` | Health and provider status; token and cost log |

---

## Project structure

```
backend/
  app/
    main.py            App factory: lifespan, CORS, security headers, router registration
    api/               One router per area (meta, research, forecasts, market, knowledge, chat), request schemas, SPA hosting
    errors.py          Named exception groups used by every handler
    config.py          Every tunable limit and setting in one place
    schemas.py         Typed contracts for every agent output
    llm.py             LLM gateway: provider fallback, disk cache, repair-or-abstain, cost log
    agents/            Chat router, desk agents, memo writer, Graph-RAG copilot, discovery screens
    graph/             LangGraph pipeline, run registry, unlisted investigator, autonomous watcher
    guard/             Injection defence (sanitise, rules, classifier, spotlight) and source verification
    retrieval/         Evidence store: chunking, BM25 search, citation verifier
    metrics/           Metric engine, shared helpers, scores (Piotroski, Altman, Beneish), company story, Road Ahead fan, macro
      pillars/         One module per pillar: growth, quality, safety, valuation, momentum, smart money, ...
    ml/                LightGBM forecaster, features, FinBERT sentiment
    risk/              Black-Litterman portfolio, VaR / CVaR, stress tests, rate-hike event study
    kg/                Knowledge graph and graph algorithms
    data/              NSE, RBI, prices, news, listings, frozen-dataset loader, disk cache
  tests/               159 offline tests (see below) + live Market Shock script
  scripts/             Sample capture, coverage report, universe warm-up, synthetic dataset generator
frontend/
  src/
    pages/             Chat, Desk, Judge, Graph, Portfolio, Road, Noise Filter, Time Machine, Memo
    components/        Forecast panel, icon array, compass, radar, debate arena, citations
    api.ts             Typed API client
    types.ts           Interfaces for every API response and stream event
    locales.ts         English, Hindi and Tamil strings
    *.test.ts          37 vitest tests
docs/                  Architecture, features, evaluation map, problem statement, metrics, deployment
Dockerfile             Two-stage build: React → Python runtime, non-root, health check
```

---

## Tests and quality gates

**196 automated tests, all offline and deterministic.**

| Suite | Tests | What it proves |
|---|---:|---|
| `test_injection_rules.py` | 18 | Every attack family is detected (incl. Hindi, full-width letters, white text, Unicode tags); ordinary news is not flagged; spotlight delimiters are random |
| `test_guard_offline.py` | 11 | Hidden HTML, source tiers, fake fraud quarantined, official confirmation accepted, two-outlet rule, hype clusters |
| `test_citation_verifier.py` | 10 | Misquotes, invented numbers and missing passages are caught; quarantined evidence can never be cited; the pipeline publishes only verified claims |
| `test_schemas.py` | 11 | The Judge cannot move the model beyond ±0.4 log-odds; stances are never trade instructions; output sizes are capped |
| `test_chat_router.py` | 16 | Tips and promised returns are refused; news without provenance is questioned; what-if questions map to the right macro factor |
| `test_risk_portfolio.py` | 8 | Every hard limit holds; profiles only tighten; CVaR ≥ VaR; stress maths; the rate-hike event study |
| `test_forecaster_validation.py` | 6 | Purged walk-forward splits never leak future labels; reliability bins are honest |
| `test_knowledge_graph.py` | 11 | Exposure paths carry provenance; shock propagation ranks exposed companies first; entity linking merges name variants |
| `test_metric_scoring.py` | 14 | Percentiles are oriented so higher is always better; missing and invalid data are ignored |
| `test_cache.py` | 7 | Fresh values are reused; an outage falls back to the last good copy, then the snapshot |
| `test_price_gaps.py` | 2 | An empty or throttled price response raises a named data error, and a missing sector index costs one metric, never the whole request |
| `test_frozen_dataset.py` | 3 | Frozen mode: cutoff enforced, anonymised codes, zero live fetches |
| `test_config_env.py` · `test_llm_provider.py` · `test_jsonsafe.py` | 15 | Key resolution, provider order, placeholder keys ignored, strict JSON |
| `test_api_smoke.py` | 27 | Every registered route is present and the SPA fallback never shadows an unknown API path; every GET route answers with strict JSON, security and disclosure headers, CORS rejection, 404s, 422 on oversized input (runs with a trained model) |
| `frontend/src/*.test.ts` | 37 | Every language has every string and is really translated; ₹ formatting; read-aloud voices; saved progress; risk-limit mapping; pillar scores; memo citation grouping, dates and file names |

```bash
cd backend
ruff check . && ruff format --check .       # lint + format: 0 issues
python -m pytest --cov=app                  # 159 tests with coverage
python tests/test_market_shocks.py          # live: real / fake / poisoned shocks against a running server

cd ../frontend
npm run lint && npm run format:check && npm test && npm run build   # oxlint, Prettier, vitest, strict TypeScript build
```

CI ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)) runs the lint job, the backend tests with coverage on Python 3.11, 3.12 and 3.13, and the frontend lint, Prettier check, tests and build on every push and pull request.

---

## Security, privacy and accessibility

- **[SECURITY.md](SECURITY.md)** maps every threat (prompt injection, hidden instructions, fake news, hype campaigns, source spoofing, hallucinated citations, LLM overreach, look-ahead leakage, oversized input, cross-origin abuse, secrets, container) to its mitigation, code and test.
- **[ACCESSIBILITY.md](ACCESSIBILITY.md)** lists the accessibility features and how they are checked.
- **Privacy:** no accounts, no personal data stored. Risk profile and journey progress stay in the browser's local storage; read-aloud runs in the browser.

---

## Deployment

- **Live:** [https://34-72-104-71.sslip.io](https://34-72-104-71.sslip.io) on a Google Cloud Compute Engine VM (e2-standard-2, `us-central1`), as one Docker container behind **Caddy with automatic HTTPS**. The container port is bound to `127.0.0.1`, so only the proxy is public.
- **The image:** two-stage build (React → Python 3.12 slim), CPU-only PyTorch, runs as an unprivileged user, with a health check on `/api/health`. Keys are passed at run time with `--env-file`, never baked in.
- **Step by step:** [docs/DEPLOY_GCP.md](docs/DEPLOY_GCP.md).

---

## Documentation

| Document | Contents |
|---|---|
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | System, pipeline, guard, risk and live-shock diagrams; design decisions |
| [docs/FEATURES.md](docs/FEATURES.md) | Every feature with its code path |
| [docs/PROBLEM_STATEMENT.md](docs/PROBLEM_STATEMENT.md) | The brief, the rules, and how FlashCash complies with each |
| [docs/EVALUATION_MAP.md](docs/EVALUATION_MAP.md) | Each scoring criterion mapped to evidence |
| [docs/METRICS.md](docs/METRICS.md) | The evidence catalogue and the research behind each metric |
| [docs/SYSTEM_IO.md](docs/SYSTEM_IO.md) · [docs/DATA_SOURCES.md](docs/DATA_SOURCES.md) | Inputs, outputs, sources of truth, data terms |
| [docs/DATASET_SCHEMA.md](docs/DATASET_SCHEMA.md) | Frozen-dataset format |
| [docs/COVERAGE.md](docs/COVERAGE.md) | Every covered company and its analysis status |
| [docs/BUILD_PLAN.md](docs/BUILD_PLAN.md) | Original build plan and algorithm choices |
| [docs/DEMO_SCRIPT.md](docs/DEMO_SCRIPT.md) | Three-minute walkthrough of the judge tests |
| [docs/DEPLOY_GCP.md](docs/DEPLOY_GCP.md) | Deployment on Google Cloud |

---

## Declarations

- **LLM providers.** The live demo uses **DeepSeek V4 Flash** through DeepSeek's OpenAI-compatible API. The desk also supports any model on **OpenRouter** (for example Anthropic Claude) and the local **Claude Code CLI**, and falls back to offline extractive agents when no LLM is configured.
- **Local models.** LightGBM with isotonic calibration (forecast), `ProsusAI/finbert` (news sentiment), `protectai/deberta-v3-base-prompt-injection-v2` (injection detection). Bootstrap paths, event studies, PageRank and Louvain are plain algorithms.
- **AI coding assistant.** Built with the help of **Claude Code** (Anthropic), used for research, architecture, code generation, refactoring and testing under the team's direction.
- **Data.** Only the public sources listed above, cited in the app and fetched within each provider's terms. No attempt is made to de-anonymise a provided dataset.
- **Libraries.** FastAPI, LangGraph / LangChain, LightGBM, scikit-learn, PyPortfolioOpt, NetworkX, Hugging Face Transformers, rank-bm25, RapidFuzz, datasketch, React, Vite, Tailwind CSS, Recharts, react-force-graph, i18next. Full lists: `backend/requirements.txt`, `frontend/package.json`.
- **Design inspirations** (studied, not copied): TauricResearch/TradingAgents, virattt/ai-hedge-fund, Microsoft's Spotlighting, López de Prado's purged cross-validation.

---

## License and disclaimer

Proprietary. Copyright (c) 2026 The FlashCash team, all rights reserved. The source is published for viewing and evaluation in the PromptWaves 2026 hackathon only; see [LICENSE](LICENSE).

FlashCash is an educational research tool. It does not provide investment advice, does not execute trades and makes no promise of returns. Markets are risky, and you can lose money.
