# The Evidence Catalog: 120+ parameters behind an investment decision

**Why this exists:** people rarely invest because of one number. They invest because many signals line up: growth, quality, price, who else is buying, the news, the economy. Some of these signals are backed by decades of research; others are traps. This catalog lists every parameter the desk uses, **why it matters (with the research behind it)**, **where the data comes from (verified live on 9 Dec 2026)** and **how the UI shows it visually**.

> The intuition "a well-known investor bought X, so X feels more trustworthy" is a real, researched effect: the **smart-money signal** (pillar 6). It is also the signal manipulators fake most often, so the desk uses it only after the Fact-Checker confirms it in an **official filing**.

## The 10 evidence pillars

```mermaid
mindmap
  root((Is this a<br/>good investment<br/>for me?))
    1 Growth
      Revenue CAGR 3y/5y
      Profit & EPS CAGR
      Quarterly YoY / QoQ
    2 Quality
      ROE · ROCE · margins
      Piotroski F-score
      Cash conversion
    3 Safety
      Debt / equity
      Altman Z · Beneish M
      Promoter pledge
    4 Valuation
      P/E · P/B · EV/EBITDA
      vs own 5y history
      vs sector
    5 Momentum & Risk
      12-1 momentum
      Volatility · beta
      Drawdown · 52w high
    6 Smart Money
      Promoter buying
      FII / DII / MF moves
      Insider trades · bulk deals
      Marquee investors
    7 Expectations
      Analyst ratings & target
      Earnings surprise
      Revisions
    8 News & Attention
      FinBERT sentiment
      News volume · hype
      Credit-rating actions
    9 Macro & Sector
      Repo rate · CPI · yields
      INR · crude · India VIX
      FII flows · sector strength
    10 Governance & Events
      Auditor changes
      SEBI actions · surveillance
      Dividends · buybacks
```

**Sources:** **YF** = yfinance · **NSE** = NSE official API (tier 1) · **RBI** = RBI releases (tier 1) · **NEWS** = Google News / ET / Moneycontrol / Livemint RSS · **CALC** = computed by our code from those. ✅ = verified reachable on 9 Dec 2026.

## 1 · Growth: "Is the business getting bigger?"

| # | Parameter | What it tells a first-time investor | Research backing | Source |
|---|---|---|---|---|
| 1 | **Revenue CAGR 3y** | How fast sales grew per year, smoothed | Sales growth persistence is weak; growth must be judged *with* quality and price (Chan, Karceski & Lakonishok 2003) | YF annual ✅ |
| 2 | **Revenue CAGR 5y** | Longer, more reliable growth picture | same | NSE financial results (162 filings) ✅ |
| 3 | Net profit (PAT) CAGR 3y / 5y | Is profit growing, not just sales? | same | YF / NSE ✅ |
| 4 | EPS CAGR 3y / 5y | Growth *per share*, after dilution | same | YF ✅ |
| 5 | EBITDA CAGR 3y | Operating-business growth before financing | same | YF ✅ |
| 6 | Book-value CAGR 5y | Is shareholder wealth compounding? | Buffett-style compounding heuristic | YF balance sheet (5y) ✅ |
| 7 | Revenue growth YoY (latest quarter) | Recent momentum in sales | Post-earnings drift (Bernard & Thomas 1989) | YF quarterly ✅ |
| 8 | Earnings growth YoY (latest quarter) | Recent momentum in profits | same | YF `earningsQuarterlyGrowth` ✅ |
| 9 | QoQ revenue change | Short-term trend / seasonality | — | YF quarterly ✅ |
| 10 | Growth consistency | Share of years with positive growth | Stable growth is priced higher (quality literature) | CALC |
| 11 | Operating-margin trend 3y | Is growth getting more profitable? | Margin expansion links to future returns via profitability (Fama-French 2015) | CALC |
| 12 | Free-cash-flow CAGR 3y | Cash, not accounting profit, is growing | Cash-based profitability (Ball et al. 2016) | YF cashflow ✅ |

**Visual:** growth staircase (bars per year with the CAGR line drawn through them) + "₹100 of sales in 2021 became ₹X in 2025".

## 2 · Quality: "Is it a good business?"

