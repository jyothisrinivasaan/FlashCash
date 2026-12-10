import { useEffect, useMemo, useState } from 'react'
import { AnimatePresence, motion } from 'framer-motion'
import {
  BarChart3,
  Building2,
  CheckCheck,
  Gavel,
  Lightbulb,
  Globe2,
  Megaphone,
  PenLine,
  ShieldAlert,
  Swords,
  TrendingDown,
  TrendingUp,
  UserCog,
} from 'lucide-react'
import type { ProgressEvent } from '../../api'

const ORBIT = [
  { id: 'Desk Head', icon: UserCog, color: '#16a34a' },
  { id: 'Fact-Checker', icon: ShieldAlert, color: '#dc2626' },
  { id: 'Fundamental Analyst', icon: Building2, color: '#0ea5e9' },
  { id: 'Technical/Quant Analyst', icon: BarChart3, color: '#16a34a' },
  { id: 'News & Sentiment Analyst', icon: Megaphone, color: '#d97706' },
  { id: 'Macro Analyst', icon: Globe2, color: '#14b8a6' },
  { id: 'Bull', icon: TrendingUp, color: '#22c55e' },
  { id: 'Bear', icon: TrendingDown, color: '#ef4444' },
  { id: 'Skeptic', icon: Swords, color: '#0d9488' },
  { id: 'Judge', icon: Gavel, color: '#d97706' },
  { id: 'Citation Verifier', icon: CheckCheck, color: '#22c55e' },
  { id: 'Explainer', icon: PenLine, color: '#65a30d' },
]

const STEP_PROGRESS: Record<string, number> = {
  ingest: 6,
  guard: 14,
  research: 22,
  debate: 45,
  judge: 82,
  verify: 90,
  explain: 94,
  done: 100,
}

/** Turn raw pipeline events into friendly sentences. */
function narrate(e?: ProgressEvent): { title: string; sub?: string } {
  if (!e) return { title: 'Waking up the research desk…' }
  const m = e.msg
  if (e.node === 'ingest') {
    if (m.startsWith('Metric engine'))
      return {
        title: 'Running 80 health checks',
        sub: 'growth, profits, debt, valuation, who owns it, analyst views…',
      }
    if (m.startsWith('NSE filings')) return { title: 'Reading official NSE filings', sub: m }
    return { title: 'Collecting filings, news and RBI updates', sub: m }
  }
  if (e.node === 'guard')
    return e.kind === 'guard'
      ? { title: 'Rumours filtered out', sub: m }
      : { title: 'Checking every source', sub: 'spotting rumours, hype and hidden tricks before anyone reads them' }
  if (e.kind === 'ml')
    return {
      title: `Our quant model says ${Math.round(e.data.prob * 100)}%`,
      sub: 'after crunching 10 years of prices from 50 stocks',
    }
  if (e.kind === 'analyst') return { title: `${e.data.agent} thinks it's ${e.data.stance}`, sub: e.data.summary }
  if (e.node === 'research') return { title: 'The analysts are reading the evidence', sub: m }
  if (e.kind === 'debate')
    return {
      title: `${e.data.position[0].toUpperCase()}${e.data.position.slice(1)} makes a point`,
      sub: e.data.argument,
    }
  if (e.node === 'debate')
    return { title: 'The Bull and the Bear are arguing it out', sub: 'the Skeptic is checking both of them' }
  if (e.kind === 'verdict') return { title: 'The Judge has decided', sub: e.data.thesis }
  if (e.node === 'judge')
    return { title: 'The Judge is weighing who had better evidence', sub: e.msg.startsWith('Macro') ? m : undefined }
  if (e.node === 'verify') return { title: 'Double-checking every claim against its source', sub: m }
  if (e.node === 'explain') return { title: 'Writing it up in plain words' }
  if (e.node === 'done') return { title: 'Done!' }
  return { title: m }
}

