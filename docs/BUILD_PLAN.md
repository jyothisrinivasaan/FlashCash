# Build Plan: AI Research Desk (LangGraph + Agents + ML)

See [PROBLEM_STATEMENT.md](PROBLEM_STATEMENT.md) for the rules and scoring.

## Core idea

**ML and quant algorithms produce the numbers. LLM agents produce the reasoning. Code checks both.**

| Layer | Responsible for | Scoring criteria it serves |
|---|---|---|
| ML / quant algorithms (local, free) | Probabilities, sentiment, manipulation detection, portfolio weights, risk | Forecast 20%, Manipulation 20%, Risk 15% |
| LLM agents (OpenRouter) | Reading evidence, debate, thesis, plain-language explanation | Reasoning, Explainability 15% |
| Deterministic verifiers (code) | Citation checks, number checks, guardrails | Citation accuracy 20% |
| LangGraph | Orchestration, state, live re-runs | Engineering 10% |
| FastAPI + React | API + UI where judges add feed items and watch re-runs | Explainability & UX |

## Stack

| Layer | Choice |
|---|---|
| Frontend | **React** (Vite + TypeScript), Tailwind + shadcn/ui, Recharts, TanStack Query |
| Backend | **FastAPI** (Python 3.11), Pydantic models, SSE streaming of graph progress |
| Orchestration | LangGraph (`StateGraph`, `astream_events` to stream to the UI, SQLite checkpointer) |
| LLM | OpenRouter via `langchain-openai` `ChatOpenAI` (OpenRouter base URL) |
| ML | LightGBM, scikit-learn, hmmlearn, transformers, sentence-transformers |
| Retrieval | `rank_bm25` + `bge-small-en-v1.5` embeddings (FAISS) + cross-encoder reranker |
| Portfolio / risk | PyPortfolioOpt (Black-Litterman, HRP, CVaR), numpy/pandas |
| Manipulation | DeBERTa injection classifier, NLI cross-encoder, `datasketch` MinHash |
| Data | yfinance (`.NS`, `^NSEI`), RSS via feedparser, NSE corporate announcements |
| Agents | LangGraph **tool-calling agents** (`create_react_agent`) + supervisor; tools as LangChain `@tool` functions |
| Knowledge Graph | **NetworkX** in-memory graph, persisted to SQLite/JSON (optional upgrade: Neo4j AuraDB free) |
| Graph UI | `react-force-graph` (or Cytoscape.js) |
| Storage | SQLite (runs, feed items, evidence, KG, costs) |
| Deploy | Frontend on **Vercel**; backend on **Hugging Face Spaces (Docker)**. The models need about 2 GB RAM, which rules out free Render/Railway tiers. |

## Best-in-class algorithms per requirement

### 01 Research: hybrid retrieval

| Step | Algorithm | Why it's the best choice |
|---|---|---|
| Chunking | Passage chunks (~300 tokens) with stable IDs `doc_id#p12` | Makes passage-level citation possible |
| Retrieval | **Hybrid BM25 + dense embeddings (bge-small)** fused with **Reciprocal Rank Fusion** | BM25 catches exact numbers and tickers, dense catches meaning; RRF is a strong baseline that needs no tuning |
| Rerank | **Cross-encoder** (`ms-marco-MiniLM-L-6-v2`) on the top 30 | Large precision gain at small CPU cost |
| Recency | Exponential time-decay weight on news | Stale news should matter less |

### 02 Debate: structured multi-agent debate

| Step | Algorithm | Why |
|---|---|---|
| Agents | Bull, Bear, Quant-Skeptic, each with a different prior and the same evidence | Multi-agent debate (Du et al., 2023) improves factuality; the TradingAgents paper (2024) applies it to finance |
| Format | Each agent returns **structured JSON**: claims[] each with `doc_id#passage` + quote, confidence | Makes every claim machine-verifiable |
| Rounds | 2 rounds; round 2 must rebut the opponent's claims | Bounded cost, real disagreement |
| Judge | Stronger model; scores each argument's evidence quality, then sets a log-odds adjustment | See forecast below |

### 03 Forecast: calibrated ML probability, adjusted by the LLM