| # | Parameter | Meaning | Research | Source |
|---|---|---|---|---|
| 13 | **ROE** | Profit per ₹100 of shareholders' money | Profitability factor RMW (Fama & French 2015) | YF ✅ |
| 14 | **ROCE** | Profit per ₹100 of *all* capital (incl. debt) | same | CALC (EBIT / capital employed) |
| 15 | ROA | Profit per ₹100 of assets | same | YF ✅ |
| 16 | Gross margin | Pricing power | **Gross profitability** predicts returns (Novy-Marx 2013) | YF ✅ |
| 17 | Operating margin | Efficiency of operations | QMJ (Asness, Frazzini & Pedersen 2019) | YF ✅ |
| 18 | Net margin | What's left for owners | same | YF ✅ |
| 19 | EBITDA margin | Cash-like operating margin | same | YF ✅ |
| 20 | **Piotroski F-score (0–9)** | 9 yes/no health checks in one number | High F-score beats low among value stocks (Piotroski 2000) | CALC from YF statements |
| 21 | **Cash conversion (CFO / PAT)** | Is profit turning into real cash? | Low accruals outperform (**Sloan 1996**) | YF ✅ |
| 22 | Accruals ratio | Accounting profit not backed by cash | Sloan 1996 | CALC |
| 23 | Asset turnover | Sales per ₹ of assets | DuPont analysis; Piotroski component | CALC |
| 24 | ROE stability (std 5y) | Steady vs lumpy profits | QMJ "safety" | CALC |
| 25 | Capex / sales | Investment intensity | Investment factor CMA (Fama-French 2015) | YF ✅ |
| 26 | Asset growth | Fast asset growth predicts *lower* returns | Cooper, Gulen & Schill 2008 | YF ✅ |
| 27 | R&D / sales (where reported) | Innovation spend | Chan, Lakonishok & Sougiannis 2001 | YF |

**Visual:** quality scorecard: 9 F-score tiles flipping green/red, plus a "profit → cash" waterfall.

## 3 · Safety: "Can it survive bad times?"

| # | Parameter | Meaning | Research | Source |
|---|---|---|---|---|
| 28 | **Debt / equity** | How much it borrows vs owns | Leverage raises distress risk | YF ✅ |
| 29 | Net debt / EBITDA | Years of profit needed to repay debt | Credit-analysis standard | CALC |
| 30 | Interest coverage (EBIT / interest) | Can it pay its interest? | Distress literature | YF ✅ |
| 31 | Current ratio | Short-term bills vs short-term assets | Piotroski component | YF ✅ |
| 32 | **Altman Z-score** | Bankruptcy-risk score | Altman 1968 | CALC |
| 33 | **Beneish M-score** | Likelihood of earnings manipulation | Beneish 1999 | CALC (needs 2y statements) |
| 34 | Cash & equivalents / total assets | Cushion | — | YF ✅ |
| 35 | **Promoter pledge %** | Owners borrowing against their shares: forced selling risk in a fall | Insider pledging increases crash risk (Dou, Masulis & Zein 2019) | NSE pledge data ✅ |
| 36 | Change in pledge (QoQ) | Rising pledge = warning | same | NSE ✅ |
| 37 | Contingent liabilities (annual report) | Hidden obligations | — | NSE annual reports ✅ (PDF) |
| 38 | Credit rating & outlook | Professional view of debt safety | Downgrades → negative returns (Holthausen & Leftwich 1986) | NSE credit ratings ✅ |

**Visual:** safety gauge (Altman zones: safe / grey / distress) + pledge-trend line with a red zone.

## 4 · Valuation: "Am I paying a fair price?"

| # | Parameter | Meaning | Research | Source |
|---|---|---|---|---|
| 39 | **P/E (trailing)** | ₹ paid for ₹1 of yearly profit | Value effect (Basu 1977; Fama & French 1992) | YF ✅ |
| 40 | Forward P/E | Based on expected profit | same | YF ✅ |
| 41 | **PEG** | P/E adjusted for growth | Lynch heuristic | YF ✅ |
| 42 | P/B | Price vs net assets | HML factor (Fama & French 1993) | YF ✅ |
| 43 | EV / EBITDA | Whole-company price vs operating profit | Loughran & Wellman 2011 | YF ✅ |
| 44 | EV / revenue, P/S | For low-profit companies | — | YF ✅ |
| 45 | Earnings yield (1 / P/E) | Compare with the 10-year G-sec / FD rate | Fed-model style comparison (with caveats) | CALC |
| 46 | Dividend yield | Cash returned as % of price | Dividend-yield predictability (Fama & French 1988) | YF ✅ |
| 47 | 5y average dividend yield | Is the yield normal for this stock? | — | YF ✅ |
| 48 | FCF yield | Free cash per ₹ of market value | Cash-flow yield as value measure | CALC |
| 49 | **P/E vs own 5-year range** | Expensive vs its own history? | Mean-reversion in valuation multiples | CALC (price history ÷ EPS) |
| 50 | P/E percentile vs sector peers | Expensive vs similar companies? | Relative valuation | CALC |
| 51 | Analyst target upside | Gap between price and consensus target | Weak alone; targets are optimistic (Bradshaw 2002) | YF `targetMeanPrice` ✅ |
| 52 | Graham number | Classic conservative fair-value estimate | Graham, *The Intelligent Investor* | CALC |

