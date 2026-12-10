// Response types for the FastAPI backend. They mirror the dictionaries the routes in
// backend/app/api/ return and the pydantic agent contracts in backend/app/schemas.py.

export type PillarId =
  | 'growth'
  | 'quality'
  | 'safety'
  | 'valuation'
  | 'momentum'
  | 'smart_money'
  | 'expectations'
  | 'news'
  | 'macro'
  | 'governance'

/** 0-100 score per pillar (null when the pillar has no scored metric). */
export type PillarScores = Partial<Record<PillarId, number | null>>

export interface PillarMeta {
  id: PillarId
  label: string
  question: string
}

export interface PillarDetail {
  label: string
  question: string
  score: number | null
  n: number
}

// ------------------------------------------------------------------ meta
export interface Health {
  ok: boolean
  llm_mode: 'llm' | 'offline'
  provider: string
  model_fast: string | null
  model_strong: string | null
  injection_classifier: string
  disclosure: string
}

export interface Stock {
  symbol: string
  name: string
  sector: string
  search: string
  yf: string
}

export interface Universe {
  stocks: Stock[]
  sectors: string[]
}

export interface AgentCost {
  agent: string
  model: string
  prompt_tokens: number
  completion_tokens: number
  cost_usd: number
  cache_hits: number
  calls: number
}

export interface CostSummary {
  per_agent: AgentCost[]
  total_cost_usd: number
  total_tokens: number
}

// ------------------------------------------------------------------ forecasts
export interface Driver {
  feature: string
  label: string
  value: number
  push: number
}

export interface ReliabilityBin {
  predicted?: number
  observed?: number
  n?: number
  top_quintile_excess_20d?: number
  bottom_quintile_excess_20d?: number
}

export interface ModelMetrics {
  brier: number
  brier_baseline: number
  log_loss: number
  auc: number
  hit_rate: number
  base_rate: number
  n_oof: number
  lr_brier: number
  reliability: ReliabilityBin[]
  shrink: number
  n_train_stocks: number
  calibration?: string
  rank_ic?: number
  rank_ic_positive_days?: number
  quintiles?: PeerFifth[]
}

export interface PeerFifth {
  fifth: number
  hit_rate: number
  avg_excess_20d: number
  n: number
}

/** Where the quant model ranks a stock against the desk's universe today (5 = top fifth). */
export interface PeerRank {
  percentile: number
  position: number
  of: number
  fifth: number
  track_record: PeerFifth[]
  in_training_set?: boolean
}

export interface ModelCard {
  metrics: ModelMetrics
  trained_until: string
  features: string[]
}

export interface Forecast extends Stock {
  prob_ml?: number
  prob_final?: number | null
  drivers?: Driver[]
  as_of?: string
  error?: string
}

export interface MlForecast {
  symbol: string
  as_of: string
  horizon_days: number
  prob_beat_index: number
  raw_model_prob: number
  peer_rank?: PeerRank | null
  drivers: Driver[]
  model_metrics: ModelMetrics
}

// ------------------------------------------------------------------ desk run
export interface Claim {
  text: string
  doc_id: string
  quote: string
}

export type Position = 'bull' | 'bear' | 'skeptic'

export interface DebateTurn {
  position: Position
  argument: string
  claims: Claim[]
  rebuttals: string[]
  strength: number
  round: number
}

export interface AnalystReport {
  agent: string
  kind: string
  stance: 'bullish' | 'bearish' | 'neutral'
  strength: number
  summary: string
  claims: Claim[]
  risks: string[]
}

export interface ShockAdjustment {
  event: string
  doc_id: string
  direction: 'hike' | 'cut'
  historical_excess_after_hikes: number
  logit_shift: number
  reason: string
}

export interface Verdict {
  thesis: string
  winning_side: 'bull' | 'bear' | 'balanced'
  logit_shift: number
  shift_reason: string
  key_claims: Claim[]
  what_would_change_my_mind: string[]
  shock_adjustments?: ShockAdjustment[]
  total_logit_shift?: number
}

export interface Citation extends Claim {
  source: string
  tier: number
  url: string
  title: string
  published: string
  passage: string
}

export interface CaughtClaim extends Claim {
  reason: string
}

export interface BlockedDoc {
  doc_id: string
  title: string
  source: string
  reasons: string[]
  evidence?: string[]
  score?: number
}

export interface Corroboration {
  doc_id: string
  source: string
  tier: number
  title: string
  similarity: number
}

export interface QuarantinedDoc {
  doc_id: string
  title: string
  source: string
  reasons: string[]
  corroborating: Corroboration[]
}