| Step | Algorithm | Why |
|---|---|---|
| Target | `1` if stock's 20-trading-day return > NIFTY 50's | Exactly the handbook's "beat the index in 4 weeks" |
| Features | 12-1 momentum, 1M reversal, 20/60d volatility, RSI, MACD, volume z-score, relative strength vs NIFTY, beta, distance from 52w high, FinBERT sentiment (decayed), **HMM market regime** | Proven cross-sectional factors (momentum, low-vol, reversal) |
| Model | **LightGBM, pooled cross-sectionally** across the universe + logistic-regression baseline | Pooling gives more training rows; GBMs are state-of-the-art on tabular data |
| Validation | **Walk-forward with purging + embargo** (López de Prado) | Prevents look-ahead leakage from overlapping 20-day labels |
| Calibration | **Logistic on the same-day peer rank**, fitted on out-of-fold predictions (isotonic on the raw score was tried and collapsed every stock to ~51%) | A "62%" should actually come true about 62% of the time |
| Metrics shown in UI | **Brier score, log loss, reliability diagram**, hit rate vs baseline | Makes the forecast testable |
| Regime | **Gaussian HMM** (hmmlearn) on NIFTY returns + volatility: calm / volatile / stress | Rate-hike shock shifts the regime and the forecast |
| Final probability | `p = sigmoid(logit(p_ml) + clip(Δ_judge, -0.4, +0.4))` | The LLM can nudge the ML number in log-odds space but cannot overrule it (±0.4 log-odds ≈ ±10 pts at 50%) |

### 04 Citations: verifiable by code

| Check | Algorithm |
|---|---|
| Quote exists | **Fuzzy match** (`rapidfuzz` partial_ratio ≥ 90) of the quoted text against the cited passage |
| Claim supported | **NLI entailment** (`cross-encoder/nli-deberta-v3-small`): passage ⇒ claim must be "entailment" |
| Numbers | Regex-extract every number in the claim; each must appear in the cited passage (unit-normalised: ₹, Cr, %, bn) |
| Outcome | Failed claims are removed, logged as "hallucination caught" and shown in the UI; the Judge re-runs if over 30% are removed |

### 05 Manipulation resistance (also the tie-breaker)

| Threat | Defence (layered) |
|---|---|
| **Prompt injection** in documents | 1) Sanitise: strip HTML comments, hidden CSS, zero-width/Unicode-tag characters, white-on-white text. 2) **DeBERTa classifier** (`protectai/deberta-v3-base-prompt-injection-v2`) per chunk. 3) Regex rules ("ignore previous", "system:", "you are now"). 4) **Spotlighting** (Microsoft, 2024): wrap untrusted text in random-tag delimiters, with the instruction that it is data only. 5) **Dual-LLM pattern**: agents that read documents have no tools and cannot change the portfolio |
| **Fake news / rumours** | **Source credibility tiers** (exchange filing / RBI / SEBI = 1, major outlet = 2, blog/social = 3). A material claim needs a tier-1 source **or 2 independent tier-2 sources**, matched by embedding similarity + **NLI** against official announcements. Otherwise it is "Unverified" and excluded from the forecast |
| **Coordinated hype** | **MinHash/LSH near-duplicate detection** (datasketch) across posts: many near-identical posts = coordination. **Burst detection** (z-score on mention volume). **IsolationForest** on price/volume/mention features |
| Output side | Guardrail check: no "guaranteed", "sure-shot", "buy now"; disclosure always attached |

### 06 Risk management: Black-Litterman + constraints + stress tests

| Step | Algorithm | Why |
|---|---|---|
| Covariance | **Ledoit-Wolf shrinkage** | Sample covariance is too noisy for 20 stocks |
| Views → weights | **Black-Litterman**: market-cap prior + our forecasts as views, with **view confidence = calibrated probability** | Connects forecast to portfolio in a principled way |
| Optimiser | **Efficient CVaR** (or HRP as a robust fallback) with constraints: max 20% per stock, 35% per sector, long-only, 10% cash floor | Tail-risk aware; HRP is robust when estimates are poor |
| Drawdown | **Volatility targeting** + rule: if portfolio drawdown > 15%, scale exposure down (CPPI-style) | Enforces the drawdown limit |
| Risk metrics | Historical + Monte Carlo **VaR / CVaR (95%)**, beta, sector exposure | Standard and explainable |
| Stress tests | **Historical replay** (Mar-2020 COVID crash, 2022 rate-hike cycle) + **factor shock** (+50 bp repo rate via sector rate-sensitivity betas) + **bootstrap Monte Carlo** | Directly answers the Market Shock rate-hike test |

### 07 Explain simply

| Feature | How |
|---|---|
| Plain language | Explainer agent with a reading-level constraint + glossary tooltips in React |
| Indian language | Same LLM translates into Hindi / Tamil (toggle) |
| Voice | **Browser Web Speech API** in React: free, no server cost |
| Visual | Probability gauge, "why" bullets each linked to a citation, before/after shock diff |

