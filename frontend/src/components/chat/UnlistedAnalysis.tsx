import { useEffect, useState } from 'react'
import { AnimatePresence, motion } from 'framer-motion'
import { useTranslation } from 'react-i18next'
import {
  AlertOctagon,
  BadgeCheck,
  Gavel,
  Loader2,
  SearchX,
  ShieldCheck,
  Swords,
  TrendingDown,
  TrendingUp,
  Volume2,
} from 'lucide-react'
import { api, streamRun, type ProgressEvent } from '../../api'
import { speak } from '../../i18n'
import Citation from '../Citation'
import { SourceLink } from '../ui'
import type { UnlistedResult } from '../../types'

const SIDE = {
  bull: { color: '#22c55e', icon: TrendingUp, label: 'Bull', align: 'self-start' },
  bear: { color: '#ef4444', icon: TrendingDown, label: 'Bear', align: 'self-end' },
  skeptic: { color: '#0d9488', icon: Swords, label: 'Skeptic', align: 'self-center' },
} as const
const RISK = { low: ['#22c55e', 1], medium: ['#d97706', 2], high: ['#f97316', 3], very_high: ['#ef4444', 4] } as Record<
  string,
  [string, number]
>
const STEPS = [
  ['ingest', 'Proof & search'],
  ['guard', 'Verify'],
  ['research', 'Sentiment'],
  ['debate', 'Debate'],
  ['judge', 'Judge'],
  ['verify', 'Cite-check'],
  ['done', 'Done'],
] as const