export interface SentimentSummary {
  score: number
  n: number
  model: string
  positive: number
  negative: number
  neutral: number
  half_life_days: number
}

export interface SentimentItem {
  doc_id: string
  title: string
  source: string
  url: string
  tier: number
  published: string
  score: number
  weight: number
  label: string
}

export interface Explanation {
  headline: string
  simple_summary: string
  why_points: string[]
  risks_in_plain_words: string[]
  glossary: Record<string, string>
}

export interface EvidenceMix {
  facts: number
  filings: number
  news: number
  macro: number
  feed: number
}

/** A finished desk run (`/api/runs/{id}` result, `/api/latest/{symbol}`). */
export interface RunResult {
  run_id: string
  symbol: string
  name: string
  sector: string
  created: string
  ml: MlForecast
  sentiment: SentimentSummary
  final_prob: number
  verdict: Verdict
  analysts: AnalystReport[]
  debate: DebateTurn[]
  citations: Citation[]
  hallucinations_caught: CaughtClaim[]
  blocked: BlockedDoc[]
  quarantined: QuarantinedDoc[]
  explanation: Explanation
  modes: Record<string, string>
  evidence_count: number
  sentiment_items: SentimentItem[]
  evidence_ids: string[]
  evidence_mix: EvidenceMix
  disclosure: string
  previous?: { run_id: string; final_prob: number; created: string; thesis: string }
}

export interface UnlistedVerdict {
  headline: string
  thesis: string
  risk_level: 'low' | 'medium' | 'high' | 'very_high'
  evidence_quality: 'strong' | 'moderate' | 'thin'
  winning_side: 'bull' | 'bear' | 'balanced'
  key_claims: Claim[]
  can_retail_buy_on_exchange: boolean
  what_would_change_my_mind: string[]
}

/** A finished investigation of a company that is not listed on NSE. */
export interface UnlistedResult {
  kind: 'unlisted'
  run_id: string
  symbol: string
  name: string
  created: string
  listing_proof: { text: string; checked: number; url: string }
  sentiment: SentimentSummary
  news: (SentimentItem & { status: FeedDoc['status'] })[]
  debate: DebateTurn[]
  verdict: UnlistedVerdict
  citations: Citation[]
  hallucinations_caught: CaughtClaim[]
  blocked: BlockedDoc[]
  quarantined: QuarantinedDoc[]
  unlisted_risks: string
  disclosure: string
}

export interface Run<R = RunResult> {
  status: 'running' | 'done' | 'error'
  events: ProgressEvent[]
  result: R | null
}

/** Structured payloads of the live progress events, keyed by the event's `kind`. */
export interface EventPayloads {
  guard: { accepted: number; quarantined: string[]; blocked: { title: string; reasons: string[] }[] }
  ml: { prob: number; drivers: string[] }
  analyst: { agent: string; kind: string; stance: AnalystReport['stance']; strength: number; summary: string }
  debate: Pick<DebateTurn, 'position' | 'round' | 'argument' | 'strength' | 'rebuttals'> & { claims?: string[] }
  verdict: Pick<Verdict, 'thesis' | 'winning_side'> & {
    ml_prob?: number
    final_prob?: number
    shift?: number
    shift_reason?: string
  } & Partial<UnlistedVerdict>
  verify: { verified: number; caught: number }
  proof: { checked: number; listed: boolean; url: string }
}

interface EventBase {
  node: string
  msg: string
  ts: number
  agent?: string
  tool?: string
  level?: string
}

type KindedEvent = { [K in keyof EventPayloads]: EventBase & { kind: K; data: EventPayloads[K] } }[keyof EventPayloads]

/** One step of a live run. Checking `kind` narrows `data` to that step's payload. */
export type ProgressEvent = KindedEvent | (EventBase & { kind?: undefined; data?: undefined })

// ------------------------------------------------------------------ feed
export interface FeedDoc {
  doc_id: string
  kind: string
  title: string
  text: string
  source: string
  url: string
  published: string
  tier: number
  tickers: string[]
  status: 'pending' | 'accepted' | 'quarantined' | 'blocked'
  flags: string[]
}

// ------------------------------------------------------------------ evidence catalogue
export interface SeriesPoint {
  x: string
  y: number
  url?: string
  source?: string
}

export interface Metric {
  id: string
  pillar: PillarId
  name: string
  value: number | null
  display: string
  better: 'higher' | 'lower' | null
  why: string
  research: string
  source: string
  source_url: string
  as_of: string
  series: SeriesPoint[]
  flag: 'good' | 'warn' | 'bad' | null
  percentile: number | null
}