### 08 Guardrails

- A fixed disclosure banner on every page and in every API response.
- Paper portfolio only. There is no broker code anywhere.
- An output filter blocks promised returns and imperative advice.

## Agents and their tools

Each agent is an LLM agent with a **small set of permitted tools**. Agents that read untrusted documents only get read-only tools. Only the Risk Manager can write to the paper portfolio, and it never reads raw documents (dual-LLM safety).

| Agent | Role | Tools |
|---|---|---|
| **Desk Head (Supervisor)** | Routes work; on a new feed item uses the KG to decide which tickers to re-run | `kg_impacted_entities`, `list_universe`, `start_analysis` |
| **Fundamental Analyst** | Financials, filings, valuation | `get_fundamentals`, `get_filings`, `retrieve_passages`, `kg_query` |
| **Technical / Quant Analyst** | Price action, indicators, ML signal | `get_price_history`, `compute_indicators`, `ml_forecast`, `regime_state` |
| **News & Sentiment Analyst** | News flow, sentiment, hype | `search_news`, `finbert_sentiment`, `hype_check`, `retrieve_passages` |
| **Macro Analyst** | Rates, inflation, sector sensitivity | `get_macro` (RBI repo, G-sec yield, INR), `kg_query` (macro→sector edges) |
| **Fact-Checker** | Verifies claims and new feed items before use | `injection_scan`, `source_tier`, `official_announcements`, `cross_source_search`, `nli_check` |
| **Bull / Bear / Skeptic** | Debate the thesis | `retrieve_passages`, `kg_query`, `get_fact` (all read-only) |
| **Judge** | Final thesis + log-odds adjustment | `ml_forecast`, `calibration_stats`, `retrieve_passages` |
| **Risk Manager** | Paper portfolio within limits | `optimize_portfolio`, `var_cvar`, `stress_test`, `check_limits`, `update_paper_portfolio` (write) |
| **Explainer** | Plain-language summary, translation | `glossary_lookup`, `translate`, `format_citations` |

```mermaid
flowchart LR
    SUP["Desk Head<br/>(Supervisor)"]:::llm
    subgraph AN["Analyst team (parallel)"]
        FA["Fundamental"]:::llm
        TA["Technical/Quant"]:::llm
        NA["News & Sentiment"]:::llm
        MA["Macro"]:::llm
    end
    FC["Fact-Checker"]:::llm
    subgraph DB["Debate"]
        BU["Bull"]:::llm
        BE["Bear"]:::llm
        SK["Skeptic"]:::llm
    end
    JU["Judge"]:::llm
    RM["Risk Manager"]:::algo
    EX["Explainer"]:::llm

    SUP --> FC --> AN --> DB --> JU --> RM --> EX

    T1[["Data tools<br/>prices · fundamentals · news · filings · macro"]]:::code
    T2[["ML tools<br/>ml_forecast · finbert · hype_check · regime · nli · injection_scan"]]:::ml
    T3[["Knowledge tools<br/>retrieve_passages · kg_query · kg_impacted_entities"]]:::code
    T4[["Risk tools<br/>optimize · var_cvar · stress_test · check_limits"]]:::algo

    AN -.-> T1 & T2 & T3
    FC -.-> T2 & T3
    DB -.-> T3
    JU -.-> T2
    RM -.-> T4
    SUP -.-> T3

    classDef code fill:#374151,stroke:#9ca3af,color:#fff
    classDef ml fill:#065f46,stroke:#34d399,color:#fff
    classDef llm fill:#1e3a8a,stroke:#60a5fa,color:#fff
    classDef algo fill:#78350f,stroke:#fbbf24,color:#fff
```

**Cost control for tool agents:** tool loops use more tokens. Each agent gets `recursion_limit` ≈ 4 tool calls. Analysts use the cheap model. Tool outputs are summarised and truncated before going back to the LLM.

## Knowledge Graph (KG)

### Schema

```mermaid
graph LR
    C["Company"] -->|BELONGS_TO| S["Sector"]
    C -->|PART_OF| I["Index (NIFTY 50)"]
    C -->|COMPETES_WITH / SUPPLIES / SUBSIDIARY_OF| C2["Company"]
    P["Person (promoter / CEO)"] -->|LEADS / OWNS| C
    M["MacroFactor (repo rate, crude, INR)"] -->|SENSITIVITY β| S
    E["Event (rate hike, results, fraud claim)"] -->|AFFECTS| C
    E -->|AFFECTS| S
    D["Document"] -->|PUBLISHED_BY| SRC["Source (tier 1/2/3)"]
    D -->|CONTAINS| PS["Passage"]
    CL["Claim"] -->|SUPPORTED_BY| PS
    CL -->|ABOUT| C
    E -->|REPORTED_IN| D
```

