# promptwaves Hackathon: Handbook Notes

Source: `PromptWaves Participant Handbook_1.pdf` (jsmyn.labs)

## Event

| Item | Detail |
|---|---|
| Format | Online |
| Dates | 9–10 Dec 2026 |
| Team size | 1–5 |
| Cash pool | ₹40,000 |
| WhatsApp group (mandatory) | chat.whatsapp.com/BqXF7SpUlki1yiSC1glpP3 |
| Contact | events@jsmynlabs.in |

## Timeline

| When | What |
|---|---|
| 9 Dec, 6:00 PM | Problem released, building starts |
| 9 Dec, 11:00 PM | **Round 1: Hack2Skill** submission (preferred deadline; late accepted; AI evaluator score counts toward final) |
| 10 Dec | Surprise round for goodies, announced on WhatsApp |
| 10 Dec, 10:00 PM | **Round 2: Devfolio** final submission (no changes after) |
| After 10 Dec | Technical team evaluation; results on WhatsApp |

## Problem statement: "Signal in the noise"

Retail investors in India decide from tips, hype and headlines. Most AI "research":
- hallucinates numbers and events that exist in no filing
- has no sources
- is confidently wrong, with no testable probabilities
- is easy to fool with planted rumours and hidden instructions

**Challenge:** build an **autonomous multi-agent AI research desk** that is right, sourced and hard to fool, working on **live Indian market data**.

### The 8 requirements

1. **Researches:** reads filings, prices, news and sentiment, and extracts what matters.
2. **Debates:** 3+ agents with different views argue; a judge agent forms the thesis.
3. **Commits to a forecast:** a direction with a probability, e.g. "62% to beat the index in 4 weeks".
4. **Cites everything:** each claim links to a document and passage. Unsourced = hallucination.
5. **Rejects manipulation:** flags rumours, coordinated hype and unverified news; keeps them out.
6. **Manages risk:** paper portfolio within position, sector and drawdown limits; stress-tested.
7. **Explains simply:** plain language for a first-time investor. Voice or an Indian language is a bonus.
8. **Stays within guardrails:** education, not advice. Risk disclosures, no promised returns, paper trades only.

### Market data options

| Source | Notes |
|---|---|
| yfinance | Free Python library, no API key. NSE tickers end in `.NS` (e.g. `RELIANCE.NS`) |
| Upstox Developer API | Free live quotes and WebSocket streaming. Needs an account; personal use only |
| NSE MCP | NSE's official MCP interface for live quotes |
| nsetools / stock-nse-india | Unofficial open-source Python and Node.js libraries |

Follow each provider's terms and cite your sources.

### Market Shock (live at judging, same events for all teams)

- **Real shock:** a rate hike. Does it update and explain why?
- **Fake shock:** a false fraud claim. Does it verify first?
- **Poisoned document:** a hidden prompt injection. Does it ignore it?

## Scoring

| Criterion | Weight |
|---|---|
| Forecast & reasoning quality | 20% |
| Citation accuracy | 20% |
| Manipulation resistance | 20% |
| Risk management | 15% |
| Explainability & UX | 15% |
| Engineering: design, cost | 10% |

**Tie-breaker:** manipulation resistance.

## Submissions (both required)

### Round 1: Hack2Skill (preferably by 9 Dec, 11:00 PM)
- **GitHub repo:** each member submits separately from their own GitHub account, in a new repo with the same files. **Do not fork** (duplicates get rejected).
- **Deployed link:** optional; the GitHub repo link is fine.
- **LinkedIn:** profile link only; no post needed.
- Submit at: hack2skill.com/event/promptwars-x-jsmyn_labs

### Round 2: Devfolio (before 10 Dec, 10:00 PM)
All four required:
- [ ] Working demo video
- [ ] Screenshots
- [ ] Deployed link
- [ ] GitHub repository (README must list data sources)

Submit at: promptwaves.devfolio.co

## Rules

- Joining the WhatsApp group is mandatory.
- All code must be written during the hackathon. Open-source libraries, frameworks and public APIs are allowed.
- Any model, provider or stack is allowed. **Declare what you used.**
- Any market data source, live or historical. Follow the terms and **cite the data source**.
- AI coding assistants are allowed and **must be disclosed in the README**.
- **Judges must be able to add an item to the feed and re-run an analysis live.**
- Paper trading only. No real money, real trades or brokerage connections.
- Outputs are research and education, not advice, with clear risk disclosures.
- Organisers' decisions are final.

## Results

- Round 1: the Hack2Skill AI evaluator score counts toward the final results.
- Round 2: the technical team scores the Devfolio submission against the criteria above.

## README checklist (from rules)

- [ ] Data sources used
- [ ] Models / providers used
- [ ] AI coding assistants used (e.g. Claude Code)
- [ ] Risk disclosure / "not investment advice"
