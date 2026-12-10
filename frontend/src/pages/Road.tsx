import { useEffect, useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { AnimatePresence, motion } from 'framer-motion'
import { api } from '../api'
import type { MacroTile } from '../types'
import { useNavigate } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import {
  Banknote,
  Check,
  Brain,
  CloudLightning,
  FileText,
  Filter,
  GraduationCap,
  Hourglass,
  PieChart,
  Scale,
  Swords,
  UserRound,
} from 'lucide-react'
import { visited } from '../progress'
import RoadLandscape from '../components/RoadLandscape'

// Stations along the road. x/y are positions in a 1000 x 1400 SVG viewBox.
const STATIONS = [
  { id: 's0', to: '/time-machine', icon: Banknote, color: '#16a34a', x: 360, y: 110 },
  { id: 's1', to: '/time-machine', icon: Hourglass, color: '#16a34a', x: 640, y: 220 },
  { id: 's2', to: '/know-yourself', icon: UserRound, color: '#16a34a', x: 370, y: 360 },
  { id: 's3', to: '/desk', icon: Brain, color: '#0ea5e9', x: 650, y: 480 },
  { id: 's4', to: '/desk', icon: FileText, color: '#0ea5e9', x: 355, y: 610 },
  { id: 's5', to: '/desk', icon: Swords, color: '#0ea5e9', x: 645, y: 740 },
  { id: 's6', to: '/desk', icon: Scale, color: '#0ea5e9', x: 365, y: 870 },
  { id: 's7', to: '/noise', icon: Filter, color: '#dc2626', x: 640, y: 990 },
  { id: 's8', to: '/portfolio', icon: PieChart, color: '#d97706', x: 360, y: 1110 },
  { id: 's9', to: '/portfolio', icon: CloudLightning, color: '#d97706', x: 650, y: 1220 },
  { id: 's10', to: '/judge', icon: GraduationCap, color: '#16a34a', x: 500, y: 1285 },
]

// A smooth winding road through all stations (Catmull-Rom -> cubic Bezier).
function roadPath() {
  const p = STATIONS
  let d = `M ${p[0].x} ${p[0].y}`
  for (let i = 0; i < p.length - 1; i++) {
    const p0 = p[Math.max(0, i - 1)],
      p1 = p[i],
      p2 = p[i + 1],
      p3 = p[Math.min(p.length - 1, i + 2)]
    const c1x = p1.x + (p2.x - p0.x) / 6,
      c1y = p1.y + (p2.y - p0.y) / 6
    const c2x = p2.x - (p3.x - p1.x) / 6,
      c2y = p2.y - (p3.y - p1.y) / 6
    d += ` C ${c1x} ${c1y}, ${c2x} ${c2y}, ${p2.x} ${p2.y}`
  }
  return d
}

export default function Road() {
  const { t } = useTranslation()
  const nav = useNavigate()
  const seen = visited()
  const d = roadPath()
  const progress = STATIONS.filter((s) => seen.has(s.id)).length / STATIONS.length
  const nextId = STATIONS.find((s) => !seen.has(s.id))?.id
  const travelled = Math.max(progress, 0.04)

  return (
    <div className="relative overflow-hidden">
      {/* hero */}
      <section className="mx-auto max-w-[1320px] px-4 pt-9 pb-5 flex flex-wrap items-end gap-6">
        <div className="min-w-0">
          <p className="text-[12px] font-medium text-green-700">{t('road')}</p>
          <h1 className="text-3xl md:text-[34px] font-bold tracking-tight leading-tight">{t('tagline')}</h1>
          <p className="text-sage-600 mt-1 max-w-2xl">
            Eleven short stops. Each lets you <em className="not-italic font-semibold text-ink">feel</em> a part of
            investing, with real market data and an AI desk that cites every claim.
          </p>
        </div>
      </section>

      {/* the road, with side panels filling the space on wide screens */}
      <JourneyBand seen={seen} />
      <div className="mx-auto max-w-[1320px] px-4 grid xl:grid-cols-[minmax(0,1fr)_300px] gap-6 items-start">
        <section className="relative w-full mb-16 rounded-[28px] overflow-hidden ring-1 ring-black/[0.06] shadow-[0_30px_60px_-40px_#0f2e2266]">
          <svg viewBox="0 0 1000 1420" className="w-full h-auto">
            <defs>
              <linearGradient id="roadGrad" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#22c55e" />
                <stop offset="35%" stopColor="#3b82f6" />
                <stop offset="60%" stopColor="#ef4444" />
                <stop offset="100%" stopColor="#d97706" />
              </linearGradient>
              <filter id="glow">
                <feGaussianBlur stdDeviation="6" result="b" />
                <feMerge>
                  <feMergeNode in="b" />
                  <feMergeNode in="SourceGraphic" />
                </feMerge>
              </filter>
            </defs>
            <RoadLandscape />
            {/* road body */}
            <path d={d} fill="none" stroke="#d6c4a0" strokeWidth={48} strokeLinecap="round" />
            <path d={d} fill="none" stroke="#efe3c7" strokeWidth={42} strokeLinecap="round" />
            {/* centre line */}
            <motion.path
              d={d}
              fill="none"
              stroke="#ffffff"
              strokeWidth={2}
              strokeDasharray="12 14"
              opacity={0.9}
              animate={{ strokeDashoffset: [0, -52] }}
              transition={{ duration: 3, ease: 'linear', repeat: Infinity }}
            />
            {/* travelled glow */}
            <motion.path
              d={d}
              fill="none"
              stroke="url(#roadGrad)"
              strokeWidth={4}
              strokeLinecap="round"
              filter="url(#glow)"
              initial={{ pathLength: 0 }}
              animate={{ pathLength: travelled }}
              transition={{ duration: 2, ease: 'easeInOut' }}
            />
            {/* light flowing along the travelled part */}
            <mask id="travelled">
              <motion.path
                d={d}
                fill="none"
                stroke="#fff"
                strokeWidth={14}
                strokeLinecap="round"
                initial={{ pathLength: 0 }}
                animate={{ pathLength: travelled }}
                transition={{ duration: 2, ease: 'easeInOut' }}
              />
            </mask>
            <path
              d={d}
              fill="none"
              stroke="#ffffff"
              strokeWidth={3}
              strokeLinecap="round"
              pathLength={100}
              strokeDasharray="0.6 3.4"
              mask="url(#travelled)"
              className="road-flow"
              opacity={0.95}
            />
            {/* a soft light that travels from the start to where you are now */}
            <g className="road-traveller">
              <circle r={13} fill="#22c55e" opacity={0.22} />
              <circle r={6} fill="#ffffff" stroke="#16a34a" strokeWidth={2.5} />
              <animateMotion
                dur={`${2.5 + travelled * 4}s`}
                repeatCount="indefinite"
                path={d}
                keyPoints={`0;${travelled};${travelled}`}
                keyTimes="0;0.8;1"
                calcMode="linear"
              />
              <animate
                attributeName="opacity"
                values="0;1;1;0"
                keyTimes="0;0.1;0.75;1"
                dur={`${2.5 + travelled * 4}s`}
                repeatCount="indefinite"
              />
            </g>
          </svg>

          {/* station markers (HTML over SVG so they are accessible buttons) */}
          <div className="absolute inset-0">
            {STATIONS.map((s, i) => {
              const Icon = s.icon
              const done = seen.has(s.id)
              const left = s.x / 10
              const isNext = s.id === nextId
              return (
                <motion.button
                  key={s.id}
                  onClick={() => nav(s.to)}
                  initial={{ opacity: 0, scale: 0.6 }}
                  whileInView={{ opacity: 1, scale: 1 }}
                  viewport={{ once: true }}
                  transition={{ delay: 0.05 * i, type: 'spring', stiffness: 180 }}
                  className="absolute -translate-x-1/2 -translate-y-1/2 group"
                  style={{ left: `calc(${left}% )`, top: `${(s.y / 1420) * 100}%` }}
                  aria-label={`${t(s.id)}: ${t(s.id + 'd')}`}
                >
                  {isNext && (
                    <motion.span
                      aria-hidden
                      className="absolute left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 w-14 h-14 rounded-2xl"
                      style={{ boxShadow: `0 0 0 2px ${s.color}` }}
                      animate={{ scale: [1, 1.35], opacity: [0.7, 0] }}
                      transition={{ duration: 1.8, repeat: Infinity, ease: 'easeOut' }}
                    />
                  )}
                  <span
                    className="relative flex items-center justify-center w-14 h-14 rounded-2xl bg-white ring-1 ring-black/5 shadow-[0_8px_24px_-10px_#0f2e2259] transition group-hover:-translate-y-0.5 group-hover:shadow-[0_14px_30px_-12px_#0f2e2266]"
                    style={{ boxShadow: done ? `0 0 0 2px ${s.color}, 0 8px 24px -10px ${s.color}88` : undefined }}
                  >
                    <span className="absolute inset-1.5 rounded-xl" style={{ background: `${s.color}12` }} />
                    <Icon size={24} color={s.color} className="relative" />
                    <span
                      className="absolute -top-1.5 -right-1.5 text-[10px] font-bold rounded-full w-5 h-5 flex items-center justify-center ring-2 ring-white"
                      style={{
                        background: done ? s.color : '#ffffff',
                        color: done ? '#ffffff' : s.color,
                        boxShadow: done ? undefined : `inset 0 0 0 1.5px ${s.color}`,
                      }}
                    >
                      {done ? '✓' : i}
                    </span>
                  </span>
                  {/* label card sits OUTWARD, away from the road, so nothing overlaps */}
                  <span
                    className={`absolute whitespace-nowrap rounded-xl bg-white/95 backdrop-blur px-3 py-2 ring-1 ring-black/5 shadow-sm transition group-hover:ring-black/10 ${
                      s.x === 500
                        ? 'top-full mt-3 left-1/2 -translate-x-1/2 text-center'
                        : s.x < 500
                          ? 'right-full mr-4 top-1/2 -translate-y-1/2 text-right'
                          : 'left-full ml-4 top-1/2 -translate-y-1/2 text-left'
                    }`}
                  >
                    {isNext && (
                      <span
                        className="block text-[10px] font-semibold uppercase tracking-[0.12em] mb-0.5"
                        style={{ color: s.color }}
                      >
                        Up next
                      </span>
                    )}
                    <span className="block text-[14.5px] font-semibold text-ink leading-tight">{t(s.id)}</span>
                    <span className="block text-[12px] text-sage-600 mt-0.5">{t(s.id + 'd')}</span>
                  </span>
                </motion.button>
              )
            })}
          </div>
        </section>
        <MarketRail />
      </div>
    </div>
  )
}

const CHAPTERS = [
  { title: 'Learn the basics', ids: ['s0', 's1', 's2'], color: '#16a34a', icon: Banknote },
  { title: 'Research a company', ids: ['s3', 's4', 's5', 's6'], color: '#0ea5e9', icon: Brain },
  { title: 'Stay safe', ids: ['s7'], color: '#ef4444', icon: Filter },
  { title: 'Build & test', ids: ['s8', 's9'], color: '#f59e0b', icon: PieChart },
  { title: 'Graduate', ids: ['s10'], color: '#8b5cf6', icon: GraduationCap },
]

const panel =
  'rounded-[22px] bg-white/80 backdrop-blur-xl ring-1 ring-black/[0.06] shadow-[0_1px_0_#ffffff_inset,0_18px_40px_-28px_#0f2e2259]'

/** Top band: progress ring, next step and chapter progress, above the road. */
function JourneyBand({ seen }: { seen: Set<string> }) {
  const { t } = useTranslation()
  const nav = useNavigate()
  const done = STATIONS.filter((s) => seen.has(s.id)).length
  const next = STATIONS.find((s) => !seen.has(s.id))
  const pct = done / STATIONS.length
  const complete = done === STATIONS.length
  const R = 42
  const C = 2 * Math.PI * R
  return (
    <section className="mx-auto max-w-[1320px] px-4 mb-6">
      <div className={`${panel} grid lg:grid-cols-[400px_minmax(0,1fr)] overflow-hidden`}>
        {/* progress */}
        <div
          className="relative overflow-hidden p-5 text-white flex items-center gap-5"
          style={{ background: 'radial-gradient(130% 140% at 100% 0%, #22c55e 0%, #15803d 40%, #0b2e22 100%)' }}
        >
          <span className="absolute -right-10 -top-12 w-44 h-44 rounded-full bg-white/10 blur-2xl" />
          <div className="relative w-[96px] h-[96px] shrink-0">
            <svg viewBox="0 0 100 100" className="w-full h-full -rotate-90">
              <defs>
                <linearGradient id="jr" x1="0" y1="0" x2="1" y2="1">
                  <stop offset="0%" stopColor="#bbf7d0" />
                  <stop offset="100%" stopColor="#fde68a" />
                </linearGradient>
              </defs>
              <circle cx="50" cy="50" r={R} stroke="#ffffff22" strokeWidth="6" fill="none" />
              <motion.circle
                cx="50"
                cy="50"
                r={R}
                stroke="url(#jr)"
                strokeWidth="6"
                fill="none"
                strokeLinecap="round"
                strokeDasharray={C}
                initial={{ strokeDashoffset: C }}
                animate={{ strokeDashoffset: C * (1 - pct) }}
                transition={{ duration: 1.1, ease: 'easeOut' }}
              />
            </svg>
            <div className="absolute inset-0 flex flex-col items-center justify-center">
              <span className="text-[19px] font-semibold tabular-nums leading-none tracking-tight">
                {Math.round(pct * 100)}
                <span className="text-[12px] font-medium text-white/80">%</span>
              </span>
              <span className="text-[10.5px] tabular-nums text-white/65 mt-1">
                {done} / {STATIONS.length}
              </span>
            </div>
          </div>
          <div className="relative min-w-0 flex-1">
            <p className="text-[10.5px] font-semibold uppercase tracking-[0.14em] text-white/60">Your journey</p>
            <p className="text-[17px] font-semibold leading-snug mt-0.5">
              {complete ? 'Journey complete' : done ? 'Keep going' : 'Start here'}
            </p>
            <button
              onClick={() => nav(next ? next.to : '/')}
              className="mt-2.5 inline-flex items-center gap-2 rounded-xl bg-white text-[#0b2e22] pl-3 pr-3.5 py-2 text-[13px] font-semibold hover:bg-white/90 transition max-w-full"
            >
              {next ? (
                <next.icon size={15} className="shrink-0 text-green-700" />
              ) : (
                <Brain size={15} className="shrink-0 text-green-700" />
              )}
              <span className="truncate">
                {next ? `${done ? 'Continue' : t('start')}: ${t(next.id)}` : 'Research a stock in the chat'}
              </span>
              <span className="text-green-700">→</span>
            </button>
          </div>
        </div>

        {/* chapters, left to right in road order */}
        <div className="p-5 grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-x-4 gap-y-4 items-stretch content-center">
          {CHAPTERS.map((ch, ci) => {
            const n = ch.ids.filter((i) => seen.has(i)).length
            const full = n === ch.ids.length
            const Icon = ch.icon
            return (
              <div key={ch.title} className="min-w-0 flex flex-col">
                <div className="flex items-start gap-2.5">
                  <span
                    className="relative w-8 h-8 rounded-lg flex items-center justify-center shrink-0 mt-0.5"
                    style={{ background: `${ch.color}14`, color: ch.color }}
                  >
                    <Icon size={15} />
                    {full && (
                      <span className="absolute -right-1 -bottom-1 w-3.5 h-3.5 rounded-full bg-white flex items-center justify-center ring-1 ring-black/5">
                        <Check size={9} strokeWidth={3.5} style={{ color: ch.color }} />
                      </span>
                    )}
                  </span>
                  <div className="min-w-0">
                    <p className="text-[10px] font-semibold uppercase tracking-[0.12em] text-sage-500">
                      Chapter {ci + 1}
                    </p>
                    <p className="text-[13px] font-semibold leading-tight">{ch.title}</p>
                  </div>
                </div>
                <div className="flex items-center gap-1 mt-auto pt-2.5">
                  {ch.ids.map((id, k) => (
                    <motion.span
                      key={id}
                      className="h-1.5 flex-1 rounded-full origin-left"
                      initial={{ scaleX: 0 }}
                      animate={{ scaleX: 1 }}
                      transition={{ delay: 0.15 + ci * 0.08 + k * 0.05, duration: 0.4 }}
                      style={{ background: seen.has(id) ? ch.color : '#e6ece3' }}
                    />
                  ))}
                  <span className="ml-1.5 text-[11px] tabular-nums text-sage-500">
                    {n}/{ch.ids.length}
                  </span>
                </div>
              </div>
            )
          })}
        </div>
      </div>
    </section>
  )
}

const FACTS = [
  'Money in a savings account loses value when inflation (about 5–6% a year recently) is higher than its interest.',
  'The NIFTY 50 fell about 37% in early 2020, then recovered fully within a year. Investors who sold at the bottom locked in the loss.',
  'A SIP buys more units when prices are low and fewer when they are high, smoothing out your average cost.',
  'Every buy and sell has charges (STT, stamp duty, GST, brokerage). Trading often quietly eats returns.',
  'An emergency fund of 6 months of expenses means a crash never forces you to sell at the worst time.',
  '"Guaranteed returns" and "insider tips" in a forward are the classic signs of a pump-and-dump.',
  'No single company should be more than a small slice of your portfolio: if one fails, the rest keep you steady.',
]

function Spark({ data, up }: { data: number[]; up: boolean }) {
  if (!data || data.length < 2) return <span className="w-16" />
  const min = Math.min(...data),
    max = Math.max(...data),
    w = 64,
    h = 22
  const pts = data.map((v, i) => `${(i / (data.length - 1)) * w},${h - ((v - min) / (max - min || 1)) * h}`).join(' ')
  const c = up ? '#16a34a' : '#ef4444'
  return (
    <svg width={w} height={h} className="shrink-0" aria-hidden>
      <polyline points={`0,${h} ${pts} ${w},${h}`} fill={`${c}14`} stroke="none" />
      <polyline points={pts} fill="none" stroke={c} strokeWidth="1.6" strokeLinejoin="round" strokeLinecap="round" />
    </svg>
  )
}

/** Right panel: live market with sparklines, a 'did you know' card, and a shortcut to the chat. */
function MarketRail() {
  const nav = useNavigate()
  const macro = useQuery({ queryKey: ['macro'], queryFn: api.macro, staleTime: 5 * 60_000 })
  const [fact, setFact] = useState(() => Math.floor(Math.random() * FACTS.length))
  useEffect(() => {
    const id = setInterval(() => setFact((f) => (f + 1) % FACTS.length), 9000)
    return () => clearInterval(id)
  }, [])
  const tiles = (macro.data?.tiles ?? [])
    .filter((x): x is Exclude<MacroTile, { error: string }> => !('error' in x))
    .sort((a, b) => Number(b.code === '^NSEI') - Number(a.code === '^NSEI')) // NIFTY 50 first
    .slice(0, 5)
  return (
    <aside className="hidden xl:flex flex-col gap-4 sticky top-24 mt-2">
      <div className={`${panel} p-5`}>
        <div className="flex items-center gap-2">
          <span className="relative flex w-2 h-2">
            <span className="absolute inset-0 rounded-full bg-green-500 animate-ping opacity-60" />
            <span className="relative w-2 h-2 rounded-full bg-green-500" />
          </span>
          <p className="text-[11px] font-semibold uppercase tracking-[0.14em] text-sage-500">Today in the market</p>
        </div>
        <div className="flex flex-col mt-3 divide-y divide-black/[0.05]">
          {macro.isLoading && [0, 1, 2, 3].map((i) => <div key={i} className="h-10 my-1 rounded-xl shimmer" />)}
          {tiles.map((tile) => {
            const up = (tile.chg_1m ?? 0) >= 0
            return (
              <div key={tile.code} className="flex items-center gap-3 py-2.5">
                <div className="min-w-0 flex-1">
                  <p className="text-[13px] font-medium truncate">{tile.label.replace(/\s*\(.*\)\s*/, '')}</p>
                  <p className="text-[12px] text-sage-500 tabular-nums">{tile.last?.toLocaleString('en-IN')}</p>
                </div>
                <Spark data={tile.series} up={up} />
                <span
                  className={`text-[11.5px] font-semibold tabular-nums px-2 py-0.5 rounded-full w-[62px] text-center ${up ? 'bg-green-50 text-green-700' : 'bg-red-50 text-red-600'}`}
                >
                  {up ? '+' : '−'}
                  {Math.abs((tile.chg_1m ?? 0) * 100).toFixed(1)}%
                </span>
              </div>
            )
          })}
        </div>
        <p className="text-[10.5px] text-sage-400 mt-2">1-month change · live data</p>
      </div>

      <div className={`${panel} p-5`}>
        <div className="flex items-center justify-between">
          <p className="text-[11px] font-semibold uppercase tracking-[0.14em] text-amber-600">Did you know?</p>
          <div className="flex gap-1">
            <button
              aria-label="Previous fact"
              onClick={() => setFact((f) => (f - 1 + FACTS.length) % FACTS.length)}
              className="w-6 h-6 rounded-full ring-1 ring-black/10 text-[12px] hover:bg-sage-50"
            >
              ‹
            </button>
            <button
              aria-label="Next fact"
              onClick={() => setFact((f) => (f + 1) % FACTS.length)}
              className="w-6 h-6 rounded-full ring-1 ring-black/10 text-[12px] hover:bg-sage-50"
            >
              ›
            </button>
          </div>
        </div>
        <div className="min-h-[96px]">
          <AnimatePresence mode="wait" initial={false}>
            <motion.p
              key={fact}
              initial={{ opacity: 0, y: 6 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -6 }}
              className="text-[13.5px] text-sage-800 leading-relaxed mt-2.5"
            >
              {FACTS[fact]}
            </motion.p>
          </AnimatePresence>
        </div>
        <div className="flex gap-1 mt-2">
          {FACTS.map((_, i) => (
            <span
              key={i}
              className={`h-1 rounded-full transition-all duration-300 ${i === fact ? 'w-5 bg-amber-500' : 'w-1.5 bg-sage-200'}`}
            />
          ))}
        </div>
      </div>

      <button
        onClick={() => nav('/')}
        className="group rounded-[22px] p-5 text-left ring-1 ring-green-200/70 bg-gradient-to-br from-green-50 to-white hover:ring-green-400 transition"
      >
        <p className="text-[13.5px] font-semibold text-green-800">Already know the basics?</p>
        <p className="text-[12.5px] text-sage-600 mt-1 leading-relaxed">
          Ask about any listed company and watch 12 AI agents research it.
        </p>
        <span className="mt-2 inline-flex items-center gap-1 text-[12.5px] font-semibold text-green-800">
          Open the chat <span className="transition group-hover:translate-x-0.5">→</span>
        </span>
      </button>
    </aside>
  )
}