**Visual:** price thermometer: where today's P/E sits in its own 5-year band (cold / fair / hot) + a peer-comparison dot plot.

## 5 · Momentum & Risk: "How has the price behaved?"

| # | Parameter | Meaning | Research | Source |
|---|---|---|---|---|
| 53 | **12-1 month momentum** | Last year's winners tend to keep winning (for a while) | Jegadeesh & Titman 1993; Carhart 1997 | YF ✅ |
| 54 | 1-month return | Short-term reversal | Jegadeesh 1990 | YF ✅ |
| 55 | 3-month relative strength vs NIFTY | Beating the market recently? | momentum | YF ✅ |
| 56 | **Distance from 52-week high** | Near highs tends to continue | George & Hwang 2004 | YF ✅ |
| 57 | 200-day moving average gap | Long-term trend | Trend-following (Brock, Lakonishok & LeBaron 1992) | YF ✅ |
| 58 | RSI (14) | Overbought / oversold | Technical indicator (weak evidence; shown with caution) | CALC |
| 59 | MACD | Trend change | same | CALC |
| 60 | **Volatility (20d / 60d / 1y)** | How bumpy the ride is | Low-vol anomaly (Ang et al. 2006) | CALC |
| 61 | **Beta vs NIFTY** | Moves more or less than the market | Betting-against-beta (Frazzini & Pedersen 2014) | CALC |
| 62 | Idiosyncratic volatility | Company-specific bumpiness | Ang, Hodrick, Xing & Zhang 2006 | CALC |
| 63 | MAX (largest daily gain, 1 month) | "Lottery-like" stocks underperform | Bali, Cakici & Whitelaw 2011 | CALC |
| 64 | **Max drawdown (1y / 5y)** | Worst fall from a peak | Risk communication | CALC |
| 65 | Recovery time from max drawdown | How long until the money came back | — | CALC |
| 66 | Historical VaR / CVaR (95%) | A typical bad day / bad-days average | Standard risk metrics | CALC |
| 67 | Volume z-score | Unusual trading activity | Attention & volume (Gervais, Kaniel & Mingelgrin 2001) | YF ✅ |
| 68 | Amihud illiquidity | Price impact per ₹ traded | Amihud 2002 | CALC |
| 69 | Average daily traded value | Can you buy/sell easily? | Liquidity | YF ✅ |
| 70 | Market regime (HMM) | Calm / volatile / stress market | Regime-switching (Hamilton 1989) | CALC on NIFTY |

**Visual:** "the ride": price line with drawdown valleys shaded, a volatility "bumpiness" meter, and a beta seesaw vs NIFTY.

## 6 · Smart Money: "Who else is buying?" (the "Elon Musk effect")