export default function ResearchTheatre({ events, facts }: { events: ProgressEvent[]; facts?: string[] }) {
  const [now, setNow] = useState(() => Date.now())
  const [start] = useState(() => Date.now())
  const [factIdx, setFactIdx] = useState(0)
  useEffect(() => {
    const t = setInterval(() => setNow(Date.now()), 500)
    return () => clearInterval(t)
  }, [])
  useEffect(() => {
    const t = setInterval(() => setFactIdx((i) => i + 1), 6000)
    return () => clearInterval(t)
  }, [])

  const last = events[events.length - 1]
  const debates = events.filter((e) => e.kind === 'debate').length
  const analysts = events.filter((e) => e.kind === 'analyst').length
  const progress = useMemo(() => {
    let p = Math.max(...events.map((e) => STEP_PROGRESS[e.node] ?? 0), 2)
    if (last?.node === 'research') p = 22 + analysts * 5
    if (debates) p = Math.max(p, 45 + debates * 6)
    return Math.min(99, p)
  }, [events, last, analysts, debates])
  const elapsed = (now - start) / 1000
  const eta = progress > 8 ? Math.max(3, Math.round((elapsed / progress) * (100 - progress))) : null
  const activeId =
    last?.agent ||
    (last?.node === 'guard'
      ? 'Fact-Checker'
      : last?.node === 'ingest'
        ? 'Desk Head'
        : last?.node === 'verify'
          ? 'Citation Verifier'
          : last?.node === 'explain'
            ? 'Explainer'
            : '')
  const n = narrate(last)
  const R = 112,
    C = 2 * Math.PI * 128

  return (
    <div className="relative overflow-hidden p-5">
      <div className="grid md:grid-cols-[280px_1fr] gap-6 items-center">
        {/* orbit */}
        <div className="relative w-[280px] h-[280px] mx-auto">
          <svg viewBox="0 0 280 280" className="absolute inset-0">
            <defs>
              <linearGradient id="pg" x1="0" x2="1">
                <stop offset="0%" stopColor="#22c55e" />
                <stop offset="100%" stopColor="#14b8a6" />
              </linearGradient>
            </defs>
            <circle cx="140" cy="140" r="128" stroke="#e3e9e1" strokeWidth="6" fill="none" />
            <motion.circle
              cx="140"
              cy="140"
              r="128"
              stroke="url(#pg)"
              strokeWidth="6"
              fill="none"
              strokeLinecap="round"
              strokeDasharray={C}
              animate={{ strokeDashoffset: C * (1 - progress / 100) }}
              transition={{ duration: 0.8 }}
              transform="rotate(-90 140 140)"
            />
          </svg>
          <motion.div
            className="absolute inset-0"
            animate={{ rotate: 360 }}
            transition={{ duration: 60, repeat: Infinity, ease: 'linear' }}
          >
            {ORBIT.map((a, i) => {
              const ang = (i / ORBIT.length) * 2 * Math.PI
              const Icon = a.icon
              const on = a.id === activeId
              return (
                <motion.div
                  key={a.id}
                  className="absolute w-10 h-10 -ml-5 -mt-5 rounded-xl flex items-center justify-center border"
                  style={{
                    left: 140 + R * Math.cos(ang),
                    top: 140 + R * Math.sin(ang),
                    borderColor: a.color + (on ? 'ff' : '55'),
                    background: '#ffffff',
                  }}
                  animate={{
                    scale: on ? 1.35 : 1,
                    boxShadow: on ? `0 0 30px ${a.color}` : '0 0 0px transparent',
                    rotate: -360,
                  }}
                  transition={{ rotate: { duration: 60, repeat: Infinity, ease: 'linear' }, scale: { type: 'spring' } }}
                  title={a.id}
                >
                  <Icon size={18} color={a.color} />
                </motion.div>
              )
            })}
          </motion.div>
          <div className="absolute inset-0 flex flex-col items-center justify-center">
            <motion.div
              animate={{ scale: [1, 1.08, 1] }}
              transition={{ duration: 2, repeat: Infinity }}
              className="w-24 h-24 rounded-full bg-gradient-to-br from-brand-600 to-teal-600 ring-4 ring-white shadow-[0_0_50px_#22c55e88] flex flex-col items-center justify-center text-white"
            >
              <span className="text-2xl font-bold tabular-nums leading-none">{Math.round(progress)}%</span>
              <span className="text-[10px] text-white/85 mt-1 tabular-nums">{eta ? `~${eta}s left` : 'starting'}</span>
            </motion.div>
          </div>
        </div>
        {/* narration */}
        <div className="min-w-0">
          <p className="text-[11px] uppercase tracking-[0.25em] text-sage-500">The desk is working</p>
          <AnimatePresence mode="wait">
            <motion.div
              key={n.title}
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -10 }}
              transition={{ duration: 0.35 }}
            >
              <h3 className="text-2xl font-bold mt-2 text-gradient leading-tight">{n.title}</h3>
              {n.sub && <p className="text-sm text-sage-700 mt-2 leading-relaxed line-clamp-4">{n.sub}</p>}
            </motion.div>
          </AnimatePresence>
          <div className="flex gap-1.5 mt-5">
            {['Collect', 'Verify', 'Analyse', 'Debate', 'Judge', 'Cite-check', 'Explain'].map((s, i) => {
              const T = [6, 14, 22, 45, 82, 90, 94]
              const done = progress >= T[i]
              const current = !done && (i === 0 || progress >= T[i - 1])
              return (
                <div key={s} className="flex-1">
                  <div className="h-1.5 rounded-full bg-line overflow-hidden">
                    {done ? (
                      <div className="h-full w-full bg-gradient-to-r from-brand-500 to-teal-500" />
                    ) : current ? (
                      <motion.div
                        className="h-full w-1/2 rounded-full bg-gradient-to-r from-transparent via-brand-500 to-transparent"
                        animate={{ x: ['-100%', '200%'] }}
                        transition={{ duration: 1.4, repeat: Infinity, ease: 'easeInOut' }}
                      />
                    ) : null}
                  </div>
                  <p
                    className={`text-[10px] mt-1.5 ${
                      current ? 'text-brand-700 font-semibold' : done ? 'text-sage-700' : 'text-sage-400'
                    }`}
                  >
                    {s}
                  </p>
                </div>
              )
            })}
          </div>
          {facts && facts.length > 0 && (
            <AnimatePresence mode="wait">
              <motion.p
                key={factIdx % facts.length}
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
                className="mt-5 flex items-start gap-2.5 text-xs text-sage-700 leading-relaxed rounded-xl bg-white/70 border border-line px-3 py-2.5"
              >
                <span className="shrink-0 mt-px w-5 h-5 rounded-md bg-amber-100 text-amber-600 flex items-center justify-center">
                  <Lightbulb size={12} />
                </span>
                <span>
                  <span className="font-semibold text-sage-800">While you wait · </span>
                  {facts[factIdx % facts.length]}
                </span>
              </motion.p>
            </AnimatePresence>
          )}
        </div>
      </div>
    </div>
  )
}
