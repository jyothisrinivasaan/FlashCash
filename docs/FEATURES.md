# FlashCash: complete feature list

Every feature below exists in this repository. Code paths are given so each claim can be checked.
Research and education. Paper trading only.

## A. The research desk (handbook requirements 01 to 08)

| Feature | What it does | Code |
|---|---|---|
| 12-agent desk | 4 analysts (fundamental, quant, news, macro), Bull / Bear / Skeptic debate in 2 rounds, Judge, Explainer, plus supporting agents | `backend/app/agents/desk.py`, `backend/app/graph/pipeline.py` |
| Live streamed analysis | Every step (ingest, guard, ML, debate turns, judge) streams to the UI over SSE | `GET /api/runs/{id}/stream`, `frontend/src/components/chat/LiveAnalysis.tsx`, `ResearchTheatre.tsx` |
| Calibrated forecast | Pooled LightGBM, peer-rank calibration, purged walk-forward validation, shrinkage toward 50%, per-prediction feature contributions | `backend/app/ml/forecaster.py`, `features.py` |
| Bounded LLM judgement | Final probability = ML probability shifted by at most ±0.4 log-odds, with a stated reason | `pipeline.py` (`judge`), `config.py` |
| Metric engine | Dozens of research-backed parameters per stock across 10 pillars (growth, quality, safety, valuation, momentum and risk, smart money, expectations, news, macro, governance). Piotroski, Altman Z, Beneish M included. Numbers come only from code | `backend/app/metrics/engine.py`, [METRICS.md](METRICS.md) |
| Evidence retrieval | Passages with stable ids; BM25 search that mixes code-computed fact cards with filings and news, so every agent sees numbers and context | `backend/app/retrieval/store.py` |
| Citation verifier | Quote must exist in the cited passage, numbers must match; failures removed and listed as "hallucinations caught" | `backend/app/guard/verify.py`, `pipeline.py` (`verify_citations`) |
| Typed agent contracts | Every agent returns a validated schema; invalid output gets one repair retry, then the agent abstains | `backend/app/schemas.py`, `backend/app/llm.py` |
| Offline agents | With no LLM available, extractive agents produce the same contracts from verbatim evidence, so the pipeline always completes | `backend/app/agents/desk.py` |
| Plain-language explainer | First-time-investor explanation with glossary, icon array (100 dots), evidence compass, factor radar | `frontend/src/components/IconArray.tsx`, `Compass.tsx`, `FactorRadar.tsx` |
| Languages and voice | Language switcher (English, Hindi, Tamil) for the Investing Road, key labels and the AI analysis summary; browser voice read-aloud | `frontend/src/i18n.ts` |
| Guardrails | Refuses tips and promised returns with a constructive alternative; disclosure on every screen and API response; no broker code | `backend/app/agents/chat.py`, `config.py` (`DISCLOSURE`) |

## B. Manipulation resistance (the tie-breaker)

| Layer | Behaviour | Code |
|---|---|---|
| 1. Sanitise | Strips HTML comments, hidden CSS text, scripts, zero-width and Unicode-tag characters; hidden text is scanned separately and flagged | `backend/app/guard/injection.py` |
| 2. Rules and classifier | Regex rules (override, role hijack, fake role tags, output steering, concealment, exfiltration, a Hindi pattern) plus the DeBERTa prompt-injection classifier | `injection.py` |
| 3. Source tiers | Tier 1 official (NSE, BSE, RBI, SEBI), tier 2 major outlets, tier 3 unverified | `backend/app/data/documents.py` |
| 4. Corroboration | A material claim (fraud, raid, default, rate change, takeover...) needs an official source or 2 independent major outlets, else it is quarantined | `backend/app/guard/verify.py` |
| 5. Hype and coordination | Hype-language filter; MinHash near-duplicate clusters from 3+ unverified senders | `verify.py`, `pipeline.py` |
| Spotlighting and isolation | Untrusted text wrapped in random-tag delimiters and declared as data; agents that read documents have no tools | `injection.py`, `desk.py` |
| Provenance cross-check | A feed item claiming to be "official" with a non-official URL is downgraded | `pipeline.py`, `runtime.py` |

Offline tests: `backend/tests/test_guard_offline.py`. Live Market Shock tests: `backend/tests/test_market_shocks.py`.

## C. Risk management