| # | Parameter | Meaning | Research | Source |
|---|---|---|---|---|
| 71 | **Promoter holding % and change** | Owners raising their stake = confidence | Insider purchases predict returns (Lakonishok & Lee 2001) | NSE shareholding (45 quarters) ✅ |
| 72 | **Insider trades (SEBI PIT)**: buys vs sells, ₹ value | Directors/officers buying with their own money | Lakonishok & Lee 2001; "opportunistic" insider trades are informative (Cohen, Malloy & Pomorski 2012) | NSE PIT ✅ |
| 73 | FII holding % and QoQ change | Foreign institutions' view | Institutional ownership changes | NSE shareholding ✅ |
| 74 | DII / mutual-fund holding % and change | Domestic institutions' view | same | NSE shareholding ✅ |
| 75 | Retail holding change | Crowd behaviour (often contrarian) | Retail flows and returns (Barber & Odean 2008) | NSE shareholding ✅ |
| 76 | **Bulk & block deals** (who, buy/sell, size) | Large named investors trading | Block-trade information (Holthausen et al. 1990) | NSE large deals ✅ |
| 77 | **Marquee-investor presence** | Well-known funds or investors with >1% stake | Following a famous investor's disclosed buys earns abnormal returns (Martin & Puthenpurackal 2008, Berkshire) | NSE shareholding (named >1% holders) + SAST ✅ |
| 78 | SAST / takeover disclosures | Someone crossing 5% / creeping acquisition | Takeover-premium literature | NSE SAST ✅ |
| 79 | Buyback announced | Company buying its own shares | Ikenberry, Lakonishok & Vermaelen 1995 | NSE corporate actions ✅ |
| 80 | Preferential allotment / QIP | New shares to specific investors (dilution, but also endorsement) | Equity-issuance underperformance (Loughran & Ritter 1995) | NSE announcements ✅ |
| 81 | Daily FII / DII net flows (market) | Big-money tide for the whole market | Foreign flows drive EM returns | NSE FII/DII ✅ |

**The trust rule:** a smart-money claim ("big investor X bought") counts **only** if it appears in an NSE filing (shareholding, SAST, PIT or bulk deal). A news story or WhatsApp forward claiming it is **unverified** until then. This is exactly the fake-shock test.

**Visual:** "Who's buying" timeline: promoter / FII / DII / retail stacked area over 45 quarters, with insider-buy and bulk-deal markers that link to the filing.

## 7 · Expectations: "What do professionals expect?"

| # | Parameter | Meaning | Research | Source |
|---|---|---|---|---|
| 82 | Analyst consensus (1 = strong buy … 5 = sell) | Average professional opinion | Recommendations have modest value (Womack 1996) | YF `recommendationMean` ✅ |
| 83 | Number of analysts | How closely watched | Analyst coverage & information | YF ✅ |
| 84 | Rating distribution and 3-month change | Upgrades vs downgrades trend | Revisions predict returns (Chan, Jegadeesh & Lakonishok 1996) | YF recommendations ✅ |
| 85 | Target high / low / mean spread | Disagreement among analysts | Dispersion predicts lower returns (Diether, Malloy & Scherbina 2002) | YF ✅ |
| 86 | **Earnings surprise (last 4 quarters)** | Beat or missed expectations | PEAD (Bernard & Thomas 1989) | YF earnings dates ✅ |
| 87 | Days to next results | Event risk ahead | Earnings-announcement premium (Frazzini & Lamont 2007) | NSE board meetings ✅ |

**Visual:** analyst crowd: 41 little figures coloured by rating, with a target-price range bar over the current price.

## 8 · News & Attention: "What is being said?"

| # | Parameter | Meaning | Research | Source |
|---|---|---|---|---|
| 88 | **News sentiment (FinBERT, recency-weighted)** | Tone of recent news | Media pessimism predicts returns (Tetlock 2007); FinBERT (Araci 2019) | NEWS ✅ |
| 89 | Lexicon sentiment (Loughran-McDonald style) | Finance-specific word tone | Loughran & McDonald 2011 | CALC |
| 90 | Sentiment trend (7d vs 30d) | Is the tone improving or worsening? | — | CALC |
| 91 | **News volume / attention spike** | Sudden attention, often followed by reversal | Attention-grabbing stocks (Barber & Odean 2008); Google attention (Da, Engelberg & Gao 2011) | NEWS ✅ |
| 92 | Source mix (tier 1 / 2 / 3 share) | How much is official vs rumour | Source-credibility rule | CALC |
| 93 | **Hype-language score** | "Multibagger", "sure-shot", "target in 5 days" | Pump-and-dump patterns; SEBI actions against tip channels | CALC (rules) |
| 94 | Near-duplicate cluster count (MinHash) | Coordinated copy-paste posting | Coordinated-campaign detection | CALC |
| 95 | Event type tags | Orders, results, management change, regulatory, M&A | Event-study literature | CALC on NSE + NEWS |
| 96 | Credit-rating actions (upgrade / downgrade) | Professional debt-risk change | Holthausen & Leftwich 1986 | NSE ✅ |
| 97 | NSE announcement count (30d) | Activity level | — | NSE ✅ |

