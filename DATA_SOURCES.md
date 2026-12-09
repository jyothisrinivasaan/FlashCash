# Data Sources: analysis (tested 9 Dec 2026, 7:10 PM)

All sources were probed live from the dev machine.

| Source | Data | Status | Use | Credibility tier |
|---|---|---|---|---|
| **yfinance** (`RELIANCE.NS`, `^NSEI`) | Daily OHLCV history, company info, sector | _see test below_ | Prices, features, ML training, stress replays, Time Machine | Market data |
| **NSE corporate announcements** `nseindia.com/api/corporate-announcements` | Official company filings and announcements (JSON, PDF links) | ✅ 200 (needs a homepage cookie first) | Filings evidence; **tier-1 verification** of claims | **Tier 1 (official)** |
| NSE quote API | Live quote | ❌ 403 | Not used; yfinance instead | — |
| **RBI press releases RSS** | Policy rate decisions, circulars | ✅ 200 | Macro events; verifies the **rate-hike shock** | **Tier 1 (official)** |
| **Google News RSS** (per-company query, `hl=en-IN`) | Aggregated news headlines + links | ✅ 200 | Per-ticker news flow | Tier 2 (depends on outlet) |
| **Economic Times markets RSS** | Market news | ✅ 200 | News + sentiment | Tier 2 |
| **Moneycontrol business RSS** | Business news | ✅ 200 | News + sentiment | Tier 2 |
| **Livemint markets RSS** | Market news | ✅ 200 | News + sentiment | Tier 2 |
| Business Standard RSS | Market news | ❌ 403 (blocks bots) | Skip | — |
| BSE announcements API | Filings | ❌ 403 (blocks bots) | Skip; NSE covers it | — |
| **Judge feed** (UI input) | Any text / URL / file | n/a | Market Shock items | Tier 3 until verified |

## Decisions

1. **Prices and history: yfinance.** It needs no key and has deep history for ML training and crash replays.
2. **Official truth: NSE announcements + RBI RSS.** These are the only tier-1 sources, so the Fact-Checker verifies every material claim against them.
3. **News: Google News RSS per ticker + ET / Moneycontrol / Livemint RSS.** RSS only gives a headline and summary, which is enough for sentiment and citations. Full-article fetch is optional and may hit paywalls.
4. **Caching:** every fetch is cached to SQLite with a timestamp. NSE rate-limits, and the demo must work even if a source goes down. A pre-fetched snapshot of the demo universe gets committed as a fallback.
5. **Macro:** RBI repo rate from RBI releases; 10-year G-sec yield trend via yfinance if available, else a curated series.

## Terms

- yfinance is for personal and research use of Yahoo data; credited in the README.
- NSE / RBI public pages are polled politely: cached, with a few requests per minute and a browser user agent.
- Upstox is not used, which avoids its personal-use restriction.