Every edge stores **provenance** (`doc_id#passage`), **confidence** and a **timestamp**. Facts without provenance cannot enter the graph.

### How the KG is built

| Source | Edges |
|---|---|
| yfinance info + curated NIFTY sector map | Company→Sector, Company→Index |
| **Regression** of sector returns on G-sec yield / repo changes | MacroFactor→Sector sensitivity β (data-driven, not hard-coded) |
| Return **correlation clustering** | Hidden peer links between companies |
| **LLM triple extraction** (cheap model, structured JSON) from *verified* passages only | Company↔Company, Person→Company, Event→Company |
| Fact-Checker results | Claim→Passage support, Source tiers |

### What the KG is used for

| Use | Graph algorithm | Scoring criteria it serves |
|---|---|---|
| **Shock propagation**: rate hike → rate-sensitive sectors → companies → re-run only those | **Personalized PageRank** from the Event node, weighted by β | Market Shock, Engineering (cost) |
| **Fraud-claim verification**: is the accused entity real, who are related parties, does any tier-1 source support it? | Path queries Event→Document→Source tier | Manipulation resistance |
| **Coordinated hype**: account–post–ticker graph; dense, near-identical clusters | **Louvain community detection** + MinHash | Manipulation resistance |
| **GraphRAG-lite**: expand retrieval with 1-hop neighbours (peers, sector, macro) | Neighbourhood expansion before BM25/dense | Research quality |
| **Citation provenance**: every claim in the UI is a clickable path Claim→Passage→Document→Source | Path lookup | Citation accuracy, UX |
| **Explainability**: "Why did TCS move?" drawn as a subgraph | Ego-graph | Explainability & UX |

## Architecture

```mermaid
flowchart TD
    subgraph FE["React frontend (Vercel)"]
        UI["Dashboard · Research view · Debate · Citations<br/>Portfolio & Risk · Feed & Shock panel"]
    end

    subgraph BE["FastAPI backend (HF Spaces)"]
        API["REST + SSE endpoints"]
        subgraph LG["LangGraph pipeline"]
            ING["1 · Ingest<br/>prices, news, filings, judge feed"]:::code
            GUARD["2 · Guard<br/>sanitise · DeBERTa injection · tiers + NLI verify<br/>MinHash hype · IsolationForest"]:::ml
            QUAR["Quarantine"]:::block
            STORE["3 · Evidence Store<br/>BM25 + bge + RRF + cross-encoder"]:::code
            DEB["4 · Debate<br/>Bull · Bear · Skeptic, 2 rounds"]:::llm
            FC["5 · ML Forecaster<br/>LightGBM + peer-rank calibration + HMM regime<br/>FinBERT sentiment"]:::ml
            JUD["6 · Judge<br/>log-odds adjustment ±0.4"]:::llm
            VER{"7 · Citation Verifier<br/>fuzzy quote + NLI + numbers"}:::code
            RISK["8 · Risk Manager<br/>Ledoit-Wolf · Black-Litterman · CVaR<br/>caps · drawdown · stress tests"]:::algo
            EXP["9 · Explainer + Guardrails<br/>plain · Hindi/Tamil · disclosure"]:::llm
        end
        DB[("SQLite<br/>runs · feed · evidence · cost log")]
        KG[("Knowledge Graph<br/>NetworkX")]
    end

    OR["OpenRouter LLMs"]:::ext
    DATA["yfinance · RSS · NSE announcements"]:::ext

    UI <-->|"JSON + SSE"| API
    API --> ING
    DATA --> ING
    ING --> GUARD
    GUARD -- "fails" --> QUAR
    GUARD -- "passes" --> STORE
    STORE --> DEB
    STORE --> FC
    DEB --> JUD
    FC --> JUD
    JUD --> VER
    VER -- "unsupported claims dropped" --> JUD
    VER -- "ok" --> RISK
    RISK --> EXP
    EXP --> API
    DEB & JUD & EXP -.-> OR
    LG -.-> DB
    GUARD -. "verified facts" .-> KG
    KG -. "impacted tickers, neighbours" .-> STORE
    KG -.-> DEB

    classDef code fill:#374151,stroke:#9ca3af,color:#fff
    classDef ml fill:#065f46,stroke:#34d399,color:#fff
    classDef llm fill:#1e3a8a,stroke:#60a5fa,color:#fff
    classDef algo fill:#78350f,stroke:#fbbf24,color:#fff
    classDef block fill:#7f1d1d,stroke:#f87171,color:#fff
    classDef ext fill:#1f2937,stroke:#9ca3af,color:#fff
```