export interface StockMetrics {
  symbol: string
  name: string
  sector: string
  metrics: Metric[]
  business_summary: string | null
  market_cap: number | null
  price: number
  price_date: string
  computed_at: number
  pillars: Partial<Record<PillarId, PillarDetail>>
  sector_avg: PillarScores
  universe_avg: PillarScores
  pillar_meta: PillarMeta[]
}

export interface ScoredStock {
  symbol: string
  name: string
  sector: string
  price: number | null
  market_cap: number | null
  pillars: PillarScores
}

export interface Scores {
  stocks: ScoredStock[]
  universe_avg: PillarScores
  pillar_meta: PillarMeta[]
}

// ------------------------------------------------------------------ market experiences
export interface TimeMachinePoint {
  date: string
  nifty: number
  fd: number
  cash_real: number
  gold?: number
}

export interface TimeMachine {
  series: TimeMachinePoint[]
  nifty_cagr: number
  worst_drawdown: number
  worst_drawdown_date: string
  best_day: number
  worst_day: number
}

export interface CrashSim {
  series: { date: string; value: number }[]
  bottom_date: string
  bottom_value: number
  end_value: number
}

export interface MacroTileData {
  code: string
  label: string
  last: number
  chg_1m: number
  chg_1y: number
  why: string
  research: string
  weather: 'sunny' | 'cloudy' | 'storm'
  series: number[]
  source: string
  source_url: string
}

/** A macro tile, or the reason its series could not be fetched. */
export type MacroTile = MacroTileData | { code: string; label: string; error: string }

export interface IndexSnapshot {
  last: number
  pct_change: number
  pe: number | null
  pb: number | null
  dy: number | null
  advances: number | null
  declines: number | null
  chg_30d: number | null
  chg_365d: number | null
  year_high: number | null
  year_low: number | null
}

export interface FiiDiiFlow {
  category: string
  date: string
  buy_cr: number
  sell_cr: number
  net_cr: number
}

export type FiiDii = FiiDiiFlow | { error: string }

export interface Macro {
  tiles: MacroTile[]
  repo_rate: { value: number | null; source: string; url: string; date: string }
  nse: {
    indices?: Record<string, IndexSnapshot>
    advances?: number
    declines?: number
    timestamp?: string
    error?: string
  }
  fii_dii: FiiDii[]
  rbi_releases: { title: string; url: string; date: string }[]
}

export interface Shareholding {
  date: string
  promoter: number
  public: number
  employee_trusts: number
  broadcast: string
}

export interface InsiderTrade {
  name: string
  category: string
  type: string
  mode: string
  shares: number
  value_inr: number
  date: string
  filed: string
  xbrl: string
}

export interface SastDisclosure {
  acquirer: string
  type: string
  promoter: boolean
  shares: number
  stake_after_pct: number
  change_pct: number
  date: string
  attachment: string
}

export interface Deal {
  symbol: string
  name: string
  client: string
  side: string
  qty: number
  price: number
  date: string
}

type OrError<T> = T | { error: string }

export interface SmartMoney {
  symbol: string
  links: Record<'shareholding' | 'pit' | 'sast' | 'pledge' | 'deals', string>
  shareholding: OrError<Shareholding[]>
  insider_trades: OrError<InsiderTrade[]>
  sast: OrError<SastDisclosure[]>
  deals_today: OrError<Deal[]>
  deals_market?: Deal[]
}

export interface CompanyStory {
  symbol: string
  name: string
  sector: string
  industry: string
  summary: string
  /** Written by the LLM from the sourced profile; falls back to the profile's first sentences. */
  intro: { plain_intro: string; how_it_makes_money: string; everyday_example: string }
  facts: {
    founded: string | null
    headquarters: string | null
    employees: number | null
    website: string | null
    listed_on_nse: string | null
    isin: string | null
    market_cap: number | null
    market_cap_relatable: string
  }
  journey: {
    series: { date: string; close: number }[]
    moments: { date: string; label: string; value: number }[]
    growth_multiple: number
    years: number
    cagr: number
  }
  milestones: { date: string; title: string; text: string; url: string }[]
  sources: Record<string, string>
}

export interface RoadEvent {
  date: string
  type: string
  label: string
  url?: string
}

export interface FanPoint {
  date: string
  p5: number
  p25: number
  p50: number
  p75: number
  p95: number
}