| Feature | Code |
|---|---|
| Ledoit-Wolf covariance, Black-Litterman with forecasts as views, max-Sharpe / CVaR, HRP fallback | `backend/app/risk/portfolio.py` |
| Limits: 20% per stock, 35% per sector, 10% cash floor, 15% drawdown limit; the user's risk profile can only tighten them | `backend/app/config.py`, `portfolio.py` |
| VaR, CVaR, beta, max drawdown | `portfolio.py` (`risk_metrics`) |
| Stress tests: 2020 crash, 2022 hiking cycle, 2013, and a rate-hike shock from an event study over real RBI hike dates | `portfolio.py` (`stress_tests`, `rate_hike_sensitivity`) |
| Crash simulator and Road Ahead 4-week probability fan (5,000 bootstrap paths, fat tails) | `GET /api/crash-sim`, `backend/app/metrics/road.py` |
| Money plan: salary, expenses and savings in; emergency fund first, then a stocks / safer split by risk profile | `frontend/src/components/portfolio/MoneyPlan.tsx` |
| Holdings view: sector breakdown, rupees one-time and per month, approximate shares | `frontend/src/components/portfolio/Holdings.tsx` |
| Delivery-trade cost estimates in the portfolio page | `frontend/src/pages/Portfolio.tsx` |

## D. Judge Mode and live re-runs

- Paste news, a URL or a file into the feed (chat or Judge page); it passes through the guard and affected stocks re-run live. The UI shows verified / unverified / rejected and the forecast before and after, with the reason. `POST /api/feed`, `frontend/src/pages/Judge.tsx`.
- Shock propagation through the knowledge graph decides which stocks to re-run. `GET /api/kg/impact`.

## E. Knowledge graph

NetworkX graph of companies, sectors, indices, macro factors, investors, insiders, business groups and events. Edges carry provenance. PageRank, Louvain communities, shortest exposure paths, ego subgraphs and personalised-PageRank shock propagation; fuzzy entity linking canonicalises investor names. `backend/app/kg/graph.py`, `GET /api/kg*`, `frontend/src/pages/Graph.tsx`.

## F. Autonomy and breadth

| Feature | Code |
|---|---|
| Autonomous watcher: every 10 minutes checks NSE filings and news for covered stocks and re-researches on new evidence, posting desk updates | `backend/app/graph/watcher.py`, `GET /api/updates` |
| Chat front door: routes a message to analyse, feed, ask, portfolio, compare, impact, owners or refuse | `backend/app/agents/chat.py` |
| Graph-RAG "Ask the Desk" copilot with numbered citations and a safety validator | `backend/app/agents/copilot.py` |
| News check for a pasted item: asks where it came from, screens it in about a second, and answers unverified items at once without moving any forecast | `backend/app/agents/chat.py` (`_news_item`, `_quick_guard`) |
| News Fact-Checker agent: targeted search for the claim, then a cited verdict (supported, contradicted, unverified, opinion) | `backend/app/agents/factcheck.py` |
| Claim check: numbers in a news item compared with the company's filed financials, claim by claim | `backend/app/agents/claims.py` |
| Rumour check: red-flag phrases quoted and explained, listing proof, corroboration search and a verdict | `backend/app/agents/rumour.py`, `frontend/src/components/chat/RumourCheck.tsx` |
| Audit trail ("How we know this"): every search and check on an item, with links to retrace it | `frontend/src/components/chat/AuditTrail.tsx` |
| Peer rank: which fifth of its peers the model puts a stock in, and how that fifth has performed out of sample | `backend/app/ml/forecaster.py`, `frontend/src/components/PeerRankBar.tsx` |
| Official company logos (Wikimedia by ISIN, then the company's own site icon) | `backend/app/data/logos.py`, `frontend/src/components/CompanyLogo.tsx` |
| Unlisted-company investigation: proves listing status from NSE's official list, then verifies news and gives a risk-level verdict | `backend/app/graph/unlisted.py`, `backend/app/data/listing.py` |
| Company story ("meet the company") with sourced facts | `backend/app/metrics/company.py` |
| Discovery screens (quality, value, momentum, safety, growth, smart money, new listings), evidence-based, never tips | `backend/app/agents/screen.py` |
| Institutional-style research memo for a run | `backend/app/agents/memo.py` |
| Smart-money view from NSE filings (shareholding, insider trades, SAST, pledges, bulk deals, FII / DII) | `backend/app/data/nse_extra.py`, `GET /api/smart-money/{symbol}` |
| Macro "weather map" dashboard | `backend/app/metrics/macro.py` |

## G. Learning experience for first-time investors

Investing Road tour, Time Machine (₹ grown in NIFTY vs gold vs fixed deposit), Know Yourself risk quiz, Noise Filter game (fictional companies, so no claims about real firms), Debate Arena, Report Card. `frontend/src/pages/`.

## H. Engineering and cost

- Single LLM gateway with disk cache keyed by model, schema and prompt; token and cost log per run (`GET /api/cost`). `backend/app/llm.py`.
- Provider fallback: OpenRouter, then local Claude Code CLI, then offline agents.
- Cached data fetches with TTL, so the demo survives source outages. `backend/app/data/cache.py`.
- Locked requirements, one-command setup and start scripts, CI on every push.
