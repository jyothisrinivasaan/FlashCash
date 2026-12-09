import { useEffect, useMemo, useState } from 'react'
import { AnimatePresence, motion } from 'framer-motion'
import { useNavigate } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { ArrowUpRight, Gavel, Swords, TrendingDown, TrendingUp, Volume2 } from 'lucide-react'
import { api, pct, streamRun, type ProgressEvent } from '../../api'
import { speak } from '../../i18n'
import Citation from '../Citation'
import Compass from '../Compass'
import RoadAhead from '../RoadAhead'
import { SourceLink } from '../ui'
import ResearchTheatre from './ResearchTheatre'
import CompanyStory from './CompanyStory'
import KeyMetricsExplained from './KeyMetricsExplained'
import Memo from './Memo'

const SIDE = {
  bull: { color: '#22c55e', icon: TrendingUp, label: 'Bull', align: 'self-start' },
  bear: { color: '#dc2626', icon: TrendingDown, label: 'Bear', align: 'self-end' },
  skeptic: { color: '#0d9488', icon: Swords, label: 'Skeptic', align: 'self-center' },
} as const

function Dots({ p, color }: { p: number; color: string }) {
  const n = Math.round(p * 100)
  return (
    <div className="grid grid-cols-10 gap-[3px] w-fit">
      {Array.from({ length: 100 }, (_, i) => (
        <motion.span
          key={i}
          initial={{ scale: 0 }}
          animate={{ scale: 1 }}
          transition={{ delay: i * 0.005 }}
          className="w-2 h-2 rounded-full"
          style={{ background: i < n ? color : '#ffffff14' }}
        />
      ))}
    </div>
  )
}

function DebateBubbles({ debate }: { debate: any[] }) {
  return (
    <div className="flex flex-col gap-2.5">
      <AnimatePresence initial={false}>
        {debate.map((t: any, i: number) => {
          const S = SIDE[t.position as keyof typeof SIDE]
          const Icon = S.icon
          return (
            <motion.div
              key={i}
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              className={`${S.align} max-w-[88%] rounded-2xl px-4 py-2.5`}
              style={{ background: S.color + '12', boxShadow: `inset 0 0 0 1px ${S.color}33` }}
            >
              <p className="text-[10px] font-semibold flex items-center gap-1 tracking-wide" style={{ color: S.color }}>
                <Icon size={11} /> {S.label.toUpperCase()} · R{t.round}
                <span className="text-white/30 ml-1">
                  {'●'.repeat(t.strength)}
                  {'○'.repeat(4 - t.strength)}
                </span>
              </p>
              <p className="text-[13.5px] text-white/85 leading-relaxed mt-1">{t.argument}</p>
            </motion.div>
          )
        })}
      </AnimatePresence>
    </div>
  )
}

type Tab = 'answer' | 'memo' | 'company' | 'numbers' | 'debate' | 'road' | 'proof'

