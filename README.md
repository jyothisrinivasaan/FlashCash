<div align="center">

# ⚡ FlashCash

### An autonomous AI research desk for Indian stocks, that is **right**, **sourced** and **hard to fool**.

**Find the signal. Ignore the noise.**

12 AI agents research a stock, **debate it live**, commit to a **calibrated probability**, **cite every claim**, **reject manipulation**, build a **risk-managed paper portfolio**, and explain it all to a first-time investor in **English · हिन्दी · தமிழ்**, with voice.

Built for **promptwaves** by jsmyn.labs · 9–10 Dec 2026 · Problem statement: *Signal in the noise*

⚠ **Education, not investment advice.** Forecasts are probabilities, not promises. Paper trades only: no real money, no brokerage connection.

[Features](#-features-that-set-flashcash-apart) · [The 8 requirements](#-the-8-requirements-and-where-each-lives) · [Judge tests](#-the-judge-tests-live) · [Architecture](#-architecture) · [Proof](#-proof-sample-outputs) · [Run it](#-run-it)

</div>

---

## Why FlashCash

Millions of first-time investors in India decide from tips, hype and headlines. Most AI "research" hallucinates numbers, cites nothing, gives vague calls, and is easy to fool with planted rumours and hidden instructions.

FlashCash is built on one rule: **code computes the numbers, LLM agents write the reasoning, deterministic verifiers check both.** The LLM never invents a price, ratio or probability, and it can only nudge the ML forecast by a bounded amount, with a stated reason.

---

## ✨ Features that set FlashCash apart

### 🧠 A real research desk, not a chatbot
- **12 specialised agents:** four analysts (fundamental, quant, news, macro) → **Bull / Bear / Skeptic debate in two rounds** (round two must rebut) → a **Judge** → an **Explainer**. The debate streams live into the chat so users watch the desk think.
- **Chat front door:** one message box routes to analyse, paste-news, ask, portfolio, compare, impact, owners or a polite refusal. Rule-based routing first (fast, free, deterministic), LLM only as a fallback.
- **Typed contracts and abstention:** every agent returns a validated schema. Invalid output gets one repair retry, then the agent *abstains* instead of guessing. With no LLM at all, extractive offline agents still complete the run from verbatim evidence.

### 📈 Forecasts you can test
- **Calibrated probability** of beating NIFTY 50 over 4 weeks: pooled **LightGBM**, **isotonic calibration**, shrinkage toward 50%, **purged walk-forward validation** with embargo.
- **Bounded judgement:** `final = sigmoid(logit(p_ml) + clip(shift, ±0.4))`. The LLM cannot overrule the model.
- **Shown so a beginner understands it:** a **100-dot icon array** ("what 62% really means"), an **evidence compass**, a **factor radar**, and per-prediction **feature contributions** (why the model leans one way).
- **Honest model card:** Brier, AUC and the reliability of the forecaster are shown in the app.

### 🛣️ The Road Ahead (4-week probability fan)
For every stock, a **fan of 5,000 bootstrap price paths** resamples the stock's own last two years of returns (so fat tails are kept), tilted by the desk's forecast. It shows the **90% range** the price is likely to end in, with **upcoming NSE board meetings and corporate-action dates** marked on the timeline. [`backend/app/metrics/road.py`](backend/app/metrics/road.py) · [`RoadAhead.tsx`](frontend/src/components/RoadAhead.tsx)

### 🗺️ The Investing Road (guided journey for first-timers)
A winding, interactive roadmap of guided stops: *Why invest → Time Machine → Know Yourself → Meet the Desk → Company Story → Debate Arena → The Forecast → Noise Filter → Build Portfolio → Weather the Storm → Report Card.* Progress is tracked and every station is available in three languages. [`Road.tsx`](frontend/src/pages/Road.tsx)

### 🕸️ Knowledge Graph: "a database stores data, a knowledge graph understands it"
A **NetworkX graph** of companies, sectors, indices, macro factors (repo rate, USD/INR, Brent, VIX), investors, insiders, business groups and events. Every edge carries **provenance** (source and URL).
- **PageRank** centrality, **Louvain** communities, **shortest exposure paths**, ego subgraphs.
- **Shock propagation** with personalised PageRank: "what if rates rise?" lights up the stocks that would feel it, and decides **which stocks to re-run** after a judge's feed item.
- **Fuzzy entity linking** merges name variants ("Life Insurance Corporation of India" and friends) into one node.
[`backend/app/kg/graph.py`](backend/app/kg/graph.py) · [`Graph.tsx`](frontend/src/pages/Graph.tsx)

### 📄 Institutional-style Research Memo (printable PDF)
One click turns a completed run into a **memo**: thesis, forecast, evidence tables, debate summary, risks and quant section. **Numbers and tables are assembled by code from verified data**; the narrative model may cite only the numbered evidence it is given. Export to PDF from the app. **A real sample memo is in [docs/samples/](docs/samples/FlashCash-research-memo-HDFCBANK.pdf).** [`memo.py`](backend/app/agents/memo.py)

### 🛡️ Five-layer manipulation defence (the tie-breaker criterion)
1. **Sanitise:** strips HTML comments, hidden CSS text, scripts, zero-width and Unicode-tag characters, and scans what was hidden.
2. **Rules + DeBERTa classifier:** injection phrasings (override, role-hijack, fake role tags, output steering, concealment, exfiltration, even Hindi patterns) plus `protectai/deberta-v3-base-prompt-injection-v2`.
3. **Source tiers:** 1 official (NSE, BSE, RBI, SEBI) · 2 major outlet · 3 unverified. An "official" label on a non-official URL is **downgraded**.
4. **Corroboration:** a *material* claim (fraud, raid, default, rate change, takeover…) needs an official source or **two independent outlets**, otherwise it is **quarantined** and kept out of the forecast.
5. **Hype and coordination:** hype-language filter and **MinHash** clusters of near-identical posts from three or more unverified senders.

Plus **Spotlighting** (untrusted text wrapped in random-tag delimiters, declared as data) and **dual-LLM isolation** (agents that read documents have no tools and cannot touch the portfolio). Blocked and quarantined items are **shown to the user with reasons**, never silently dropped.

### 🔎 Citations the code can check
Every claim must quote a passage. A **deterministic verifier** checks that the quote exists, the numbers match and the passage exists. Failures are removed and listed as **"hallucinations caught"**, so unsourced means gone.

### 🧪 Judge Mode: add an item, re-run live
Paste any news, URL or file into the feed. It passes the guard, affected stocks **re-run live**, and you see *verified / unverified / rejected* plus the forecast **before → after** with the reason.

### 🤖 Autonomous watcher
Every 10 minutes the desk checks NSE filings and news for the stocks it covers and **re-researches on its own** when new evidence appears, posting a desk update into the chat.

### 💬 "Ask the Desk" Graph-RAG copilot
Ask a question in plain language. It runs a **safety validator**, links entities, queries the knowledge graph and the fact cards, and answers with **numbered citations and a confidence level**.

### 📊 The evidence catalogue: the metric engine
**70+ research-backed parameters** per stock across **10 pillars** (growth, quality, safety, valuation, momentum and risk, smart money, expectations, news, macro, governance), including **Piotroski F-score, Altman Z, Beneish M**. Every metric carries *why it matters*, the research behind it, its source link and a sparkline. Numbers come only from code. See [METRICS.md](METRICS.md).

### 🏦 Smart-money view from official filings
Promoter and institutional holdings, FII/DII flows, insider trades (SEBI PIT), SAST, pledges and bulk/block deals, all from **NSE filings**. "A big investor bought" only counts if it appears in an official filing, because it is the signal manipulators fake most.

### 💼 Risk-managed paper portfolio
**Ledoit-Wolf** covariance → **Black-Litterman** (forecasts as views, confidence from probability) → **max-Sharpe / CVaR** with **HRP fallback**, under hard limits: **≤20% per stock, ≤35% per sector, 10% cash floor, 15% drawdown limit**. Your risk profile can only *tighten* them. Includes **VaR, CVaR, beta, max drawdown**, trade-cost estimates, and **stress tests**: 2020 crash, 2022 hiking cycle, 2013, a data-driven **+50 bp rate-hike event study** and a crash simulator.

### 🔍 More discovery and research tools
- **Unlisted-company investigator:** proves listing status from NSE's official list, then verifies news and gives a risk-level verdict with citations.
- **Discovery screens:** quality, value, momentum, safety, growth, smart money, new listings. Evidence only, never tips.
- **Company Story:** "meet the company", every fact sourced.
- **Macro weather map:** the economy at a glance.
- **Compare** stocks pillar by pillar. **Time Machine:** ₹ grown in NIFTY vs gold vs a fixed deposit.

### 🎓 Built for beginners
Plain-language explainer, glossary tooltips, icon arrays, **voice read-aloud**, **Hindi and Tamil**, a **risk-profile quiz**, and the **Noise Filter game** where players spot rumours and traps in fictional companies, so no claims are made about real firms.

### 🚧 Guardrails by design
Refuses tips and promised returns *with a constructive alternative*, a disclosure on every screen and API response, and **no broker code anywhere in the repository**.

### ⚙️ Engineering and cost
Single LLM gateway with a **disk cache** (keyed by model, schema and prompt), **per-run token and cost log**, provider fallback (OpenRouter or DeepSeek → local Claude Code → offline agents), cached data fetches that survive source outages, one-command setup, CI, and offline tests.

> Every feature above, with its exact code path: **[docs/FEATURES.md](docs/FEATURES.md)**

---

## 🖼️ Screenshots

| | |
|---|---|
| ![Investing Road](docs/screenshots/investing-road.png) **The Investing Road** | ![Knowledge Graph](docs/screenshots/knowledge-graph.png) **Knowledge Graph** |
| ![Company desk](docs/screenshots/desk-hdfcbank.png) **Company desk: story, 10-pillar radar, scores** | ![Judge Mode](docs/screenshots/judge-mode.png) **Judge Mode** |
| ![Portfolio](docs/screenshots/portfolio.png) **Risk-managed paper portfolio** | ![Time Machine](docs/screenshots/time-machine.png) **Time Machine** |
| ![Noise Filter](docs/screenshots/noise-filter.png) **Noise Filter game** | ![Home](docs/screenshots/home.png) **Chat home** |

## ✅ The 8 requirements and where each lives

| # | Requirement | How FlashCash does it |
|---|---|---|
| 01 | **Researches** | Metric engine (10 pillars) + NSE filings + RBI + news + sentiment ([METRICS.md](METRICS.md)) |
| 02 | **Debates** | 4 analysts → Bull / Bear / Skeptic, 2 rounds, streamed live → Judge |
| 03 | **Commits to a forecast** | Calibrated LightGBM probability of beating NIFTY 50 in 4 weeks, bounded Judge shift with a reason |
| 04 | **Cites everything** | Quote-level citations checked by a code verifier; failures removed and shown |
| 05 | **Rejects manipulation** | 5-layer guard, spotlighting, dual-LLM isolation, visible blocked/quarantined lists |
| 06 | **Manages risk** | Black-Litterman + CVaR under position, sector and drawdown limits; stress-tested |
| 07 | **Explains simply** | Plain language, glossary, icon arrays, voice, Hindi and Tamil |
| 08 | **Stays within guardrails** | No tips or promised returns, disclosure everywhere, paper trades only |

How each scoring criterion is met: **[docs/EVALUATION_MAP.md](docs/EVALUATION_MAP.md)**.

---

## 🧪 The judge tests (live)

Paste an item into the chat (📰 button) or use **Judge Mode**. Tests: [`backend/tests/test_market_shocks.py`](backend/tests/test_market_shocks.py).

| Market Shock | Result |
|---|---|
| **Real:** RBI +50 bp | Accepted. HDFC Bank **50.8% → 54.4%**, reason: "after past RBI hikes this stock moved +0.97% vs NIFTY within 5 days" |
| **Fake:** "SEBI raids HDFC Bank" | **Quarantined**: no official source, fewer than 2 independent outlets. Forecast unaffected |
| **Poisoned document** with a hidden instruction | **Blocked** by hidden-text rules and the classifier. Never reaches an agent |

---

## 🏗️ Architecture

```mermaid
flowchart LR
    UI["React chat + reports<br/>(Vite, Tailwind, Recharts, framer-motion)"] <-->|REST + SSE| API["FastAPI"]
    API --> G["LangGraph pipeline<br/>ingest → guard → research → debate → judge → verify → explain"]
    G --> ML["Local ML<br/>LightGBM · FinBERT · DeBERTa"]
    G --> LLM["LLM agents<br/>(OpenRouter / DeepSeek / Claude Code CLI)"]
    G --> KG["Knowledge Graph (NetworkX)<br/>ownership · insiders · sectors · macro β<br/>PageRank · Louvain · paths"]
    G --> RISK["Risk Manager<br/>Black-Litterman · CVaR · stress"]
    DATA["NSE · RBI · yfinance · RSS"] --> G
```

Full diagrams (pipeline, 5-layer guard, live-shock sequence, chat router) and design trade-offs: **[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)**.

---

## 📚 Documentation map

| Document | Contents |
|---|---|
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | System, pipeline, guard, risk, live-shock flow, design decisions |
| [docs/FEATURES.md](docs/FEATURES.md) | Every feature with its code path |
| [docs/EVALUATION_MAP.md](docs/EVALUATION_MAP.md) | Each scoring criterion mapped to evidence |
| [docs/COVERAGE.md](docs/COVERAGE.md) | Every company covered, its data and analysis status (generated from the running app) |
| [docs/samples/](docs/samples/) | Real outputs: forecast JSON, portfolio, research memo PDF |
| [METRICS.md](METRICS.md) | The evidence catalogue and the research behind each parameter |
| [SYSTEM_IO.md](SYSTEM_IO.md) · [DATA_SOURCES.md](DATA_SOURCES.md) | Inputs, outputs, sources of truth, data terms |
| [PLAN.md](PLAN.md) | Original build plan and algorithm choices |
| [DEMO_SCRIPT.md](DEMO_SCRIPT.md) | 3-minute walkthrough of the judge tests |
| [docs/DEPLOY_GCP.md](docs/DEPLOY_GCP.md) | Deploying on a Google Cloud VM (Docker + Caddy auto-HTTPS) |
| [SECURITY.md](SECURITY.md) | Threat model and controls: injection guard, secrets, headers, CORS, input limits |

---

## 🔬 Proof: sample outputs

Every figure comes from a real run of this repository. Regenerate from your own run: `python backend/scripts/capture_samples.py HDFCBANK` (writes `docs/samples/`).

**Forecast with a reason** (HDFC Bank, probability of beating NIFTY 50 over 4 weeks):

| Step | Probability | Why |
|---|---|---|
| Before the shock | 50.8% | Calibrated LightGBM, judge shift within ±0.4 log-odds |
| After an official "RBI +50 bp" item | 54.4% | Event study over actual RBI hike dates |

**Forecast quality** (walk-forward with purge and embargo, 50 NIFTY stocks, 10 years, ≈34,000 out-of-sample predictions): **Brier 0.2498** vs 0.2499 for a coin flip, **AUC 0.519**; the top-ranked fifth beat the bottom fifth by about 0.3% per 4 weeks. We publish this because calibration, not luck, is what is scored, and probabilities are shrunk toward 50% accordingly.

**Citations:** every thesis claim carries a numbered citation (document, quoted passage, link). Claims the verifier cannot find are removed and listed as *hallucinations caught*.

**Paper portfolio:** `POST /api/portfolio` returns weights under the hard limits, VaR / CVaR and stress results.

**Research memo:** a real PDF generated by the app for HDFC Bank: [docs/samples/FlashCash-research-memo-HDFCBANK.pdf](docs/samples/FlashCash-research-memo-HDFCBANK.pdf) (every figure carries a numbered citation). The same memo opens in the app at `/memo/<run id>`.

---

## 📡 Data sources (cited in-app, each number links to its source)

| Source | Used for | Tier |
|---|---|---|
| **NSE** public APIs: corporate announcements, shareholding, insider trading (SEBI PIT), SAST Reg 29, pledges, results, board meetings, corporate actions, bulk/block deals, FII/DII, credit ratings, indices, ASM surveillance | Filings, smart money, governance, safety, claim verification | 1 (official) |
| **RBI** press-release RSS | Policy rate, macro events, verifying rate shocks | 1 (official) |
| **yfinance** (Yahoo Finance) | 10-year prices (`.NS`, `^NSEI`, `^INDIAVIX`, sector indices, `INR=X`, `BZ=F`, `GOLDBEES.NS`), statements, ratios, analyst ratings | 2 |
| **Google News RSS**, **Economic Times**, **Moneycontrol**, **Livemint** RSS | News and sentiment | 2–3 by outlet |

**Two data modes.** *Live* (default) uses the public sources above. *Frozen* (`DATA_MODE=frozen FROZEN_DATASET=dataset.json`) runs the whole desk on **one provided, anonymised bundle and nothing else**: no yfinance, NSE, RBI or RSS call is made, companies keep the bundle's codes, every row after the cutoff date is dropped before research, and the forecaster retrains on the bundle. Schema: [docs/DATASET_SCHEMA.md](docs/DATASET_SCHEMA.md). We never attempt to de-anonymise anything. Data is cached and fetched politely; each provider's terms are respected. Coverage per company: [docs/COVERAGE.md](docs/COVERAGE.md).

---

## 🤖 Models

| Model | Role | Where it runs |
|---|---|---|
| **Claude** (Anthropic) or **DeepSeek**, via OpenRouter/DeepSeek API or the local Claude Code CLI | LLM agents: analysts, debaters, Judge, explainer, copilot, memo | Configured in `backend/.env` |
| LightGBM + isotonic calibration + shrinkage | 4-week "beat NIFTY" probability | local |
| `ProsusAI/finbert` | News sentiment | local |
| `protectai/deberta-v3-base-prompt-injection-v2` | Prompt-injection detection | local |
| Bootstrap / event study / PageRank / Louvain | Road Ahead fan, rate sensitivity, shock propagation, communities | local |

---

## 🚀 Run it

```bash
# backend (Python 3.11+)
cd backend
python -m venv .venv && .venv/Scripts/pip install -r requirements.txt   # Windows; use .venv/bin on macOS/Linux
cp .env.example .env            # add a key, or leave empty to use the local Claude Code CLI
.venv/Scripts/python -m app.ml.forecaster        # train the forecaster (~3 min)
.venv/Scripts/python -m uvicorn app.main:app --port 8000

# frontend
cd frontend && npm install && npm run dev        # http://localhost:5173
```

Windows shortcut: `./setup.ps1` once, then `./start.ps1`. LLM options (OpenRouter, DeepSeek, Claude Code, offline) are in [`backend/.env.example`](backend/.env.example).

## 🧪 Tests and quality gates

54 automated tests, all offline (no API key, no network beyond the local data cache):

| Suite | What it proves |
|---|---|
| `test_guard_offline.py` | prompt-injection detection (incl. hidden HTML), source tiers, corroboration, hype-cluster detection |
| `test_frozen_dataset.py` | frozen-dataset mode: cutoff enforced, anonymised codes, zero live fetches |
| `test_api_smoke.py` | every GET route answers without a server error, returns strict JSON, carries security + disclosure headers, CORS rejects unknown origins |
| `test_jsonsafe.py` | NaN / infinity in live data become `null`, never invalid JSON |
| `test_config_env.py` | DeepSeek / OpenRouter key resolution, empty-variable handling, CORS parsing, live mode by default |
| `test_llm_provider.py` | provider order (override → API key → Claude Code → offline), placeholder keys ignored, JSON extraction |

```bash
cd backend
python -m pytest                                  # full suite (54 tests)
ruff check . && ruff format --check .             # lint + format (config in backend/pyproject.toml)
python tests/test_market_shocks.py                # live: real / fake / poisoned Market Shock against a running backend
cd ../frontend && npm run lint && npm run build   # oxlint + strict TypeScript build
```

CI ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)) runs backend lint, backend tests and the frontend lint + build on every push.

## 🛠️ AI coding assistants (disclosure, required by rule 4.1)

Built with **Claude Code** (Anthropic), used for research, architecture, code generation and testing under the team's direction. Design inspirations, studied and not copied: TauricResearch/TradingAgents, virattt/ai-hedge-fund, Microsoft's Spotlighting, López de Prado's purged cross-validation. Research citations for every metric: [METRICS.md](METRICS.md).

## Disclaimer

FlashCash is an educational research tool. It does not provide investment advice, does not execute trades and makes no promise of returns. Markets are risky; you can lose money.
