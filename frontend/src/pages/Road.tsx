import { motion } from 'framer-motion'
import { useNavigate } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import {
  Banknote,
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

// Stations along the road. x/y are positions in a 1000 x 1400 SVG viewBox.
const STATIONS = [
  { id: 's0', to: '/time-machine', icon: Banknote, color: '#16a34a', x: 200, y: 110 },
  { id: 's1', to: '/time-machine', icon: Hourglass, color: '#16a34a', x: 720, y: 220 },
  { id: 's2', to: '/know-yourself', icon: UserRound, color: '#16a34a', x: 300, y: 360 },
  { id: 's3', to: '/desk', icon: Brain, color: '#0ea5e9', x: 760, y: 480 },
  { id: 's4', to: '/desk', icon: FileText, color: '#0ea5e9', x: 260, y: 610 },
  { id: 's5', to: '/desk', icon: Swords, color: '#0ea5e9', x: 740, y: 740 },
  { id: 's6', to: '/desk', icon: Scale, color: '#0ea5e9', x: 280, y: 870 },
  { id: 's7', to: '/noise', icon: Filter, color: '#dc2626', x: 730, y: 990 },
  { id: 's8', to: '/portfolio', icon: PieChart, color: '#d97706', x: 270, y: 1110 },
  { id: 's9', to: '/portfolio', icon: CloudLightning, color: '#d97706', x: 720, y: 1220 },
  { id: 's10', to: '/judge', icon: GraduationCap, color: '#16a34a', x: 420, y: 1330 },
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

  return (
    <div className="relative overflow-hidden">
      {/* hero */}
      <section className="relative mx-auto max-w-5xl px-6 pt-14 pb-6 text-center">
        <div className="absolute inset-x-0 -top-40 h-96 bg-[radial-gradient(ellipse_at_center,#22c55e33,transparent_60%)] pointer-events-none" />
        <motion.p
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          className="text-xs tracking-[0.35em] text-slate-400 uppercase"
        >
          {t('road')}
        </motion.p>
        <motion.h1
          initial={{ opacity: 0, y: 14 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1 }}
          className="mt-3 text-4xl md:text-6xl font-extrabold tracking-tight"
        >
          {t('tagline')}
        </motion.h1>
        <motion.p
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.25 }}
          className="mt-4 text-slate-400 max-w-2xl mx-auto"
        >
          Ten stops. Each one lets you <em className="text-white not-italic font-semibold">feel</em> a part of investing
          — with real Indian market data and an AI research desk that cites every claim.
        </motion.p>
        <div className="mt-6 mx-auto max-w-md">
          <div className="h-2 rounded-full bg-line overflow-hidden">
            <motion.div
              className="h-full bg-gradient-to-r from-violet-500 to-sky-400"
              initial={{ width: 0 }}
              animate={{ width: `${progress * 100}%` }}
              transition={{ duration: 1 }}
            />
          </div>
          <p className="mt-2 text-xs text-slate-500">{Math.round(progress * 100)}% of the road travelled</p>
        </div>
        <button
          onClick={() => nav('/time-machine')}
          className="mt-6 px-6 py-3 rounded-xl bg-white text-black font-semibold hover:scale-[1.03] transition"
        >
          {t('start')} →
        </button>
      </section>

      {/* the road */}
      <section className="relative mx-auto max-w-4xl px-4 pb-20">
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
          {/* road body */}
          <path d={d} fill="none" stroke="#0f3d2e" strokeWidth={58} strokeLinecap="round" />
          <path d={d} fill="none" stroke="#e6f6d6" strokeWidth={50} strokeLinecap="round" />
          {/* centre line */}
          <path d={d} fill="none" stroke="#16a34a" strokeWidth={3} strokeDasharray="18 18" />
          {/* travelled glow */}
          <motion.path
            d={d}
            fill="none"
            stroke="url(#roadGrad)"
            strokeWidth={6}
            strokeLinecap="round"
            filter="url(#glow)"
            initial={{ pathLength: 0 }}
            animate={{ pathLength: Math.max(progress, 0.04) }}
            transition={{ duration: 2, ease: 'easeInOut' }}
          />
        </svg>

        {/* station markers (HTML over SVG so they are accessible buttons) */}
        <div className="absolute inset-0 px-4">
          {STATIONS.map((s, i) => {
            const Icon = s.icon
            const done = seen.has(s.id)
            const left = s.x / 10
            return (
              <motion.button
                key={s.id}
                onClick={() => nav(s.to)}
                initial={{ opacity: 0, scale: 0.6 }}
                whileInView={{ opacity: 1, scale: 1 }}
                viewport={{ once: true }}
                transition={{ delay: 0.05 * i, type: 'spring', stiffness: 180 }}
                whileHover={{ scale: 1.08 }}
                className="absolute -translate-x-1/2 -translate-y-1/2 group"
                style={{ left: `calc(${left}% )`, top: `${(s.y / 1420) * 100}%` }}
                aria-label={`${t(s.id)}: ${t(s.id + 'd')}`}
              >
                <span
                  className="relative flex items-center justify-center w-16 h-16 rounded-2xl border-2 shadow-xl"
                  style={{
                    background: '#ffffff',
                    borderColor: s.color,
                    boxShadow: done ? `0 0 28px ${s.color}88` : undefined,
                  }}
                >
                  <Icon size={28} color={s.color} />
                  <span
                    className="absolute -top-2 -right-2 text-[10px] font-bold rounded-full w-6 h-6 flex items-center justify-center"
                    style={{ background: s.color, color: '#ffffff' }}
                  >
                    {done ? '✓' : i}
                  </span>
                </span>
                <span
                  className={`absolute top-1/2 -translate-y-1/2 whitespace-nowrap text-left ${s.x > 500 ? 'right-20 text-right' : 'left-20'}`}
                >
                  <span className="block font-bold text-white text-base md:text-lg">{t(s.id)}</span>
                  <span className="block text-xs md:text-sm text-slate-400">{t(s.id + 'd')}</span>
                </span>
              </motion.button>
            )
          })}
        </div>
      </section>
    </div>
  )
}
