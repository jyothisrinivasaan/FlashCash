# FlashCash: Architecture

> Research and education. Paper trading only. Forecasts are probabilities, not promises.

Design rule: **code computes the numbers, LLM agents write the reasoning, deterministic verifiers check both.**
The LLM never produces a price, ratio or probability on its own. It may shift the ML probability by at most ±0.4 log-odds, with a stated reason.

## 1. System context

```mermaid
flowchart LR
    UI["React + Vite UI<br/>chat · live debate · memo · Judge Mode"] <-->|"REST + SSE"| API["FastAPI<br/>backend/app/main.py + app/api/ routers"]
    API --> G["LangGraph desk<br/>graph/pipeline.py"]
    G --> ML["Local ML<br/>LightGBM · FinBERT · DeBERTa"]
    G --> LLM["LLM agents<br/>llm.py (typed JSON, cache, cost log)"]
    G --> KG["Knowledge graph (NetworkX)"]
    G --> RISK["Risk manager<br/>risk/portfolio.py"]
    DATA["Market data · filings · news"] --> G
    FEED["Judge feed item"] --> G
    DB[("SQLite: llm_cache · llm_cost · runs · feed")]
    G <--> DB
```

## 2. The desk pipeline (LangGraph)

`ingest → guard → research → debate → judge → verify_citations → explain`

```mermaid
flowchart TB
    I["ingest<br/>filings · news · RBI · 80-metric fact cards · judge feed items"]
    GU["guard<br/>5 layers, see section 3"]
    R["research<br/>LightGBM forecast · FinBERT sentiment · 4 analysts in parallel"]
    D["debate<br/>Bull / Bear / Skeptic, 2 rounds, round 2 must rebut"]
    J["judge<br/>thesis + bounded logit shift"]
    V["verify_citations<br/>quote exists · numbers match · passage exists"]
    E["explain<br/>plain language · glossary · EN / हिन्दी / தமிழ்"]
    I --> GU --> R --> D --> J --> V --> E
    GU -. "blocked / quarantined items never reach agents" .-> R
    V -. "failed claims removed and shown as 'hallucinations caught'" .-> E
```

| Node | Responsibility | Code |
|---|---|---|
| ingest | Collect NSE filings, company news, RBI releases, computed metric cards, judge feed items | `backend/app/graph/pipeline.py`, `backend/app/data/` |
| guard | Sanitise, classify, verify sources, detect coordinated hype | `backend/app/guard/` |
| research | ML probability, sentiment, 4 analysts (fundamental, quant, news, macro) | `backend/app/ml/`, `backend/app/agents/desk.py` |
| debate | Bull / Bear / Skeptic, structured claims with quotes | `backend/app/agents/desk.py` |
| judge | Thesis; final p = sigmoid(logit(p_ml) + clip(shift, ±0.4) + shock adjustment) | `backend/app/graph/pipeline.py` |
| verify_citations | Deterministic check of every cited claim | `backend/app/guard/verify.py` |
| explain | First-time-investor explanation, multilingual | `backend/app/agents/desk.py` |

## 3. Manipulation resistance (5 layers)

```mermaid
flowchart LR
    A["Incoming item"] --> L1["1 Sanitise<br/>HTML comments · hidden CSS ·<br/>zero-width / Unicode-tag chars"]
    L1 --> L2["2 Rules + DeBERTa<br/>injection classifier"]
    L2 -->|flagged| B["BLOCKED<br/>never reaches an agent"]
    L2 -->|clean| L3["3 Source tier<br/>1 official · 2 major outlet · 3 unverified"]
    L3 --> L4["4 Corroboration<br/>material claim needs official filing<br/>or 2 independent outlets"]
    L4 -->|fails| Q["QUARANTINED<br/>excluded from forecast, shown with reasons"]
    L4 -->|passes| L5["5 Hype + MinHash duplicate clusters<br/>from 3+ unverified senders"]
    L5 --> OK["ACCEPTED evidence"]
    OK --> SP["Spotlighting: random-tag delimiters,<br/>text declared as data, not instructions"]
```