**Visual:** news river: headlines flow by as cards tinted green/grey/red, each linking to its source, with a sentiment trend line underneath and hype items stamped "QUARANTINED".

## 9 · Macro & Sector: "What is the economy doing?"

| # | Parameter | Meaning | Research | Source |
|---|---|---|---|---|
| 98 | **RBI repo rate & last change** | Cost of money in India | Monetary-policy surprises move stocks (Bernanke & Kuttner 2005) | RBI ✅ |
| 99 | CPI inflation (latest) | Erodes cash; drives RBI | — | RBI / curated |
| 100 | 10-year G-sec yield | "Risk-free" alternative to stocks | Discount-rate channel | curated / RBI |
| 101 | **India VIX** | Market fear gauge | Whaley 2000 | YF `^INDIAVIX` ✅ |
| 102 | USD/INR trend | Helps IT and pharma exporters, hurts importers | Currency exposure | YF `INR=X` ✅ |
| 103 | Brent crude trend | Hurts OMCs, paints and aviation; helps upstream | Oil and stocks (Jones & Kaul 1996) | YF `BZ=F` ✅ |
| 104 | Gold trend | Safe-haven demand | — | YF `GOLDBEES.NS` ✅ |
| 105 | **Sector relative strength** | Sector index vs NIFTY | Industry momentum (Moskowitz & Grinblatt 1999) | YF `^NSEBANK`, `^CNXIT`… ✅ |
| 106 | **Rate-hike sensitivity (event study)** | How this stock moved after 6 real RBI hikes | Event-study method | CALC |
| 107 | Market breadth (advances / declines) | How broad the rally is | — | NSE allIndices ✅ |
| 108 | NIFTY P/E (market valuation) | Is the whole market expensive? | Valuation and long-run returns (Campbell & Shiller 1998) | NSE allIndices ✅ |
| 109 | FII net flows (5d / 20d) | Foreign money tide | — | NSE ✅ |

**Visual:** economy weather map: rates, inflation, VIX, INR and crude as weather tiles (sunny / cloudy / storm), with arrows into the sectors they affect (a Knowledge Graph view).

## 10 · Governance & Events: "Can I trust the people running it?"

| # | Parameter | Meaning | Research | Source |
|---|---|---|---|---|
| 110 | Auditor change / resignation | Classic red flag | Auditor resignations signal problems | NSE announcements ✅ |
| 111 | Audit qualifications | Auditor disagrees with accounts | — | NSE results (`audited` field) ✅ |
| 112 | Related-party transaction mentions | Money moving to insiders' firms | Tunnelling (Johnson et al. 2000) | NSE announcements ✅ |
| 113 | Key management resignations | Leadership instability | — | NSE announcements ✅ |
| 114 | SEBI orders / penalties | Regulatory trouble | — | NSE / NEWS (tier rule) |
| 115 | **Surveillance lists (ASM / GSM)** | Exchange flagged unusual price/volume | Exchange surveillance for manipulation | NSE (to verify) |
| 116 | Dividend consistency (years paid of last 10) | Reliable cash to owners | Dividend smoothing (Lintner 1956) | NSE corporate actions ✅ |
| 117 | Dividend payout ratio | Share of profit paid out | — | YF ✅ |
| 118 | Share dilution (share count change 3y) | Your slice getting smaller? | Issuance underperformance (Loughran & Ritter 1995) | YF ✅ |
| 119 | Promoter holding stability | Owners staying committed | — | NSE ✅ |
| 120 | Board-meeting agenda (fund-raising, splits, results) | Upcoming events | — | NSE board meetings ✅ |

**Visual:** trust checklist: shields lit green or red, each linking to the filing.

## Behaviour: the traps the app teaches (not inputs, but explained)

| Trap | What happens | Research | Where the app makes you *feel* it |
|---|---|---|---|
| Loss aversion | Losses hurt about 2× more than gains please | Kahneman & Tversky 1979 | Know Yourself crash simulator |
| Disposition effect | Selling winners early, holding losers | Shefrin & Statman 1985 | Report Card |
| Overtrading | More trades, lower returns | Barber & Odean 2000 | Portfolio cost meter (STT, brokerage) |
| Attention / FOMO | Buying what's in the news | Barber & Odean 2008 | Noise Filter, Real or Rumour |
| Herding / tips | Following the crowd or tip channels | Baker & Wurgler 2006 (sentiment) | Noise Filter |
| Misreading probability | "62%" heard as "sure" | Natural frequencies (Gigerenzer & Hoffrage 1995) | 100-dot icon array |