/** Investigation of a company not listed on NSE: proof → verified news → debate → risk verdict. */
export default function UnlistedAnalysis({ runId, name }: { runId: string; name: string }) {
  const { i18n } = useTranslation()
  const [events, setEvents] = useState<ProgressEvent[]>([])
  const [result, setResult] = useState<UnlistedResult | null>(null)
  const [error, setError] = useState<string | null>(null)
  useEffect(
    () =>
      streamRun(
        runId,
        (e) => setEvents((x) => [...x, e]),
        async (status) => {
          const r = await api.run<UnlistedResult>(runId)
          if (status === 'done' && r.result) setResult(r.result)
          else
            setError(
              `The investigation stopped: ${r.events?.[r.events.length - 1]?.msg ?? 'unknown error'}. Please try again.`,
            )
        },
      ),
    [runId],
  )

  const reached = new Set(events.map((e) => e.node))
  const current = events[events.length - 1]
  const proof = events.find((e) => e.kind === 'proof')?.data
  const guard = events.find((e) => e.kind === 'guard')?.data
  const debate = events.filter((e) => e.kind === 'debate').map((e) => e.data)
  const running = !result && !error
  const v = result?.verdict
  const cites = result?.citations ?? []
  const [rc, rn] = v ? RISK[v.risk_level] : ['#6b7a70', 0]

  return (
    <div className="rounded-2xl border border-line bg-panel/70 overflow-hidden">
      <div className="flex items-center gap-1 px-4 pt-3 pb-2 overflow-x-auto">
        <span className="text-xs font-bold mr-2 shrink-0">{name}</span>
        {STEPS.map(([id, label]) => {
          const active = running && current?.node === id
          return (
            <span
              key={id}
              className={`shrink-0 text-[10px] px-2 py-0.5 rounded-full border ${active ? 'border-brand-300 text-brand-700 bg-brand-500/15' : reached.has(id) ? 'border-emerald-700 text-green-700' : 'border-line text-sage-400'}`}
            >
              {active && <Loader2 size={9} className="inline animate-spin mr-1" />}
              {label}
            </span>
          )
        })}
      </div>
      {running && current && (
        <p className="px-4 pb-2 text-[11px] text-sage-600 truncate">
          {current.agent ? `${current.agent}: ` : ''}
          {current.msg}
        </p>
      )}

      <div className="px-4 pb-4 flex flex-col gap-3">
        {/* proof */}
        {proof && (
          <motion.div
            initial={{ opacity: 0, y: 6 }}
            animate={{ opacity: 1, y: 0 }}
            className="rounded-xl border border-teal-700/50 bg-teal-700/5 p-3 flex gap-3 items-start"
          >
            <SearchX className="text-teal-700 shrink-0" size={20} />
            <div>
              <p className="text-sm font-semibold">Proof: not listed on NSE</p>
              <p className="text-xs text-sage-700">
                Searched all <b>{proof.checked.toLocaleString()}</b> companies in NSE's official list of listed
                equities: no match for "{name}". Its shares can't be bought on the exchange.
              </p>
              <SourceLink href={proof.url} label="NSE official equity list (EQUITY_L.csv)" />
            </div>
          </motion.div>
        )}
        {guard && (
          <p className="text-[11px] text-sage-600">
            <ShieldCheck size={11} className="inline text-green-700 mr-1" />
            {guard.accepted} verified evidence items · {guard.quarantined.length} kept out as unverified ·{' '}
            {guard.blocked.length} blocked
          </p>
        )}

        {/* news evidence wall */}
        {result && result.news.length > 0 && (
          <div className="rounded-xl bg-canvas/40 p-3">
            <p className="text-[10px] uppercase tracking-widest text-sage-500 mb-2">
              Evidence: news, last 90 days ({result.sentiment.model} sentiment {result.sentiment.score >= 0 ? '+' : ''}
              {result.sentiment.score})
            </p>
            <div className="flex flex-col gap-1 max-h-60 overflow-auto pr-1">
              {result.news.map((n, i) => (
                <a
                  key={i}
                  href={n.url}
                  target="_blank"
                  rel="noreferrer"
                  className={`flex gap-2 items-center rounded-lg px-2 py-1 hover:bg-line/50 ${n.status !== 'accepted' ? 'opacity-50' : ''}`}
                  style={{
                    borderLeft: `3px solid ${n.label === 'positive' ? '#22c55e' : n.label === 'negative' ? '#ef4444' : '#52625a'}`,
                  }}
                >
                  <span className="font-mono text-[11px] w-10 text-right shrink-0">
                    {n.score > 0 ? '+' : ''}
                    {n.score.toFixed(2)}
                  </span>
                  <span className="text-[12px] text-sage-800 flex-1 line-clamp-1">{n.title}</span>
                  <span className="text-[10px] text-sage-500 shrink-0 w-28 truncate text-right">
                    {n.source}
                    {n.status !== 'accepted' ? ' · unverified' : ''}
                  </span>
                </a>
              ))}
            </div>
          </div>
        )}

        {/* debate */}
        {debate.length > 0 && (
          <div className="flex flex-col gap-2 rounded-xl bg-canvas/40 p-3">
            <p className="text-[10px] uppercase tracking-widest text-sage-500">Live debate</p>
            <AnimatePresence initial={false}>
              {debate.map((t, i) => {
                const S = SIDE[t.position]
                const Icon = S.icon
                return (
                  <motion.div
                    key={i}
                    initial={{ opacity: 0, scale: 0.95 }}
                    animate={{ opacity: 1, scale: 1 }}
                    className={`${S.align} max-w-[85%] rounded-2xl border px-3 py-2`}
                    style={{ borderColor: S.color + '66', background: S.color + '10' }}
                  >
                    <p className="text-[10px] font-bold flex items-center gap-1" style={{ color: S.color }}>
                      <Icon size={11} /> {S.label}{' '}
                      <span className="text-sage-500 font-normal">
                        evidence {'●'.repeat(t.strength)}
                        {'○'.repeat(4 - t.strength)}
                      </span>
                    </p>
                    <p className="text-[12px] text-sage-800 leading-snug mt-0.5">{t.argument}</p>
                  </motion.div>
                )
              })}
            </AnimatePresence>
          </div>
        )}
        {error && <p className="text-sm text-red-600">{error}</p>}

        {/* verdict */}
        {v && (
          <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="flex flex-col gap-3">
            <div className="flex flex-wrap items-center gap-6">
              <div>
                <p className="text-[11px] text-sage-600">Risk for a first-time investor</p>
                <div className="flex gap-1 mt-1">
                  {[1, 2, 3, 4].map((k) => (
                    <motion.span
                      key={k}
                      initial={{ scaleY: 0 }}
                      animate={{ scaleY: 1 }}
                      transition={{ delay: k * 0.1 }}
                      className="w-6 h-8 rounded"
                      style={{ background: k <= rn ? rc : '#273244' }}
                    />
                  ))}
                </div>
                <p className="text-lg font-extrabold mt-1" style={{ color: rc }}>
                  {v.risk_level.replace('_', ' ').toUpperCase()}
                </p>
              </div>
              <div>
                <p className="text-[11px] text-sage-600">Evidence quality</p>
                <p className="text-lg font-bold">{v.evidence_quality}</p>
              </div>
              <div>
                <p className="text-[11px] text-sage-600">Buy on the exchange?</p>
                <p className="text-lg font-bold">
                  {v.can_retail_buy_on_exchange ? (
                    <span className="text-green-700">Yes</span>
                  ) : (
                    <span className="text-red-600">No: not listed</span>
                  )}
                </p>
              </div>
            </div>
            <p className="text-sm font-semibold">{v.headline}</p>
            <p className="text-[13px] text-sage-700 leading-relaxed">
              <Gavel size={12} className="inline text-amber-700 mr-1" />
              {v.thesis}
            </p>
            {v.key_claims?.length > 0 && (
              <div className="flex flex-col gap-1">
                {v.key_claims.map((c, i) => {
                  const k = cites.findIndex((x) => x.doc_id.split('#')[0] === c.doc_id.split('#')[0])
                  return (
                    <p key={i} className={`text-[12px] ${k >= 0 ? 'text-sage-700' : 'text-sage-500 line-through'}`}>
                      • {c.text}
                      {k >= 0 && <Citation n={k + 1} c={cites[k]} />}
                    </p>
                  )
                })}
              </div>
            )}
            <p className="text-[12px] text-amber-800/90 rounded-lg bg-amber-500/5 border border-amber-500/30 px-3 py-2 flex gap-1.5">
              <AlertOctagon size={13} className="mt-0.5 shrink-0" aria-hidden="true" />
              <span>{result.unlisted_risks}</span>
            </p>
            {v.what_would_change_my_mind?.length > 0 && (
              <div className="text-[12px] text-sage-600">
                What would change this view: {v.what_would_change_my_mind.join(' · ')}
              </div>
            )}
            <div className="flex flex-wrap gap-2 text-[11px] text-sage-500">
              <span>
                <BadgeCheck size={11} className="inline" /> {cites.length} citations verified
              </span>
              <span>✂ {result.hallucinations_caught.length} unsupported claims removed</span>
            </div>
            <button
              onClick={() => speak(`${v.headline}. ${v.thesis}`, i18n.language)}
              className="self-start text-xs px-3 py-1.5 rounded-lg border border-line hover:border-sage-500 flex items-center gap-1"
            >
              <Volume2 size={12} /> Read to me
            </button>
            <p className="text-[10px] text-sage-400">Research & education · paper trading.</p>
          </motion.div>
        )}
      </div>
    </div>
  )
}