Agents that read documents have no tools and cannot change the portfolio (dual-LLM isolation). Code: `backend/app/guard/injection.py`, `backend/app/guard/verify.py`.

## 4. Forecast and calibration

- Target: 1 if the stock's 20-trading-day return beats NIFTY 50.
- Model: pooled LightGBM, calibrated on the stock's same-day peer rank (logistic), shrinkage toward the base rate. Walk-forward validation with purge and embargo.
- Reported honestly in the app's model card: the skill is in ranking stocks against each other (same-day rank correlation +0.042; the top fifth beat NIFTY 53% of the time and returned +0.80% over 20 days, against 50% and +0.07% for the bottom fifth). Brier 0.2499 vs 0.2500 for always saying the base rate, so the odds stay near 50% and the app shows the peer rank beside them.
- Code: `backend/app/ml/forecaster.py`, `backend/app/ml/features.py`.

## 5. Risk manager (paper portfolio)

Ledoit-Wolf covariance → Black-Litterman (forecasts as views, confidence from probability) → max-Sharpe / CVaR with ≤20% per stock, ≤35% per sector, 10% cash floor, 15% drawdown limit → VaR / CVaR → stress tests (COVID 2020, 2022 hikes, 2013, +50 bp rate-hike event study). Code: `backend/app/risk/portfolio.py`. There is no broker code anywhere in the repo.

## 6. Live Market Shock flow (judging)

```mermaid
sequenceDiagram
    participant J as Judge
    participant UI
    participant API as POST /api/feed
    participant G as Guard
    participant D as Desk (re-run)
    J->>UI: paste item (rate hike / fraud claim / poisoned doc)
    UI->>API: add to feed
    API->>G: sanitise, classify, verify
    G-->>UI: verified / unverified / rejected + reasons
    G->>D: only accepted items continue
    D-->>UI: forecast before → after, with reason (SSE stream)
```

Tests: `backend/tests/test_market_shocks.py` (real, fake, poisoned).

## 7. LLM provider and cost

`backend/app/llm.py` is the single place that calls a model. Every call has a Pydantic schema, one repair retry, then abstain (no crash). Responses are cached on disk keyed by model + schema + prompt, and tokens and cost are logged per run (`GET /api/cost`).

Provider order: OpenRouter (key set) → local Claude Code CLI → offline stand-ins. Any OpenAI-compatible endpoint (OpenRouter, DeepSeek) can be used by changing the base URL, model names and key in `backend/.env`.

## 7b. Other components

```mermaid
flowchart LR
    CHAT["Chat router<br/>agents/chat.py"] -->|analyze| PIPE["Desk pipeline"]
    CHAT -->|feed| GUARD["Guard + re-run"]
    CHAT -->|ask| COP["Graph-RAG copilot"]
    CHAT -->|portfolio| RISK["Risk manager"]
    CHAT -->|impact| KG["Knowledge graph"]
    CHAT -->|owners| SM["Smart money (NSE filings)"]
    CHAT -->|refuse| GR["Guardrail: no tips / promised returns"]
    WATCH["Autonomous watcher<br/>every 10 min"] --> PIPE
    ME["Metric engine<br/>10 pillars"] --> PIPE
    ME --> COP
    KG --> COP
    UNL["Unlisted-company investigator"] --> GUARD
```

The chat front door routes each message to a desk capability with rules first (fast, free, deterministic) and an LLM fallback. The metric engine feeds both the pipeline and the copilot as citable fact cards. The knowledge graph decides which stocks to re-run after a shock. The watcher re-researches a stock when new filings or news appear. Full list: [FEATURES.md](FEATURES.md).

## 8. Design decisions and trade-offs

| Decision | Why |
|---|---|
| Numbers from code, words from LLM | Removes the main hallucination path |
| Judge shift bounded at ±0.4 log-odds | LLM cannot overrule a calibrated model |
| Abstain instead of guess | A failed agent never fabricates output |
| Block vs quarantine | Injection = blocked outright; unverified claim = kept visible but excluded from the forecast |
| Local ML for guard and sentiment | Zero marginal cost, no data leaves the machine |
| Disk cache + cost log | Cheap repeat runs; judges can see cost per run |