export interface Road {
  symbol: string
  last: number
  last_date: string
  history: { date: string; close: number }[]
  fan: FanPoint[]
  events: RoadEvent[]
  odds: { up: number; up_5: number; down_5: number; down_10: number }
  range_90: number[]
  method: string
}

// ------------------------------------------------------------------ memo
export interface MemoRow {
  metric: string
  value: string
  percentile: number | null
  flag: string | null
  source: string
  url: string
  ref: number
}

export interface Memo {
  run_id: string
  symbol: string
  name: string
  sector: string
  date: string
  narrative: {
    title: string
    desk_view: string
    executive_summary: string
    thesis_points: string[]
    risk_points: string[]
    business_overview: string
    financial_analysis: string
    valuation_analysis: string
    quant_analysis: string
    ownership_and_sentiment: string
    catalysts: string[]
    what_would_change_our_view: string[]
    conclusion: string
  }
  tables: { section: string; rows: MemoRow[] }[]
  quant: {
    ml_prob: number
    final_prob: number
    judge_shift: number
    drivers: Driver[]
    road_odds: Road['odds']
    range_90: number[]
    last_price: number
    scenarios: { name: string; price: number; change: number; prob_below: number }[]
    model: Pick<ModelMetrics, 'brier' | 'brier_baseline' | 'auc' | 'hit_rate' | 'n_oof' | 'shrink' | 'n_train_stocks'>
    sentiment: SentimentSummary
    pillars: PillarScores
    evidence_mix: EvidenceMix
    citations_verified: number
    claims_removed: number
  }
  company: { facts: CompanyStory['facts']; intro: CompanyStory['intro'] }
  events: RoadEvent[]
  evidence: { text: string; source: string; url: string; tier: number }[]
  cited: number[]
  disclosure: string
}

// ------------------------------------------------------------------ portfolio
/** The portfolio replayed through a real market crisis. */
export interface HistoricalStress {
  scenario: string
  label: string
  portfolio_return: number
  nifty_return: number
  worst_holding: string
  worst_holding_return: number
  path: number[]
}

/** Expected reaction to a 50 bp RBI hike, from the six real hikes of 2022-23. */
export interface RateHikeStress {
  scenario: 'rate_hike_50bp'
  label: string
  portfolio_excess_vs_nifty: number
  most_hurt: [string, number][]
}

export type StressResult = HistoricalStress | RateHikeStress

export const isHistorical = (s: StressResult): s is HistoricalStress => 'path' in s

export interface Portfolio {
  method: string
  weights: Record<string, number>
  amounts_inr: Record<string, number>
  sectors: Record<string, number>
  limits: { max_position: number; max_sector: number; max_drawdown: number; cash_floor: number }
  limit_breaches: string[]
  drawdown_note: string
  metrics: {
    var95_daily: number
    cvar95_daily: number
    vol_annual: number
    beta: number
    max_drawdown_2y: number
    equity_curve: { date: string; value: number }[]
  }
  stress: StressResult[]
  views: Record<string, number>
  forecasts_used: Record<string, number>
  disclosure: string
}

// ------------------------------------------------------------------ knowledge graph
export interface KgNode {
  id: string
  type: string
  label: string
  category?: string
  pillars?: PillarScores | null
  promoter?: boolean
  symbol?: string
  sector?: string
  price?: number
  market_cap?: number
}

export interface KgLink {
  rel: string
  source: string
  target: string
  provenance?: string
  weight?: number
  url?: string
  pct?: number
  date?: string | null
  link_confidence?: number
  buy_inr?: number
  sell_inr?: number
  n?: number
}

export interface KgGraph {
  nodes: KgNode[]
  links: KgLink[]
}

export interface KgStats {
  nodes: number
  edges: number
  node_types: Record<string, number>
  edge_types: Record<string, number>
  pagerank_top: { id: string; label: string; type: string; score: number }[]
  communities: { size: number; companies: string[] }[]
  built_at: number
}

export interface KgPath {
  path: { id: string; label: string; type: string }[]
  steps: { from: string; to: string; rel: string; source: string; url: string }[]
  hops: number
  error?: string
}

export interface Impacted {
  id: string
  symbol: string
  label: string
  sector: string
  reach: number
  direct_sensitivity: number
}

export interface KgImpact {
  node: string
  impacted: Impacted[]
}

export interface AskCitation {
  n: number
  text: string
  source: string
  url?: string
  title?: string
}

export interface AskAnswer {
  blocked: boolean
  answer?: string
  reason?: string
  citations?: AskCitation[]
  confidence?: number
  entities?: string[]
  mode?: 'llm' | 'offline'
}

