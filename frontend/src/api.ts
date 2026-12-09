// Thin API client for the FastAPI backend (proxied at /api in dev).
const BASE = import.meta.env.VITE_API_BASE ?? ''

async function j<T = any>(path: string, init?: RequestInit): Promise<T> {
  const r = await fetch(BASE + path, {
    ...init,
    headers: { 'Content-Type': 'application/json', ...(init?.headers ?? {}) },
  })
  if (!r.ok) throw new Error(`${r.status} ${await r.text()}`)
  return r.json()
}

export const api = {
  health: () => j('/api/health'),
  universe: () => j('/api/universe'),
  forecastAll: () => j('/api/forecast/all'),
  modelMetrics: () => j('/api/forecast/metrics'),
  analyze: (symbol: string, lang = 'en') =>
    j<{ run_id: string }>(`/api/analyze/${encodeURIComponent(symbol)}?lang=${lang}`, { method: 'POST' }),
  run: (id: string) => j(`/api/runs/${id}`),
  latest: (symbol: string) => j(`/api/latest/${encodeURIComponent(symbol)}`),
  feed: () => j('/api/feed'),
  addFeed: (item: {
    title: string
    text: string
    source?: string
    url?: string
    tickers?: string[]
    rerun?: boolean
  }) =>
    j<{ doc_id: string; reruns: Record<string, string> }>('/api/feed', { method: 'POST', body: JSON.stringify(item) }),
  portfolio: (profile: Record<string, number> = {}, capital = 1_000_000) =>
    j('/api/portfolio', { method: 'POST', body: JSON.stringify({ profile, capital }) }),
  timeMachine: (start: string, amount: number) => j(`/api/timemachine?start=${start}&amount=${amount}`),
  crashSim: (amount = 100000) => j(`/api/crash-sim?amount=${amount}`),
  cost: () => j('/api/cost'),
  metrics: (symbol: string) => j(`/api/metrics/${encodeURIComponent(symbol)}`),
  scores: () => j('/api/scores'),
  macro: () => j('/api/macro'),
  smartMoney: (symbol: string) => j(`/api/smart-money/${encodeURIComponent(symbol)}`),
  kg: () => j('/api/kg'),
  kgEgo: (node: string, hops = 1) => j(`/api/kg/ego/${encodeURIComponent(node)}?hops=${hops}`),
  kgPath: (src: string, dst: string) => j(`/api/kg/path?src=${encodeURIComponent(src)}&dst=${encodeURIComponent(dst)}`),
  kgImpact: (node: string) => j(`/api/kg/impact?node=${encodeURIComponent(node)}`),
  ask: (question: string) => j('/api/ask', { method: 'POST', body: JSON.stringify({ question }) }),
  chat: (message: string, lang = 'en', provenance?: string, mode?: string) =>
    j('/api/chat', { method: 'POST', body: JSON.stringify({ message, lang, provenance, mode }) }),
  updates: (since: number) => j(`/api/updates?since=${since}`),
  road: (symbol: string) => j(`/api/road/${encodeURIComponent(symbol)}`),
  company: (symbol: string) => j(`/api/company/${encodeURIComponent(symbol)}`),
  memo: (runId: string) => j(`/api/memo/${runId}`),
}

export type ProgressEvent = {
  node: string
  msg: string
  ts: number
  agent?: string
  tool?: string
  level?: string
  kind?: string
  data?: any
}

/** Subscribe to a run's live progress (SSE). Returns an unsubscribe function. */
export function streamRun(runId: string, onEvent: (e: ProgressEvent) => void, onDone: (status: string) => void) {
  const es = new EventSource(`${BASE}/api/runs/${runId}/stream`)
  es.addEventListener('progress', (m) => onEvent(JSON.parse((m as MessageEvent).data)))
  es.addEventListener('done', (m) => {
    onDone(JSON.parse((m as MessageEvent).data).status)
    es.close()
  })
  es.onerror = () => es.close()
  return () => es.close()
}

export const inr = (n: number) => '₹' + Math.round(n).toLocaleString('en-IN')

export const pct = (x: number, d = 0) => `${(x * 100).toFixed(d)}%`