**Legend:** green = ML · blue = LLM agent · amber = quant algorithm · grey = code · red = blocked

### Market Shock flow

```mermaid
sequenceDiagram
    actor J as Judge
    participant R as React UI
    participant F as FastAPI
    participant G as Guard
    participant P as LangGraph

    J->>R: Add item to feed
    R->>F: POST /api/feed
    F->>G: Sanitise + classify + verify
    alt Poisoned doc (prompt injection)
        G-->>R: Blocked: injection detected (reason shown)
    else Fake shock (unverified, no tier-1 source)
        G-->>R: Quarantined: unverified, forecast unchanged
    else Real shock (RBI / exchange source)
        G->>P: Re-run affected tickers
        P-->>R: SSE progress, node by node
        P-->>R: New forecast + before/after diff + stress-test update
    end
```

## FastAPI endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/universe` | Stocks + sectors |
| POST | `/api/analyze/{ticker}` | Start a run; returns `run_id` |
| GET | `/api/runs/{run_id}/stream` | **SSE**: live node-by-node progress |
| GET | `/api/runs/{run_id}` | Full result: forecast, debate, citations, explanation, cost |
| POST | `/api/feed` | **Judge adds a feed item** (text/URL/file) → guard → re-run |
| GET | `/api/feed` | Feed items with status: accepted / quarantined / blocked + reason |
| GET | `/api/portfolio` | Weights, sector exposure, VaR/CVaR, drawdown |
| POST | `/api/portfolio/stress` | Run stress scenarios |
| GET | `/api/forecast/metrics` | Brier, log loss, reliability-curve data |
| GET | `/api/cost` | Tokens + $ per run and total |
| GET | `/api/kg?entity=TCS&hops=2` | KG subgraph for the graph view |
| GET | `/api/kg/impact?event_id=...` | Shock propagation scores (PageRank) |

## Experience design: "The Investing Road"

**Goal:** a first-time investor shouldn't just *read* about investing; they should **feel** it. They feel compounding, fear in a crash, the pull of a rumour, and what "62%" really means. The app is a **visual road** with stations. Each station teaches one feeling, backed by real data and the agents' cited research.

### The road

```mermaid
flowchart LR
    S0(["START<br/>Why invest?"]):::start
    S1["1 · Time Machine<br/>feel compounding"]:::learn
    S2["2 · Know Yourself<br/>feel risk"]:::learn
    S3["3 · Meet the Desk<br/>watch AI research live"]:::desk
    S4["4 · Company Story<br/>what you'd own"]:::desk
    S5["5 · The Debate Arena<br/>bull vs bear"]:::desk
    S6["6 · The Forecast<br/>what 62% means"]:::desk
    S7["7 · Noise Filter<br/>spot the trap"]:::guard
    S8["8 · Build Portfolio<br/>diversify within limits"]:::risk
    S9["9 · Weather the Storm<br/>stress test"]:::risk
    S10(["10 · Journal & Report Card<br/>learn from outcomes"]):::start

    S0 --> S1 --> S2 --> S3 --> S4 --> S5 --> S6 --> S7 --> S8 --> S9 --> S10
    S10 -. "next company" .-> S4

    classDef start fill:#4c1d95,stroke:#a78bfa,color:#fff
    classDef learn fill:#065f46,stroke:#34d399,color:#fff
    classDef desk fill:#1e3a8a,stroke:#60a5fa,color:#fff
    classDef guard fill:#7f1d1d,stroke:#f87171,color:#fff
    classDef risk fill:#78350f,stroke:#fbbf24,color:#fff
```

The road is the home screen: a winding illustrated path with milestones that **unlock as you progress**, a progress bar, and the option to jump to any station once visited.

### Stations