/** One answer = one card. Live research theatre while running, then tabs. */
export default function LiveAnalysis({
  runId,
  symbol,
  compact = false,
  feedDocId,
}: {
  runId: string
  symbol: string
  compact?: boolean
  feedDocId?: string
}) {
  const nav = useNavigate()
  const { i18n } = useTranslation()
  const [events, setEvents] = useState<ProgressEvent[]>([])
  const [result, setResult] = useState<any>(null)
  const [error, setError] = useState<string | null>(null)
  const [story, setStory] = useState<any>(null)
  const [metrics, setMetrics] = useState<any>(null)
  const [tab, setTab] = useState<Tab>('company')

  useEffect(
    () =>
      streamRun(
        runId,
        (e) => setEvents((x) => [...x, e]),
        async (status) => {
          const r = await api.run(runId)
          if (status === 'done' && r.result) {
            setResult(r.result)
            setTab('answer')
          } else setError(r.events?.[r.events.length - 1]?.msg ?? 'run failed')
        },
      ),
    [runId],
  )
  useEffect(() => {
    if (compact) return
    api
      .company(symbol)
      .then(setStory)
      .catch(() => {})
    api
      .metrics(symbol)
      .then(setMetrics)
      .catch(() => {})
  }, [symbol, compact])

  const debate = events.filter((e) => e.kind === 'debate').map((e) => e.data)
  const running = !result && !error
  const facts = useMemo(
    () =>
      !metrics
        ? []
        : metrics.metrics
            .filter((m: any) => m.flag && m.display && !m.display.startsWith('—'))
            .slice(0, 10)
            .map((m: any) => `${m.name}: ${m.display.split(' · ')[0]}. ${m.why}`),
    [metrics],
  )

  const feedInfo =
    result && feedDocId
      ? result.blocked.find((b: any) => b.doc_id === feedDocId) ||
        result.quarantined.find((q: any) => q.doc_id === feedDocId)
      : null
  const feedStatus =
    result && feedDocId
      ? result.blocked.find((b: any) => b.doc_id === feedDocId)
        ? 'blocked'
        : feedInfo
          ? 'quarantined'
          : 'accepted'
      : null
  const p = result?.final_prob
  const color = p == null ? '#6b7a70' : p >= 0.55 ? '#22c55e' : p <= 0.45 ? '#dc2626' : '#d97706'
  const cites = result?.citations ?? []
  const pillars = metrics
    ? Object.fromEntries(Object.entries(metrics.pillars).map(([k, v]: any) => [k, v.score]))
    : undefined
  const strength = result
    ? Math.min(
        1,
        (result.analysts.reduce((a: number, x: any) => a + x.strength, 0) / (4 * Math.max(1, result.analysts.length))) *
          0.7 +
          Math.min(1, cites.length / 30) * 0.3,
      )
    : 0

  if (compact) {
    return (
      <div className="rounded-2xl bg-white/[0.03] ring-1 ring-white/[0.07] px-4 py-3 flex flex-wrap items-center gap-3">
        <b className="text-sm">{symbol}</b>
        {running && (
          <span className="text-xs text-white/50 flex items-center gap-2">
            <span className="w-20 h-1 rounded-full shimmer" />{' '}
            {events[events.length - 1]?.msg?.slice(0, 70) ?? 'starting…'}
          </span>
        )}
        {feedStatus && (
          <span
            className={`text-xs font-semibold px-2 py-0.5 rounded-full ${feedStatus === 'blocked' ? 'bg-red-500/15 text-red-300' : feedStatus === 'quarantined' ? 'bg-amber-500/15 text-amber-200' : 'bg-emerald-500/15 text-emerald-300'}`}
          >
            {feedStatus === 'blocked'
              ? 'Rejected'
              : feedStatus === 'quarantined'
                ? 'Unverified · kept out'
                : 'Verified · used'}
          </span>
        )}
        {feedInfo?.reasons && <span className="text-[11px] text-white/45">{feedInfo.reasons.join(' · ')}</span>}
        {result && (
          <span className="text-sm ml-auto tabular-nums">
            {result.previous ? <span className="text-white/40">{pct(result.previous.final_prob)} → </span> : ''}
            <b style={{ color }}>{pct(p)}</b>
          </span>
        )}
        {(result?.verdict.shock_adjustments || []).map((s: any, i: number) => (
          <p key={i} className="w-full text-xs text-amber-200/90">
            ⚡ {s.reason}
          </p>
        ))}
        {feedInfo?.evidence?.[0] && (
          <p className="w-full text-[11px] font-mono text-red-200/70 line-clamp-2">"{feedInfo.evidence[0]}"</p>
        )}
        {error && <span className="text-xs text-red-400">{error}</span>}
      </div>
    )
  }

  const TABS: [Tab, string, boolean][] = [
    ['answer', 'Answer', !!result],
    ['memo', 'Research memo', !!result],
    ['company', 'Company', true],
    ['numbers', 'Key numbers', true],
    ['debate', 'Debate', debate.length > 0],
    ['road', 'Road ahead', true],
    ['proof', 'Proof', !!result],
  ]

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      className={`rounded-3xl bg-white/[0.025] ring-1 ring-white/[0.07] overflow-hidden ${result ? 'glow-border' : ''}`}
    >
      {/* header */}
      <div className="flex items-center gap-3 px-5 pt-4">
        <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-violet-500 to-cyan-400 flex items-center justify-center font-black">
          {(story?.name || symbol)[0]}
        </div>
        <div className="min-w-0">
          <p className="font-semibold leading-tight truncate">{story?.name || symbol}</p>
          <p className="text-[11px] text-white/40">
            {symbol}
            {story?.sector ? ` · ${story.sector}` : ''}
          </p>
        </div>
        <div className="ml-auto text-right">
          {result ? (
            <>
              <p className="text-2xl font-black tabular-nums leading-none" style={{ color }}>
                {pct(p)}
              </p>
              <p className="text-[10px] text-white/40">beat NIFTY · 4 wks</p>
            </>
          ) : (
            <span className="text-[11px] px-2.5 py-1 rounded-full bg-violet-500/15 text-violet-200">researching…</span>
          )}
        </div>
      </div>

      {/* live theatre */}
      {running && <ResearchTheatre events={events} facts={facts} />}

      {/* tabs */}
      <div className="flex gap-1 px-4 mt-1 overflow-x-auto border-b border-white/[0.06]">
        {TABS.filter(([, , on]) => on).map(([id, label]) => (
          <button
            key={id}
            onClick={() => setTab(id)}
            className={`relative text-[13px] px-3 py-2.5 shrink-0 ${tab === id ? 'text-white' : 'text-white/45 hover:text-white/80'}`}
          >
            {label}
            {id === 'debate' && running && (
              <span className="ml-1 inline-block w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
            )}
            {tab === id && (
              <motion.span
                layoutId={`tab-${runId}`}
                className="absolute left-2 right-2 -bottom-px h-0.5 rounded-full bg-gradient-to-r from-violet-400 to-cyan-300"
              />
            )}
          </button>
        ))}
      </div>

      <AnimatePresence mode="wait">
        <motion.div
          key={tab}
          initial={{ opacity: 0, y: 6 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0 }}
          transition={{ duration: 0.18 }}
        >
          {tab === 'answer' && result && (
            <div className="p-5 flex flex-col gap-5">
              <div>
                <h3 className="text-xl md:text-[22px] font-semibold leading-snug tracking-tight">
                  {result.explanation.headline}
                </h3>
                <p className="text-[15px] text-white/70 mt-2 leading-relaxed">{result.explanation.simple_summary}</p>
              </div>
              <div className="flex flex-wrap items-center gap-8">
                <Compass prob={p} strength={strength} pillars={pillars} size={160} />
                <div className="flex flex-col gap-3">
                  <Dots p={p} color={color} />
                  <p className="text-xs text-white/50 max-w-[220px]">
                    {Math.round(p * 100)} of 100 similar situations beat the market. Quant model{' '}
                    {pct(result.ml.prob_beat_index, 1)}, adjusted by the Judge.
                  </p>
                </div>
              </div>
              {(result.verdict.shock_adjustments || []).map((s: any, i: number) => (
                <p key={i} className="text-sm text-amber-200/90">
                  ⚡ {s.event}: {s.reason}.
                </p>
              ))}
              <div className="flex flex-col gap-1.5">
                <p className="text-[11px] uppercase tracking-[0.2em] text-white/35">Why, with proof</p>
                {result.explanation.why_points.map((w: string, i: number) => {
                  const m = w.match(/\[(\d+)\]\s*$/)
                  const n = m ? Number(m[1]) : null
                  return (
                    <p key={i} className="text-[14px] text-white/85 leading-relaxed">
                      {w.replace(/\[\d+\]\s*$/, '')}
                      {n && cites[n - 1] && <Citation n={n} c={cites[n - 1]} />}
                    </p>
                  )
                })}
              </div>
              <p className="text-[13.5px] text-white/70 leading-relaxed">
                <Gavel size={13} className="inline text-amber-300 mr-1.5 -mt-0.5" />
                {result.verdict.thesis}
              </p>
              <div className="flex flex-col gap-1">
                <p className="text-[11px] uppercase tracking-[0.2em] text-white/35">Risks</p>
                {result.explanation.risks_in_plain_words.map((r: string, i: number) => (
                  <p key={i} className="text-[13.5px] text-amber-100/80">
                    {r}
                  </p>
                ))}
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <button
                  onClick={() =>
                    speak(`${result.explanation.headline}. ${result.explanation.simple_summary}`, i18n.language)
                  }
                  className="text-xs px-3.5 py-2 rounded-full bg-white/[0.06] hover:bg-white/[0.1] flex items-center gap-1.5"
                >
                  <Volume2 size={13} /> Listen
                </button>
                <button
                  onClick={() => setTab('proof')}
                  className="text-xs px-3.5 py-2 rounded-full bg-white/[0.06] hover:bg-white/[0.1]"
                >
                  {cites.length} sources checked
                </button>
                <button
                  onClick={() => nav(`/desk/${encodeURIComponent(symbol)}`)}
                  className="text-xs px-3.5 py-2 rounded-full bg-white text-black font-semibold ml-auto flex items-center gap-1"
                >
                  Full report <ArrowUpRight size={13} />
                </button>
              </div>
              <p className="text-[10px] text-white/25">
                Education, not investment advice · probabilities, not promises
              </p>
            </div>
          )}
          {tab === 'memo' && result && <Memo runId={result.run_id} />}
          {tab === 'company' && <CompanyStory s={story} />}
          {tab === 'numbers' &&
            (metrics ? (
              <KeyMetricsExplained metrics={metrics.metrics} />
            ) : (
              <div className="p-5">
                <div className="h-40 rounded-xl shimmer" />
              </div>
            ))}
          {tab === 'debate' && (
            <div className="p-5">
              <DebateBubbles debate={result ? result.debate : debate} />
            </div>
          )}
          {tab === 'road' && (
            <div className="p-4">
              <RoadAhead symbol={symbol} />
            </div>
          )}
          {tab === 'proof' && result && (
            <div className="p-5 grid md:grid-cols-2 gap-5">
              <div>
                <p className="text-[11px] uppercase tracking-[0.2em] text-white/35 mb-2">
                  {cites.length} claims matched to sources
                </p>
                <div className="flex flex-col gap-2 max-h-80 overflow-auto pr-1">
                  {cites.map((c: any, i: number) => (
                    <div key={i} className="text-[12.5px]">
                      <span className="text-emerald-300 font-semibold">[{i + 1}]</span>{' '}
                      <span className="text-white/80">{c.text}</span>
                      <div>
                        <SourceLink href={c.url} label={`${c.source} · tier ${c.tier}`} />
                      </div>
                    </div>
                  ))}
                </div>
              </div>
              <div className="flex flex-col gap-4">
                <div>
                  <p className="text-[11px] uppercase tracking-[0.2em] text-white/35 mb-2">
                    {result.hallucinations_caught.length} unsupported claims removed
                  </p>
                  {result.hallucinations_caught.slice(0, 5).map((h: any, i: number) => (
                    <p key={i} className="text-[12px] text-white/40">
                      <s>{h.text}</s> <span className="text-red-300/70">· {h.reason}</span>
                    </p>
                  ))}
                </div>
                <div>
                  <p className="text-[11px] uppercase tracking-[0.2em] text-white/35 mb-2">Kept out of the analysis</p>
                  {[
                    ...result.blocked.map((b: any) => ({ ...b, k: 'Rejected' })),
                    ...result.quarantined.map((q: any) => ({ ...q, k: 'Unverified' })),
                  ]
                    .slice(0, 6)
                    .map((b: any, i: number) => (
                      <p key={i} className="text-[12px] text-white/60">
                        <span className={b.k === 'Rejected' ? 'text-red-300' : 'text-amber-200'}>{b.k}</span> ·{' '}
                        {b.title} <span className="text-white/30">({(b.reasons || []).join(', ')})</span>
                      </p>
                    ))}
                  {result.blocked.length + result.quarantined.length === 0 && (
                    <p className="text-[12px] text-white/40">Nothing suspicious this time.</p>
                  )}
                </div>
              </div>
            </div>
          )}
        </motion.div>
      </AnimatePresence>
      {error && <p className="px-5 pb-4 text-sm text-red-400">{error}</p>}
    </motion.div>
  )
}
