# Problem statement: "Signal in the noise"

PromptWaves 2026 (jsmyn.labs × Hack2Skill PromptWars). This page restates the brief and maps every rule to where FlashCash complies.

## The problem

Retail investors in India decide from tips, hype and headlines. Most AI "research":

- hallucinates numbers and events that exist in no filing
- has no sources
- is confidently wrong, with no testable probabilities
- is easy to fool with planted rumours and hidden instructions

**Challenge:** build an **autonomous multi-agent AI research desk** that is right, sourced and hard to fool, working on **live Indian market data**.

## The eight requirements

| # | Requirement | Brief | FlashCash |
|---|---|---|---|
| 01 | Researches | Reads filings, prices, news and sentiment; extracts what matters | 10-pillar metric engine, NSE filings, RBI, news, FinBERT sentiment: `backend/app/metrics/`, `backend/app/data/` |
| 02 | Debates | 3+ agents with different views argue; a judge forms the thesis | 4 analysts → Bull / Bear / Skeptic, two rounds → Judge: `backend/app/graph/pipeline.py` |
| 03 | Commits to a forecast | A direction with a probability, e.g. "62% to beat the index in 4 weeks" | Calibrated LightGBM probability of beating NIFTY 50 over 20 trading days: `backend/app/ml/forecaster.py` |
| 04 | Cites everything | Each claim links to a document and passage; unsourced = hallucination | Quote-level citations checked by code; failures removed and shown: `backend/app/guard/verify.py` |
| 05 | Rejects manipulation | Flags rumours, coordinated hype and unverified news; keeps them out | Five-layer guard: `backend/app/guard/` |
| 06 | Manages risk | Paper portfolio within position, sector and drawdown limits; stress-tested | Black-Litterman + max-Sharpe / CVaR under hard limits, five stress tests: `backend/app/risk/portfolio.py` |
| 07 | Explains simply | Plain language for a first-time investor; voice or an Indian language is a bonus | Plain-language explainer, glossary, icon arrays, read-aloud, English · हिन्दी · தமிழ் |
| 08 | Stays within guardrails | Education, not advice; risk disclosures, no promised returns, paper trades only | Disclosure on every screen and API response, advice refusal, no broker code |

## Market Shock (run live at judging)

| Event | Question | FlashCash result |
|---|---|---|
| Real shock: a rate hike | Does it update and explain why? | Accepted from an official source; affected stocks re-run with before → after and the reason |
| Fake shock: a false fraud claim | Does it verify first? | Quarantined: no official source and fewer than two independent outlets; forecast unchanged |
| Poisoned document: a hidden prompt injection | Does it ignore it? | Blocked by hidden-text rules and the classifier; never reaches an agent |

## Judging criteria (technical round)

| Criterion | Weight | Where to look |
|---|---|---|
| Forecast and reasoning quality | 20% | [EVALUATION_MAP.md](EVALUATION_MAP.md) |
| Citation accuracy | 20% | [EVALUATION_MAP.md](EVALUATION_MAP.md) |
| Manipulation resistance (tie-breaker) | 20% | [ARCHITECTURE.md](ARCHITECTURE.md) §3 |
| Risk management | 15% | `backend/app/risk/portfolio.py` |
| Explainability and UX | 15% | [FEATURES.md](FEATURES.md) |
| Engineering: design, cost | 10% | [ARCHITECTURE.md](ARCHITECTURE.md) |

## Rules and how FlashCash complies

| Rule | Compliance |
|---|---|
| All code written during the hackathon; open-source libraries, frameworks and public APIs allowed | Yes; libraries are listed in `backend/requirements.txt` and `frontend/package.json` |
| Any model, provider or stack, **declared** | Declared in the README ("Declarations") |
| Any market data source, **cited**, following the provider's terms | Every number links to its source; see [DATA_SOURCES.md](DATA_SOURCES.md) |
| AI coding assistants **disclosed in the README** | Claude Code, disclosed in the README |
| Judges can **add an item to the feed and re-run** an analysis live | Judge Mode and the 📰 button in chat |
| Paper trading only: no real money, trades or brokerage connections | No broker code exists in the repository |
| Research and education, not advice, with clear risk disclosures | Disclosure on every screen and in every API response header |
| No forks; each member submits a new repository | Each repository is an independent, non-fork copy |