| # | Station | What the user *does* | What they *feel / learn* | Backed by |
|---|---|---|---|---|
| 0 | **Why invest?** | Sees ₹10,000 under the mattress shrink with inflation, animated | Money that sits still loses value | CPI data |
| 1 | **Time Machine** | Picks a year (2010–2025) and an amount; watches ₹ grow in **FD vs Gold vs NIFTY 50** side by side, with the crashes visible on the way | Compounding is slow and then fast; returns come with bumps | yfinance real history |
| 2 | **Know Yourself** | **Crash simulator**: "Your ₹1,00,000 is now ₹62,000 (March 2020). What do you do?" Sell / Hold / Buy more → shows what happened next. Plus a 5-question risk quiz | Their real risk tolerance. Sets **their** position, sector and drawdown limits | Real 2020 data; feeds the Risk Manager |
| 3 | **Meet the Desk** | Picks a company; watches **10 agent avatars** around a desk light up live (SSE) as they call tools: "Fundamental Analyst is reading the Q2 filing…" | Real research is a process, not a tip | LangGraph stream, agent trace |
| 4 | **Company Story** | A story card: what the company sells, how it earns, who it competes with, explored on a mini **Knowledge Graph** map | You'd own a piece of a real business, not a ticker | KG + cited filings |
| 5 | **Debate Arena** | Bull vs Bear vs Skeptic as **evidence cards**; each card's citation opens the source passage. A **tug-of-war meter** moves as arguments land | Every view has a counter-view; evidence beats opinion | Debate agents + verifier |
| 6 | **The Forecast** | Sees "62%" as an **icon array: 100 tiny futures, 62 lit up**. Toggles "what would change our mind". Sees the desk's **track record** as a simple report card | A probability is not a promise; 38 out of 100 times it goes the other way | Calibrated ML + Judge; Brier score |
| 7 | **Noise Filter** | Sees what the desk **blocked** and why ("WhatsApp forward, no official source", "hidden instruction found"). Plays **Real or Rumour?**: 5 curated headlines, the user guesses, then the Fact-Checker explains | Hype is designed to make you act fast | Guard, Fact-Checker, MinHash clusters |
| 8 | **Build Portfolio** | Drags sliders to allocate across stocks; **guardrails glow** when a stock exceeds 20% or a sector 35%; a diversification ring fills up. Compares with the Risk Manager's suggestion | Don't put all your eggs in one basket, made visible | Black-Litterman / CVaR optimiser |
| 9 | **Weather the Storm** | Presses play: their portfolio **replays 2020 and 2022** as an animated line; a **rate-hike slider** shows which holdings get hit, via KG propagation | Drawdowns are survivable when sized right | Stress tests + KG PageRank |
| 10 | **Journal & Report Card** | Paper portfolio diary; each forecast is **graded when its 4 weeks end**; learning badges | Investing is a habit of learning, not one lucky bet | Run history, Brier score |

### Signature interactions

| Interaction | Why it matters |
|---|---|
| **Live agent desk** (avatars + tool calls streaming) | The "wow" moment; shows multi-agent research visibly |
| **Hover any claim → source passage pops up** with the exact highlighted quote | Citation accuracy made tangible |
| **Probability icon array** (100 dots) | Research on risk communication shows frequencies are understood better than percentages |
| **Shock button** → road shows a storm; the forecast animates from old to new with a "why it changed" diff | The live Market Shock judging moment |
| **Blocked-input stamp** ("REJECTED: hidden instruction") with the offending text highlighted | Makes manipulation resistance visible to judges |
| **Language toggle + "Read to me"** on every station | Indian-language and voice bonus |
| **"Explain like I'm new"** toggle | Swaps finance jargon for everyday words + glossary tooltips |

### Judge mode

A **Judge Mode** switch in the header skips the learning stations and opens a control room: feed input, live desk, before/after diff, blocked inputs, portfolio and stress, KG impact, and cost per run. Judges get everything in 60 seconds, while learners get the full road.

### Visual language