## How the parameters are used

```mermaid
flowchart LR
    RAW["NSE · RBI · yfinance · RSS"] --> CALC["Metric engine<br/>(code computes all 120)"]
    CALC --> FACT["Fact cards<br/>each metric = a tier-1/2 passage<br/>with value, source link, date"]
    CALC --> FEAT["ML features<br/>(LightGBM forecaster)"]
    CALC --> PILLAR["10 pillar scores<br/>sector percentiles"]
    FACT --> AGENTS["Agents cite fact cards<br/>numbers come from code,<br/>never from the LLM"]
    FEAT --> PROB["Calibrated probability"]
    PILLAR --> RADAR["Factor radar + traffic lights"]
    AGENTS --> UI["UI: every number clickable<br/>to its source"]
    PROB --> UI
    RADAR --> UI
```

1. **The metric engine** (code) computes every parameter. LLMs never produce numbers, and this is the core of anti-hallucination.
2. Each metric becomes a **fact card** in the evidence store. Example: `TCS revenue CAGR (FY23–FY26) = 9.8% · source: yfinance annual income statement · as of 2026-03-31`. Agents cite fact cards like any passage, so the citation verifier can check every number exactly.
3. **Pillar scores**: each metric becomes a sector-relative percentile, then a 0–100 score per pillar, drawn as a **10-axis factor radar** (with the sector average as a ghost shape).
4. **ML features**: the price-based features are the base; fundamental, ownership and sentiment features get added where history allows. Each is tested walk-forward and kept only if it improves the Brier score.
5. **UI**: every metric is an **evidence card** with its value, a 5-year sparkline, a sector-percentile bar, a green/amber/red light, a "why this matters" note with the research citation, and a link to the source.

## Scope for the hackathon (priority order)

| Phase | Parameters | Why first |
|---|---|---|
| **P1 (tonight)** | Growth 1–8, quality 13–21, safety 28–31, valuation 39–51, momentum 53–66, expectations 82–86, sentiment 88, 91, 93, macro 98, 101–105 | All from yfinance + RSS, already working |
| **P2 (10 Dec morning)** | Smart money 71–81 (NSE shareholding, PIT, bulk deals, SAST), pledge 35–36, credit ratings 38 / 96, governance 110–120 | NSE endpoints verified; strongest trust and manipulation story |
| **P3 (if time allows)** | Piotroski 20, Altman 32, Beneish 33, 5y CAGR from NSE results, P/E 5y band 49, Amihud 68, HMM 70 | Computed scores; high "wow" value |

## Data availability (verified live, 9 Dec 2026, 7:30 PM)

| Endpoint | Status | Key fields |
|---|---|---|
| yfinance price history | ✅ 10y daily (2,471 rows for TCS) | OHLCV |
| yfinance financials | ✅ 4y income, 5y balance sheet, cash flow, 5 quarters | revenue, EBIT, net income, FCF, capex, debt |
| yfinance info | ✅ ~50 ratios | P/E, PEG, P/B, EV/EBITDA, margins, ROE, ROA, D/E, growth, targets, holdings |
| yfinance analysts | ✅ 41 analysts on TCS, monthly rating counts | strongBuy…strongSell |
| yfinance macro | ✅ `^INDIAVIX`, `INR=X`, `BZ=F`, `GOLDBEES.NS`, `^NSEBANK`, `^CNXIT` | daily |
| NSE shareholding pattern | ✅ 45 quarters | promoter / public / employee trusts |
| NSE insider trading (PIT) | ✅ | acquirer, buy/sell, value |
| NSE pledge data | ✅ | pledged % |
| NSE financial results | ✅ 162 filings | quarterly/annual, audited flag |
| NSE board meetings · corporate actions · SAST · annual reports | ✅ | dates, purpose, dividends, buybacks |
| NSE FII/DII flows | ✅ daily | buy, sell, net |
| NSE bulk/block deals | ✅ | client, buy/sell, qty, price |
| NSE credit ratings | ✅ 334 records | agency, rating, action |
| NSE all indices | ✅ | index levels, P/E, breadth, VIX |
| NSE quote / delivery % | ❌ 403 | (skip) |
