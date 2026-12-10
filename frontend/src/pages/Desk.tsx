import { useEffect, useMemo, useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { motion } from 'framer-motion'
import { useNavigate, useParams } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { AlertOctagon, Ban, Play, Volume2 } from 'lucide-react'
import { api, inr, streamRun, type ProgressEvent } from '../api'
import { speak } from '../i18n'
import { markVisited } from '../progress'
import { pillarScores } from '../scores'
import type { BlockedDoc, Metric, QuarantinedDoc, RunResult } from '../types'
import { Card, Disclosure, Eyebrow, Skeleton, SourceLink, StationHeader } from '../components/ui'
import FactorRadar from '../components/FactorRadar'
import EvidenceCard from '../components/EvidenceCard'
import AgentDesk from '../components/AgentDesk'
import DebateArena from '../components/DebateArena'
import ForecastPanel from '../components/ForecastPanel'
import SmartMoney from '../components/SmartMoney'
import Citation from '../components/Citation'
import CompanyLogo from '../components/CompanyLogo'

const PILLAR_COLORS: Record<string, string> = {
  growth: '#16a34a',
  quality: '#0ea5e9',
  safety: '#14b8a6',
  valuation: '#d97706',
  momentum: '#f472b6',
  smart_money: '#16a34a',
  expectations: '#f97316',
  news: '#facc15',
  macro: '#2dd4bf',
  governance: '#6b7a70',
}

export default function Desk() {
  const { symbol = 'TCS' } = useParams()
  const nav = useNavigate()
  const { i18n } = useTranslation()
  const uni = useQuery({
    queryKey: ['scores'],
    queryFn: api.scores,
    refetchInterval: (q) => (q.state.data ? false : 15_000),
  })
  const met = useQuery({ queryKey: ['metrics', symbol], queryFn: () => api.metrics(symbol) })
  const latest = useQuery({ queryKey: ['latest', symbol], queryFn: () => api.latest(symbol), retry: false })
  const [pillar, setPillar] = useState<string>('all')
  const [events, setEvents] = useState<ProgressEvent[]>([])
  const [running, setRunning] = useState(false)
  const [runId, setRunId] = useState<string | null>(null)
  const [result, setResult] = useState<RunResult | null>(null)

  useEffect(() => {
    ;['s3', 's4', 's5', 's6'].forEach(markVisited)
  }, [])
  useEffect(() => {
    setResult(latest.data ?? null)
  }, [latest.data])
  useEffect(() => {
    setEvents([])
    setResult(null)
    setPillar('all')
  }, [symbol])

  const run = async () => {
    setEvents([])
    setRunning(true)
    setResult(null)
    const { run_id } = await api.analyze(symbol, i18n.language)
    setRunId(run_id)
    streamRun(
      run_id,
      (e) => setEvents((x) => [...x, e]),
      async () => {
        const r = await api.run(run_id)
        setResult(r.result)
        setRunning(false)
      },
    )
  }

  const metrics = useMemo<Metric[]>(() => met.data?.metrics ?? [], [met.data])
  const shown = pillar === 'all' ? metrics : metrics.filter((m) => m.pillar === pillar)
  const pillars = met.data?.pillar_meta ?? []
  const scores = useMemo(() => (met.data ? pillarScores(met.data) : {}), [met.data])
  const counts = useMemo(
    () => metrics.reduce((a: Record<string, number>, m) => ({ ...a, [m.pillar]: (a[m.pillar] || 0) + 1 }), {}),
    [metrics],
  )

  return (
    <div className="mx-auto max-w-7xl px-5 py-8">
      {/* stock strip */}
      <div className="flex gap-2 overflow-x-auto pb-3 mb-6 -mx-1 px-1">
        {(uni.data?.stocks ?? []).map((s) => (
          <button
            key={s.symbol}
            onClick={() => nav(`/desk/${encodeURIComponent(s.symbol)}`)}
            className={`shrink-0 px-3 py-2 rounded-xl border text-left transition flex items-center gap-2 ${s.symbol === symbol ? 'border-brand-300 bg-brand-500/15' : 'border-line hover:border-sage-500'}`}
          >
            <CompanyLogo symbol={s.symbol} name={s.name} size={28} rounded="rounded-lg" />
            <span>
              <p className="text-xs font-bold">{s.symbol}</p>
              <p className="text-[10px] text-sage-500">{s.sector}</p>
            </span>
          </button>
        ))}
        {!uni.data && (
          <p className="text-xs text-sage-500 py-2">
            Building the evidence catalog for all 20 stocks (first run takes a few minutes)…
          </p>
        )}
      </div>

      <StationHeader
        n="3–6"
        title={met.data?.name ?? symbol}
        color="#15803d"
        icon={<CompanyLogo key={symbol} symbol={symbol} name={met.data?.name} size={56} rounded="rounded-2xl" />}
        subtitle="Company story · 70+ researched parameters · live AI desk · debate · forecast"
      />

      {/* COMPANY STORY + RADAR */}
      <div className="grid lg:grid-cols-[1.1fr_1fr] gap-5 mb-6">
        <Card>
          <Eyebrow color="#15803d">Station 4 · the company story</Eyebrow>
          {met.isLoading ? (
            <Skeleton className="h-40 mt-3" />
          ) : (
            met.data && (
              <>
                <div className="flex flex-wrap gap-6 mt-3">
                  <div>
                    <p className="text-[11px] text-sage-500">Price</p>
                    <p className="text-2xl font-bold">{inr(met.data.price)}</p>
                    <p className="text-[10px] text-sage-500">{met.data.price_date}</p>
                  </div>
                  <div>
                    <p className="text-[11px] text-sage-500">Company size (market cap)</p>
                    <p className="text-2xl font-bold">
                      {met.data.market_cap ? `₹${(met.data.market_cap / 1e12).toFixed(2)} L Cr` : '—'}
                    </p>
                  </div>
                  <div>
                    <p className="text-[11px] text-sage-500">Sector</p>
                    <p className="text-2xl font-bold">{met.data.sector}</p>
                  </div>
                </div>
                <p className="text-sm text-sage-700 mt-4 leading-relaxed line-clamp-6">{met.data.business_summary}</p>
                <div className="mt-3 flex gap-4">
                  <SourceLink
                    href={`https://finance.yahoo.com/quote/${encodeURIComponent(symbol)}.NS/profile`}
                    label="Company profile (yfinance)"
                  />
                  <button
                    onClick={() => nav(`/graph?focus=co:${encodeURIComponent(symbol)}`)}
                    className="text-[11px] text-brand-700 hover:underline"
                  >
                    Explore in Knowledge Graph →
                  </button>
                </div>
              </>
            )
          )}
        </Card>
        <Card>
          <Eyebrow color="#15803d">The 10-pillar evidence radar · percentile vs the 20-stock universe</Eyebrow>
          {met.data?.pillars ? (
            <FactorRadar
              pillars={pillars}
              scores={scores}
              ghost={met.data.sector_avg}
              ghostLabel={`${met.data.sector} average`}
              name={met.data.name}
            />
          ) : (
            <Skeleton className="h-[360px] mt-3" />
          )}
        </Card>
      </div>

      {/* PILLAR TILES */}
      <div className="grid grid-cols-2 md:grid-cols-5 gap-3 mb-4">
        {pillars.map((p) => {
          const s = scores[p.id]
          const c = PILLAR_COLORS[p.id]
          return (
            <button
              key={p.id}
              onClick={() => setPillar(pillar === p.id ? 'all' : p.id)}
              className={`rounded-xl border p-3 text-left transition ${pillar === p.id ? 'bg-line' : 'hover:bg-line/50'}`}
              style={{ borderColor: pillar === p.id ? c : '#e6ebe4' }}
            >
              <div className="flex justify-between items-baseline">
                <span className="text-xs font-semibold" style={{ color: c }}>
                  {p.label}
                </span>
                <span className="text-[10px] text-sage-500">{counts[p.id] || 0} metrics</span>
              </div>
              <p className="text-2xl font-extrabold mt-1">
                {s ?? '—'}
                <span className="text-xs text-sage-500">/100</span>
              </p>
              <div className="h-1 rounded-full bg-canvas mt-1 overflow-hidden">
                <div className="h-full" style={{ width: `${s ?? 0}%`, background: c }} />
              </div>
              <p className="text-[10px] text-sage-500 mt-1.5 leading-tight">{p.question}</p>
            </button>
          )
        })}
      </div>

      {/* EVIDENCE WALL */}
      <Card className="mb-8">
        <div className="flex items-center justify-between mb-4">
          <Eyebrow>
            Evidence wall · {shown.length} parameters {pillar !== 'all' && `· ${pillar.replace('_', ' ')}`}
          </Eyebrow>
          {pillar !== 'all' && (
            <button onClick={() => setPillar('all')} className="text-xs text-teal-700">
              show all
            </button>
          )}
        </div>
        {met.isLoading ? (
          <div className="grid md:grid-cols-4 gap-3">
            {Array.from({ length: 8 }, (_, i) => (
              <Skeleton key={i} className="h-44" />
            ))}
          </div>
        ) : (
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-3">
            {shown.map((m) => (
              <EvidenceCard key={m.id} m={m} />
            ))}
          </div>
        )}
      </Card>

      {/* SMART MONEY */}
      <Card className="mb-8" glow="#16a34a">
        <Eyebrow color="#15803d">Who's buying? · smart money from official NSE filings</Eyebrow>
        <p className="text-xs text-sage-600 mt-1 mb-4">
          A claim like "a big investor bought" counts only if it appears here, in an exchange filing. News or forwards
          saying so stay "unverified".
        </p>
        <SmartMoney symbol={symbol} />
      </Card>

      {/* LIVE DESK */}
      <Card className="mb-8" glow="#0ea5e9">
        <div className="flex flex-wrap items-center gap-4 mb-4">
          <div>
            <Eyebrow color="#15803d">Station 3 · meet the desk</Eyebrow>
            <p className="text-sm text-sage-600">
              12 agents research, verify, debate and explain. Watch them work live.
            </p>
          </div>
          <button
            onClick={run}
            disabled={running}
            className="ml-auto flex items-center gap-2 px-5 py-3 rounded-xl bg-gradient-to-r from-brand-500 to-teal-700 font-bold disabled:opacity-60"
          >
            <Play size={16} /> {running ? 'Desk at work…' : result ? 'Re-run analysis' : `Research ${symbol}`}
          </button>
        </div>
        {(events.length > 0 || running) && <AgentDesk events={events} running={running} />}
        {!events.length && !running && !result && (
          <p className="text-sm text-sage-500">Press the button to start the desk.</p>
        )}
        {runId && <p className="text-[10px] text-sage-400 mt-2">run {runId}</p>}
      </Card>

      {result && <Results result={result} />}
    </div>
  )
}

type KeptOut = (BlockedDoc | QuarantinedDoc) & { kind: 'BLOCKED' | 'QUARANTINED' }

function Results({ result }: { result: RunResult }) {
  const { i18n } = useTranslation()
  const exp = result.explanation
  const cites = result.citations || []
  return (
    <div className="flex flex-col gap-8">
      <Card glow="#22c55e">
        <Eyebrow color="#15803d">Station 6 · the forecast</Eyebrow>
        <div className="mt-4">
          <ForecastPanel result={result} />
        </div>
      </Card>

      <Card>
        <div className="flex items-start gap-4">
          <div className="flex-1">
            <Eyebrow color="#4d7c0f">In plain words</Eyebrow>
            <h3 className="text-2xl font-bold mt-2">{exp.headline}</h3>
            <p className="text-sage-700 mt-3 leading-relaxed">{exp.simple_summary}</p>
          </div>
          <button
            onClick={() => speak(`${exp.headline}. ${exp.simple_summary}`, i18n.language)}
            className="shrink-0 flex items-center gap-2 text-sm px-3 py-2 rounded-lg border border-brand-500/50 text-brand-700 hover:bg-brand-500/10"
          >
            <Volume2 size={16} /> Read to me
          </button>
        </div>
        <div className="grid md:grid-cols-2 gap-5 mt-5">
          <div>
            <p className="text-sm font-semibold mb-2">Why</p>
            {exp.why_points.map((w: string, i: number) => {
              const m = w.match(/\[(\d+)\]\s*$/)
              const n = m ? Number(m[1]) : null
              return (
                <p key={i} className="text-sm text-sage-700 mb-1.5">
                  • {w.replace(/\[\d+\]\s*$/, '')}
                  {n && cites[n - 1] && <Citation n={n} c={cites[n - 1]} />}
                </p>
              )
            })}
          </div>
          <div>
            <p className="text-sm font-semibold mb-2">Risks, plainly</p>
            {exp.risks_in_plain_words.map((r: string, i: number) => (
              <p key={i} className="text-sm text-amber-800/90 mb-1.5 flex gap-1.5">
                <AlertOctagon size={14} className="mt-0.5 shrink-0" aria-hidden="true" />
                <span>{r}</span>
              </p>
            ))}
            <div className="flex flex-wrap gap-2 mt-3">
              {Object.entries(exp.glossary || {}).map(([k, v]) => (
                <span
                  key={k}
                  title={v as string}
                  className="text-[11px] px-2 py-1 rounded-lg bg-line cursor-help underline decoration-dotted"
                >
                  {k}
                </span>
              ))}
            </div>
          </div>
        </div>
        <div className="mt-5">
          <Disclosure />
        </div>
      </Card>

      <Card>
        <Eyebrow color="#15803d">Station 5 · the debate arena</Eyebrow>
        <p className="text-sm text-sage-700 mt-2 mb-4">
          <b>Judge's thesis:</b> {result.verdict.thesis}
        </p>
        <DebateArena debate={result.debate} citations={cites} winning={result.verdict.winning_side} />
        {result.verdict.what_would_change_my_mind?.length > 0 && (
          <div className="mt-4 rounded-xl border border-line p-3">
            <p className="text-xs text-sage-600 mb-1">What would change the desk's mind</p>
            {result.verdict.what_would_change_my_mind.map((x: string, i: number) => (
              <p key={i} className="text-sm">
                → {x}
              </p>
            ))}
          </div>
        )}
      </Card>

      <div className="grid lg:grid-cols-2 gap-5">
        <Card>
          <Eyebrow color="#15803d">The analyst team</Eyebrow>
          <div className="flex flex-col gap-3 mt-3">
            {result.analysts.map((a) => (
              <div key={a.kind} className="rounded-xl border border-line p-3">
                <div className="flex justify-between text-sm">
                  <b>{a.agent}</b>
                  <span
                    className={
                      a.stance === 'bullish'
                        ? 'text-green-700'
                        : a.stance === 'bearish'
                          ? 'text-red-600'
                          : 'text-sage-600'
                    }
                  >
                    {a.stance} · {'●'.repeat(a.strength)}
                    {'○'.repeat(4 - a.strength)}
                  </span>
                </div>
                <p className="text-xs text-sage-700 mt-1">{a.summary}</p>
              </div>
            ))}
          </div>
        </Card>
        <Card>
          <Eyebrow color="#a16207">
            News river · sentiment {result.sentiment.score >= 0 ? '+' : ''}
            {result.sentiment.score} ({result.sentiment.model})
          </Eyebrow>
          <div className="flex flex-col gap-1.5 mt-3 max-h-80 overflow-auto pr-1">
            {(result.sentiment_items || []).map((s, i) => (
              <motion.a
                key={i}
                href={s.url}
                target="_blank"
                rel="noreferrer"
                initial={{ opacity: 0, x: 10 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: i * 0.03 }}
                className="flex gap-3 items-center rounded-lg px-2 py-1.5 hover:bg-line/50"
                style={{
                  borderLeft: `3px solid ${s.label === 'positive' ? '#22c55e' : s.label === 'negative' ? '#ef4444' : '#52625a'}`,
                }}
              >
                <span className="font-mono text-xs w-11 text-right shrink-0">
                  {s.score > 0 ? '+' : ''}
                  {s.score.toFixed(2)}
                </span>
                <span className="text-xs text-sage-800 flex-1 line-clamp-2">{s.title}</span>
                <span className="text-[10px] text-sage-500 shrink-0 w-24 truncate text-right">{s.source}</span>
              </motion.a>
            ))}
          </div>
        </Card>
      </div>

      <div className="grid lg:grid-cols-3 gap-5">
        <Card>
          <Eyebrow color="#15803d">Verified citations · {cites.length}</Eyebrow>
          <div className="flex flex-col gap-2 mt-3 max-h-72 overflow-auto">
            {cites.map((c, i) => (
              <div key={i} className="text-xs border-b border-line/60 pb-2">
                <span className="font-bold text-green-700">[{i + 1}]</span> {c.text}
                <div className="mt-0.5">
                  <SourceLink href={c.url} label={`${c.source} · tier ${c.tier}`} />
                </div>
              </div>
            ))}
          </div>
        </Card>
        <Card>
          <Eyebrow color="#dc2626">Hallucinations caught · {result.hallucinations_caught.length}</Eyebrow>
          <div className="flex flex-col gap-2 mt-3 max-h-72 overflow-auto">
            {result.hallucinations_caught.length === 0 && (
              <p className="text-xs text-sage-500">Every claim matched its source.</p>
            )}
            {result.hallucinations_caught.map((h, i) => (
              <div key={i} className="text-xs">
                <AlertOctagon size={12} className="inline text-red-600 mr-1" />
                <span className="line-through text-sage-500">{h.text}</span>
                <p className="text-red-700/80">{h.reason}</p>
              </div>
            ))}
          </div>
        </Card>
        <Card>
          <Eyebrow color="#15803d">Kept out of the analysis</Eyebrow>
          <div className="flex flex-col gap-2 mt-3 max-h-72 overflow-auto">
            {[
              ...result.blocked.map((b): KeptOut => ({ ...b, kind: 'BLOCKED' })),
              ...result.quarantined.map((q): KeptOut => ({ ...q, kind: 'QUARANTINED' })),
            ].map((b, i) => (
              <div key={i} className="text-xs rounded-lg border border-red-500/30 p-2">
                <span className={`font-bold ${b.kind === 'BLOCKED' ? 'text-red-600' : 'text-amber-700'}`}>
                  <Ban size={11} className="inline mr-1" />
                  {b.kind}
                </span>
                <p className="text-sage-700 mt-0.5">{b.title}</p>
                <p className="text-sage-500">{(b.reasons || []).join(' · ')}</p>
              </div>
            ))}
            {result.blocked.length + result.quarantined.length === 0 && (
              <p className="text-xs text-sage-500">Nothing suspicious in this run.</p>
            )}
          </div>
          <div className="mt-3 text-[11px] text-sage-500">
            Evidence used:{' '}
            {Object.entries(result.evidence_mix || {})
              .map(([k, v]) => `${v} ${k}`)
              .join(' · ')}
          </div>
        </Card>
      </div>
      <p className="text-[11px] text-sage-400">
        Agent modes:{' '}
        {Object.entries(result.modes || {})
          .map(([k, v]) => `${k}=${v}`)
          .join(' · ')}
      </p>
    </div>
  )
}