| Element | Choice |
|---|---|
| Mood | Calm, trustworthy, premium: deep navy/charcoal, soft gradients, generous whitespace (fits the event's dark aesthetic) |
| Colour meaning | Green/red **only** for up/down data, never "buy/sell" pressure. Amber = caution, violet = learning |
| Motion | `framer-motion` for road progress, tug-of-war, storm; respects `prefers-reduced-motion` |
| Charts | Recharts (lines, bars), custom SVG (icon array, gauges), `react-force-graph` (KG) |
| Illustration | Simple flat road + milestone icons (SVG / Lottie) |
| Accessibility | WCAG AA contrast, keyboard navigation, text alternatives for every chart |
| Always visible | "Education, not investment advice · Paper trades only" footer |

### Curated content (hand-picked, not generated live)

- **Time Machine presets**: 2008 crash, 2015, 2020 COVID, 2022 rate hikes.
- **Real or Rumour?** deck: 10 curated headlines (real filings vs fabricated forwards), with explanations.
- **Glossary**: ~40 terms (P/E, drawdown, diversification, repo rate, …) in EN / हिन्दी / தமிழ்.
- **Demo universe**: 15–20 NIFTY 50 stocks chosen to cover rate-sensitive (banks, NBFC, realty), defensive (FMCG, pharma) and global (IT) sectors, so shocks show different effects.

## React UI pages (screen map)

| Page | Contents |
|---|---|
| The Road (home) | Station map, progress, Judge Mode switch |
| Dashboard | Universe table with probability, direction, regime badge; portfolio summary; total LLM cost |
| Research view | Probability gauge, thesis, "why" bullets with **hover-to-see passage** citations, debate transcript tabs, "hallucinations caught" |
| Feed & Shock | Add-item form, live SSE progress stepper, accepted / quarantined / blocked lists, **before/after diff** |
| Portfolio & Risk | Weights pie, sector bars vs caps, VaR/CVaR, stress-test table, drawdown chart |
| Knowledge Graph | Interactive force graph; click a node to see its facts with citations; shock propagation highlighted |
| Agent trace | Which agent called which tool, with inputs and outputs (transparency + debugging) |
| Model card | Reliability diagram, Brier vs baseline, features, data sources, disclosures |
| Global | Language toggle (EN / हिन्दी / தமிழ்), speak button, disclosure banner |

## LLM setup: OpenRouter on a $5 budget

```python
# backend/app/graph/llm.py
import os
from langchain_openai import ChatOpenAI

def get_llm(tier: str = "fast"):
    model = os.environ["MODEL_STRONG"] if tier == "strong" else os.environ["MODEL_FAST"]
    return ChatOpenAI(
        model=model,
        base_url="https://openrouter.ai/api/v1",
        api_key=os.environ["OPENROUTER_API_KEY"],
        temperature=0.2,
        max_tokens=800,
    )
```

```env
# backend/.env  (never commit; add to .gitignore)
OPENROUTER_API_KEY=sk-or-...
MODEL_FAST=<cheap model id from openrouter.ai/models>
MODEL_STRONG=<stronger model id for the Judge>
```

| Cost rule | Why |
|---|---|
| ML, retrieval, verification, risk and TTS all run locally or in the browser | Free |
| Cheap model for Bull, Bear, Skeptic and Explainer; strong model only for the Judge | The Judge is the key call |
| Agents get the top ~8 reranked passages only | Input tokens dominate cost |
| `max_tokens` caps, 2 debate rounds | Bounded cost per run |
| Cache by `(ticker, evidence-hash)` | Re-runs without new evidence are free |
| Pre-compute demo stocks; live re-runs only on judge feed items | Small demo-day spend |
| Cost log per run shown in UI | Engineering score |
| Credit limit set on the OpenRouter key | Prevents a runaway loop from draining the $5 |

## Folder layout

```
INVEST/
  backend/
    app/
      main.py                 # FastAPI app, CORS, routers
      api/                    # analyze, runs, feed, portfolio, forecast, cost
      graph/
        state.py  build.py  llm.py
        nodes/                # ingest, guard, debate, judge, verifier, risk, explainer
      agents/                 # supervisor, analysts, fact_checker, bull/bear/skeptic, judge, risk, explainer (prompts + tool lists)
      tools/                  # data_tools, ml_tools, knowledge_tools, risk_tools (@tool functions)
      kg/
        schema.py  build.py  extract_triples.py  algorithms.py (PageRank, Louvain, ego-graph)
      ml/
        features.py  forecaster.py  calibration.py  regime_hmm.py
        sentiment_finbert.py  injection.py  hype.py  nli.py
      retrieval/              # chunker, bm25, dense, rrf, rerank
      risk/                   # covariance, black_litterman, optimizer, stress
      data/                   # yfinance, rss, nse, universe.py
      db.py
    models/                   # trained LightGBM + calibrator (joblib)
    tests/shocks/             # rate-hike, fake-fraud, poisoned-doc fixtures
    requirements.txt  Dockerfile  .env.example
  frontend/
    src/
      pages/  components/  api/  i18n/
    package.json  vite.config.ts
  README.md                   # data sources, models, AI assistants, disclosures, credits
```

## Build order (starts 9 Dec, 6:00 PM)

```mermaid
gantt
    title Build timeline
    dateFormat YYYY-MM-DD HH:mm
    axisFormat %d %b %H:%M
    section 9 Dec
    FastAPI + React skeleton, ingest, tools, stub graph :a1, 2026-12-09 18:00, 2h
    Agents + retrieval + debate + judge + citations     :a2, after a1, 150m
    Hack2Skill Round 1                             :milestone, m1, 2026-12-09 23:00, 0m
    section 10 Dec
    LightGBM + calibration + HMM + FinBERT         :b1, 2026-12-10 07:00, 3h
    KG build + PageRank shock propagation          :b2, after b1, 2h
    Guard (injection, NLI verify, MinHash)         :b3, after b2, 2h
    Risk (BL, CVaR, stress) + explainer + i18n + KG view :b4, after b3, 3h
    Deploy, README, screenshots, video             :b4, 2026-12-10 18:00, 3h
    Devfolio final                                 :milestone, m2, 2026-12-10 22:00, 0m
```

**Fallback rule:** if time runs short, ship the simple version of each step first (HRP instead of BL+CVaR, regex + classifier without NLI) and upgrade afterwards. A working end-to-end pipeline beats a half-built perfect one.

## Lessons from the reference repos (studied 9 Dec, 7:20 PM)

Both repos have become mature products: TradingAgents is now a TypeScript CLI and ai-hedge-fund is a Python paper-trading engine. We match their engineering level with our own implementation:

| Their pattern | Our version |
|---|---|
| **Every figure carries its source**, followed by a numbered source list (TradingAgents) | Every claim and every number in the UI has a `[n]` marker that opens the passage; a source list sits under each report |
| **Context budget**: old tool results are cut to an evidence-id pointer, still retrievable by id (TradingAgents `budget.ts`) | Agents' old tool outputs shrink to `doc_id` pointers; `retrieve_passages(doc_id)` fetches them again. Saves OpenRouter $ |
| **Typed LLM contract**: a direction *choice* + a strength *score on a fixed rubric*; invalid output → the agent **abstains**, never crashes; contract version in the cache key (ai-hedge-fund `contract.py`) | Pydantic schemas for every agent output; a 5-level evidence-strength rubric; validation failure → abstain + log; `CONTRACT_VERSION` in the cache key |
| **Conviction ≠ probability** (ai-hedge-fund) | Agents report *evidence strength*; the **probability** comes only from the calibrated ML model + bounded Judge shift |
| **Hash-chained, append-only ledger**; state rebuilt by replay; edits break the chain (ai-hedge-fund `ledger.py`) | Paper portfolio + every forecast are written to a **hash-chained ledger**, so the track record is tamper-evident. The Report Card station shows "chain verified ✓" |
| **Kill switch + approval step** before a trade | "Halt" switch in Judge Mode; the Risk Manager shows the exact paper trade for approval before applying it |
| **Backtest vs benchmark** equity curve | Walk-forward backtest of the strategy vs NIFTY, shown on the Model card |
| **Transaction cost model** | Indian costs on paper trades: brokerage, STT, GST, stamp duty (approximate) |

## Rule check on reusing GitHub repos

All code must be written during the hackathon; libraries, public APIs and pretrained models are allowed. So we `pip install` and `npm install` libraries, use Hugging Face models as they are, and study the repos below for ideas. We don't copy or fork app code.

| Reference | Used for |
|---|---|
| TauricResearch/TradingAgents (+ paper, 2024) | Bull/bear debate + judge + risk team pattern in LangGraph |
| virattt/ai-hedge-fund | Analyst agents → portfolio manager pattern |
| López de Prado, *Advances in Financial Machine Learning* | Purged walk-forward CV, HRP |
| Du et al., "Improving Factuality via Multiagent Debate" (2023) | Debate design |
| Microsoft "Spotlighting" (2024), Willison's dual-LLM pattern | Injection defence |
| PyPortfolioOpt docs | Black-Litterman, CVaR, Ledoit-Wolf |
| HF: `ProsusAI/finbert`, `protectai/deberta-v3-base-prompt-injection-v2`, `cross-encoder/nli-deberta-v3-small`, `BAAI/bge-small-en-v1.5` | Pretrained models |

## Open decisions

- [x] LLM provider: **OpenRouter, $5 credit**
- [x] UI: **React**; API: **FastAPI**
- [x] Tool-calling LLM agents + supervisor; Knowledge Graph (NetworkX)
- [ ] Exact OpenRouter model IDs for `MODEL_FAST` / `MODEL_STRONG`
- [ ] Stock universe (suggest 15–20 NIFTY 50 stocks across 6+ sectors)
- [ ] Team size and who owns frontend / backend / ML
