// Typed API client for the FastAPI backend (proxied at /api in dev).
import type {
  AskAnswer,
  ChatReply,
  CompanyStory,
  CostSummary,
  CrashSim,
  DeskUpdate,
  FeedDoc,
  Forecast,
  Health,
  KgGraph,
  KgImpact,
  KgPath,
  KgStats,
  Macro,
  Memo,
  ModelCard,
  Portfolio,
  ProgressEvent,
  Road,
  Run,
  RunResult,
  Scores,
  SmartMoney,
  StockMetrics,
  TimeMachine,
  Universe,
} from './types'

export type { ProgressEvent } from './types'

const BASE = import.meta.env.VITE_API_BASE ?? ''

async function j<T>(path: string, init?: RequestInit): Promise<T> {
  const r = await fetch(BASE + path, {
    ...init,
    headers: { 'Content-Type': 'application/json', ...(init?.headers ?? {}) },
  })
  if (!r.ok) throw new Error(`${r.status} ${await r.text()}`)
  return r.json() as Promise<T>
}

const post = <T>(path: string, body?: unknown) =>
  j<T>(path, { method: 'POST', body: body === undefined ? undefined : JSON.stringify(body) })
const q = encodeURIComponent

export interface FeedInput {
  title: string
  text: string
  source?: string
  url?: string
  tickers?: string[]
  rerun?: boolean
  provenance?: string
}

/** Risk limits sent to the portfolio builder (from the "Know yourself" quiz); missing ones use the defaults. */
export type RiskProfile = Partial<Record<'max_position' | 'max_sector' | 'max_drawdown' | 'cash_floor', number>>

export const api = {
  health: () => j<Health>('/api/health'),
  universe: () => j<Universe>('/api/universe'),
  forecastAll: () => j<{ forecasts: Forecast[] }>('/api/forecast/all'),
  modelMetrics: () => j<ModelCard>('/api/forecast/metrics'),
  analyze: (symbol: string, lang = 'en') => post<{ run_id: string }>(`/api/analyze/${q(symbol)}?lang=${lang}`),
  run: <R = RunResult>(id: string) => j<Run<R>>(`/api/runs/${id}`),
  latest: (symbol: string) => j<RunResult>(`/api/latest/${q(symbol)}`),
  feed: () => j<{ items: FeedDoc[] }>('/api/feed'),
  addFeed: (item: FeedInput) => post<{ doc_id: string; reruns: Record<string, string> }>('/api/feed', item),
  portfolio: (profile: RiskProfile = {}, capital = 1_000_000) =>
    post<Portfolio>('/api/portfolio', { profile, capital }),
  timeMachine: (start: string, amount: number) => j<TimeMachine>(`/api/timemachine?start=${start}&amount=${amount}`),
  crashSim: (amount = 100000) => j<CrashSim>(`/api/crash-sim?amount=${amount}`),
  cost: () => j<CostSummary>('/api/cost'),
  metrics: (symbol: string) => j<StockMetrics>(`/api/metrics/${q(symbol)}`),
  scores: () => j<Scores>('/api/scores'),
  macro: () => j<Macro>('/api/macro'),
  smartMoney: (symbol: string) => j<SmartMoney>(`/api/smart-money/${q(symbol)}`),
  kg: () => j<{ stats: KgStats; graph: KgGraph }>('/api/kg'),
  kgEgo: (node: string, hops = 1) => j<KgGraph>(`/api/kg/ego/${q(node)}?hops=${hops}`),
  kgPath: (src: string, dst: string) => j<KgPath>(`/api/kg/path?src=${q(src)}&dst=${q(dst)}`),
  kgImpact: (node: string) => j<KgImpact>(`/api/kg/impact?node=${q(node)}`),
  ask: (question: string) => post<AskAnswer>('/api/ask', { question }),
  chat: (message: string, lang = 'en', provenance?: string, mode?: string, symbols?: string[]) =>
    post<ChatReply>('/api/chat', { message, lang, provenance, mode, symbols }),
  updates: (since: number) => j<{ updates: DeskUpdate[]; now: number }>(`/api/updates?since=${since}`),
  road: (symbol: string) => j<Road>(`/api/road/${q(symbol)}`),
  company: (symbol: string) => j<CompanyStory>(`/api/company/${q(symbol)}`),
  memo: (runId: string) => j<Memo>(`/api/memo/${runId}`),
}

/** Subscribe to a run's live progress (SSE). Returns an unsubscribe function. */
export function streamRun(runId: string, onEvent: (e: ProgressEvent) => void, onDone: (status: string) => void) {
  const es = new EventSource(`${BASE}/api/runs/${runId}/stream`)
  es.addEventListener('progress', (m) => onEvent(JSON.parse((m as MessageEvent).data) as ProgressEvent))
  es.addEventListener('done', (m) => {
    onDone((JSON.parse((m as MessageEvent).data) as { status: string }).status)
    es.close()
  })
  es.onerror = () => es.close()
  return () => es.close()
}

export const inr = (n: number) => '₹' + Math.round(n).toLocaleString('en-IN')

export const pct = (x: number, d = 0) => `${(x * 100).toFixed(d)}%`