// ------------------------------------------------------------------ chat
export interface LearnAnswer {
  title: string
  simple: string
  analogy: string
  example: string
  rule_of_thumb: string
  watch_out: string
  try_next: string[]
}

/** A company ranked by one evidence pillar. */
export interface ScreenItem {
  symbol: string
  name: string
  sector: string
  score: number
  pillars: PillarScores
  why: { name: string; display: string; url: string }[]
}

/** A recent NSE listing; the price fields are missing when its history could not be fetched. */
export interface ListingItem {
  symbol: string
  name: string
  listed: string
  isin: string
  since_listing?: number | null
  price?: number
  days?: number
  worst_fall?: number
}

export type Discover =
  | { kind: 'pillar'; pillar: PillarId; title: string; items: ScreenItem[]; note: string }
  | { kind: 'new_listings'; title: string; items: ListingItem[]; source: string; note: string }

export interface DeskUpdate {
  ts: number
  symbol: string
  run_id: string
  new_items: number
  prev_prob: number
  reason: string
}

/** Exactly what the guard checked for one pasted item, so its verdict can be retraced. */
export interface VerdictAudit {
  item_id: string
  checked_at: string
  tier: number
  injection: { flagged: boolean; score: number; reasons: string[]; hidden_removed: number }
  searches: {
    symbol: string
    source: string
    count: number | null
    url: string
    established?: number
    latest?: string | null
    note?: string
  }[]
  closest: {
    title: string
    source: string
    tier: number
    url: string
    published: string
    similarity: number
    same_story: boolean
  }[]
  corroborating?: { doc_id: string; source: string; tier: number; title: string; similarity: number }[]
  rule: string
}

/** One number in a pasted news item, checked against the company's filed financials. */
export interface ClaimCheck {
  claim: string
  what: string
  claimed: string
  actual: string
  verdict: 'matches' | 'does_not_match' | 'unknown' | 'opinion'
  source: string | null
  url: string | null
  as_of?: string
}

/** Every reply `/api/chat` can give, discriminated by `type`. */
export type ChatReply =
  | { type: 'learn'; data: LearnAnswer; text: null }
  | { type: 'discover'; data: Discover; text: string }
  | { type: 'impact'; node: string; text: string }
  | { type: 'portfolio'; text: string }
  | { type: 'analyze'; symbol: string; run_id: string; text: string }
  | { type: 'unlisted'; name: string; run_id: string; text: string }
  | {
      type: 'rumour'
      doc_id: string
      title: string
      provenance: string
      tier: number
      verdict: 'unverified' | 'corroborated' | 'blocked'
      risk: 'medium' | 'high' | 'very_high'
      red_flags: { label: string; quote: string; why: string }[]
      checks: {
        company: string
        listed: boolean
        checked: number
        list_url: string
        corroboration: {
          query: string
          found: number
          established: number
          items: { title: string; source: string; url: string; tier: number; published: string }[]
        }
      }[]
      summary: string
      bottom_line: string
      facts: { value: string; label: string }[]
      injection: { flagged: boolean; reasons: string[] }
      advice: string[]
      text: string
    }
  | { type: 'compare'; symbols: string[]; text: string }
  | { type: 'owners'; symbol: string; text: string }
  | { type: 'refuse'; text: string; suggestions: string[] }
  | {
      type: 'need_provenance'
      text: string
      pending: string
      options: { id: string; label: string }[]
    }
  | {
      type: 'feed'
      doc_id: string
      title: string
      provenance: string
      tier: number
      runs: Record<string, string>
      text: string
      claims?: ClaimCheck[]
      claims_symbol?: string | null
      why_these?: string
      instant?: {
        status: 'quarantined' | 'blocked'
        reasons: string[]
        evidence: string[]
        meaning: string
        bottom_line: string
        red_flags: { label: string; quote: string; why: string }[]
        forecasts: { symbol: string; prob: number | null; created: string | null; peer_rank?: PeerRank | null }[]
        audit?: VerdictAudit
        elapsed?: number
        reviewed_by?: string
        ai?: {
          verdict: 'supported' | 'contradicted' | 'unverified' | 'opinion'
          plausibility: 'low' | 'medium' | 'high'
          reasoning: string
          what_the_evidence_shows: string
          check_yourself: string[]
          evidence: { text: string; source: string; tier: number; url: string; published: string }[]
          cited: number[]
        } | null
      }
    }
  | {
      type: 'need_company'
      text: string
      pending: string
      provenance: string
      options: { symbol: string; label: string }[]
    }
  | ({ type: 'ask'; suggestions: string[]; text?: string } & AskAnswer)
