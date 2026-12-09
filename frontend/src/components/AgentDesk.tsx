import { AnimatePresence, motion } from 'framer-motion'
import {
  BarChart3,
  Brain,
  Building2,
  CheckCheck,
  Gavel,
  Globe2,
  Megaphone,
  Scale,
  ShieldAlert,
  Swords,
  TrendingDown,
  TrendingUp,
  UserCog,
} from 'lucide-react'
import type { ProgressEvent } from '../api'

const AGENTS = [
  { id: 'Desk Head', match: ['ingest'], icon: UserCog, color: '#16a34a', role: 'Supervisor' },
  { id: 'Fact-Checker', match: ['guard'], icon: ShieldAlert, color: '#dc2626', role: 'Guard & verify' },
  {
    id: 'Fundamental Analyst',
    match: ['Fundamental Analyst'],
    icon: Building2,
    color: '#0ea5e9',
    role: 'Filings & numbers',
  },
  {
    id: 'Technical/Quant Analyst',
    match: ['Technical/Quant Analyst'],
    icon: BarChart3,
    color: '#16a34a',
    role: 'ML forecaster',
  },
  {
    id: 'News & Sentiment Analyst',
    match: ['News & Sentiment Analyst'],
    icon: Megaphone,
    color: '#d97706',
    role: 'FinBERT sentiment',
  },
  { id: 'Macro Analyst', match: ['Macro Analyst'], icon: Globe2, color: '#14b8a6', role: 'Rates & economy' },
  { id: 'Bull', match: ['Bull'], icon: TrendingUp, color: '#22c55e', role: 'Argues for' },
  { id: 'Bear', match: ['Bear'], icon: TrendingDown, color: '#ef4444', role: 'Argues against' },
  { id: 'Skeptic', match: ['Skeptic'], icon: Swords, color: '#0d9488', role: 'Attacks weak evidence' },
  { id: 'Judge', match: ['Judge'], icon: Gavel, color: '#d97706', role: 'Final thesis' },
  {
    id: 'Citation Verifier',
    match: ['Citation Verifier'],
    icon: CheckCheck,
    color: '#22c55e',
    role: 'Checks every claim',
  },
  { id: 'Explainer', match: ['Explainer'], icon: Scale, color: '#65a30d', role: 'Plain language' },
]

function agentOf(e: ProgressEvent) {
  return AGENTS.find((a) => a.match.includes(e.agent || '') || a.match.includes(e.node)) || AGENTS[0]
}

export default function AgentDesk({ events, running }: { events: ProgressEvent[]; running: boolean }) {
  const last = events[events.length - 1]
  const active = last ? agentOf(last).id : null
  const done = new Set(events.map((e) => agentOf(e).id))
  return (
    <div className="grid lg:grid-cols-[1fr_340px] gap-5">
      <div className="relative rounded-2xl border border-line bg-[radial-gradient(ellipse_at_center,#1e293b,#ffffff_70%)] p-6 min-h-[320px]">
        <div className="absolute inset-0 flex items-center justify-center pointer-events-none">
          <div className="w-44 h-24 rounded-[50%] border border-slate-700/80 bg-slate-800/40 flex items-center justify-center">
            <Brain className={running ? 'animate-pulse' : ''} color="#22c55e" size={34} />
          </div>
        </div>
        <div className="relative grid grid-cols-3 md:grid-cols-4 gap-4">
          {AGENTS.map((a) => {
            const Icon = a.icon
            const isActive = active === a.id && running
            const wasDone = done.has(a.id)
            return (
              <motion.div
                key={a.id}
                animate={{ scale: isActive ? 1.08 : 1, opacity: wasDone || isActive ? 1 : 0.45 }}
                className="flex flex-col items-center text-center gap-1.5"
              >
                <div
                  className="relative w-14 h-14 rounded-2xl flex items-center justify-center border-2"
                  style={{
                    borderColor: a.color,
                    background: '#ffffff',
                    boxShadow: isActive ? `0 0 30px ${a.color}` : wasDone ? `0 0 10px ${a.color}55` : undefined,
                  }}
                >
                  <Icon size={24} color={a.color} />
                  {isActive && (
                    <span
                      className="absolute -inset-1 rounded-2xl border-2 animate-ping"
                      style={{ borderColor: a.color }}
                    />
                  )}
                  {wasDone && !isActive && (
                    <span className="absolute -top-1.5 -right-1.5 w-4 h-4 rounded-full bg-emerald-500 text-[9px] flex items-center justify-center text-black font-bold">
                      ✓
                    </span>
                  )}
                </div>
                <span className="text-[11px] font-semibold leading-tight">{a.id}</span>
                <span className="text-[10px] text-slate-500 leading-tight">{a.role}</span>
              </motion.div>
            )
          })}
        </div>
      </div>
      <div className="rounded-2xl border border-line bg-ink/70 p-4 h-[320px] overflow-auto font-mono text-[11px]">
        <p className="text-slate-500 mb-2">// live agent trace</p>
        <AnimatePresence initial={false}>
          {events.map((e, i) => {
            const a = agentOf(e)
            return (
              <motion.div
                key={i}
                initial={{ opacity: 0, x: -8 }}
                animate={{ opacity: 1, x: 0 }}
                className="mb-1.5 leading-snug"
              >
                <span style={{ color: a.color }}>{a.id}</span>
                {e.tool && <span className="text-slate-500"> → {e.tool}</span>}
                <span className={e.level === 'warn' ? 'text-amber-300' : 'text-slate-300'}>: {e.msg}</span>
              </motion.div>
            )
          })}
        </AnimatePresence>
        {running && <span className="inline-block w-2 h-3 bg-violet-400 animate-pulse" />}
      </div>
    </div>
  )
}
