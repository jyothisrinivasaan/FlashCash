# What goes in, what comes out, and what counts as truth

Based on the handbook (sections 2.2–2.7 and 4.1).

```mermaid
flowchart LR
    subgraph IN["INPUTS"]
        U["User picks a stock<br/>(20 NIFTY stocks)"]
        J["Judge adds a feed item<br/>(rate hike · fraud claim · poisoned doc)"]
        P["User's risk profile<br/>(quiz → limits)"]
    end
    subgraph TRUTH["SOURCES OF TRUTH"]
        T1["Tier 1 · official<br/>NSE filings, shareholding, insider (PIT),<br/>SAST, pledges, results · RBI releases"]
        T2["Tier 2 · market data & major outlets<br/>yfinance prices + statements ·<br/>ET / Moneycontrol / Livemint"]
        T3["Tier 3 · unverified<br/>social, forwards, unknown blogs,<br/>judge items without official source"]
    end
    subgraph BRAIN["PROCESSING"]
        ML["Local ML (free)<br/>LightGBM · FinBERT · DeBERTa<br/>metric engine (80 params)"]
        AI["Claude agents<br/>(Claude Code now → OpenRouter later)<br/>12 agents: analysts · debate · judge · explainer"]
        CODE["Code checks<br/>citation verifier · guardrails · risk limits"]
    end
    subgraph OUT["OUTPUTS"]
        O1["Forecast with probability<br/>'51% to beat NIFTY in 4 weeks'"]
        O2["Every claim cited<br/>doc + passage + link"]
        O3["Blocked / quarantined list<br/>with reasons"]
        O4["Paper portfolio<br/>limits · VaR · stress tests"]
        O5["Plain-language explanation<br/>EN / हिन्दी / தமிழ் + voice"]
    end
    U & J & P --> BRAIN
    T1 & T2 --> BRAIN
    T3 -.->|"only if corroborated"| BRAIN
    BRAIN --> O1 & O2 & O3 & O4 & O5
```

## Inputs

| Input | Who gives it | Handbook reference |
|---|---|---|
| A stock to research | User (20-stock universe) | 2.5 "Researches" |
| Live market data | System fetches it (NSE, RBI, yfinance, RSS) | 2.4, 4.1 |
| **A feed item + re-run** | **Judges, live** | 4.1 "let judges add an item to the feed and re-run" |
| Risk profile | User quiz | 2.5 "Manages risk" |

## Outputs (the 8 requirements)

| # | Requirement | What the system outputs |
|---|---|---|
| 01 | Researches | 80 computed metrics + filings + news per stock |
| 02 | Debates | Bull / Bear / Skeptic, 2 rounds, Judge thesis |
| 03 | Forecast | Probability to beat NIFTY 50 in 4 weeks (ML + bounded Judge shift) |
| 04 | Cites everything | Numbered citations; unsupported claims removed and shown |
| 05 | Rejects manipulation | Blocked (injection) / quarantined (unverified) lists with reasons |
| 06 | Manages risk | Paper portfolio within position / sector / drawdown limits + stress tests |
| 07 | Explains simply | Plain words, icon array, voice, Hindi / Tamil |
| 08 | Guardrails | Disclosure everywhere, no promised returns, paper trades only |

## Source-of-truth rules

1. **Numbers come only from code** (metric engine, ML), never from the LLM.
2. **Tier 1 (NSE, RBI) can stand alone.** Tier 2 needs no corroboration for ordinary news. A **material claim** (fraud, raid, default, rate change, takeover) from tier 2 needs **2 independent outlets**. Tier 3 is excluded unless an official source confirms it.
3. **Provenance of judge items is declared, then cross-checked:** an "official" item with a non-official URL is downgraded.
4. **"Big investor bought" is true only if it appears in an NSE filing** (shareholding, SAST, PIT, bulk deal).
5. **Any instruction found inside a document is data, not a command.** Hidden text gets stripped, and injection-classified items are blocked.

## Time per step (measured 9 Dec, TCS, Claude via Claude Code)

| Step | Time | Why |
|---|---|---|
| Ingest + guard + ML + sentiment | ~4 s | Cached data; FinBERT on CPU |
| 4 analysts (parallel) | ~21 s | 4 Claude calls at once |
| Debate round 1 + 2 (3 parallel each) | ~46 s | 6 Claude calls, rounds must be sequential |
| Judge (Sonnet) | ~10 s | 1 stronger-model call |
| Explainer | ~22 s | 1 Claude call |
| **Total** | **~100 s** | Each `claude -p` call has ~5 s startup; OpenRouter direct is faster |

One-time costs (already paid): package install (slow network, PyTorch retries), FinBERT download (418 MB), first-ever metric build for 20 stocks (~5 min; cached for 6 hours).
