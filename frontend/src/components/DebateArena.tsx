import { motion } from 'framer-motion'
import { TrendingDown, TrendingUp, Swords } from 'lucide-react'
import Citation, { type Cite } from './Citation'

type Claim = { text: string; doc_id: string; quote: string }
type Turn = {
  position: 'bull' | 'bear' | 'skeptic'
  argument: string
  claims: Claim[]
  rebuttals: string[]
  strength: number
  round: number
}

const STYLE = {
  bull: { color: '#22c55e', icon: TrendingUp, label: 'Bull' },
  bear: { color: '#ef4444', icon: TrendingDown, label: 'Bear' },
  skeptic: { color: '#0d9488', icon: Swords, label: 'Skeptic' },
}

export function citeIndex(citations: Cite[]) {
  return (c: Claim) => {
    const i = citations.findIndex((x) => x.doc_id === c.doc_id || x.doc_id.split('#')[0] === c.doc_id.split('#')[0])
    return i
  }
}

export default function DebateArena({
  debate,
  citations,
  winning,
}: {
  debate: Turn[]
  citations: Cite[]
  winning?: string
}) {
  const bull = debate.filter((t) => t.position === 'bull').reduce((a, t) => a + t.strength, 0)
  const bear = debate.filter((t) => t.position === 'bear').reduce((a, t) => a + t.strength, 0)
  const tilt = bull + bear ? (bull - bear) / (bull + bear) : 0 // -1..1
  const idx = citeIndex(citations)
  return (
    <div>
      {/* tug of war */}
      <div className="rounded-2xl border border-line bg-canvas/60 p-5 mb-5">
        <div className="flex justify-between text-sm font-bold mb-2">
          <span className="text-red-600">Bear · evidence {bear}</span>
          <span className="text-sage-600 text-xs">{winning ? `Judge: ${winning}` : ''}</span>
          <span className="text-green-700">Bull · evidence {bull}</span>
        </div>
        <div className="relative h-5 rounded-full bg-gradient-to-r from-red-600/50 via-slate-700 to-emerald-600/50">
          <motion.div
            className="absolute top-1/2 -translate-y-1/2 w-9 h-9 rounded-full bg-forest text-white border-4 border-brand-500 shadow-[0_0_20px_#22c55e]"
            initial={{ left: '50%' }}
            animate={{ left: `calc(${50 + tilt * 45}% - 18px)` }}
            transition={{ type: 'spring', stiffness: 60, damping: 8 }}
          />
        </div>
        <p className="text-[11px] text-sage-500 mt-2 text-center">
          The rope moves with evidence strength (0–4 rubric per turn), not loudness.
        </p>
      </div>
      <div className="grid md:grid-cols-3 gap-4">
        {(['bull', 'bear', 'skeptic'] as const).map((pos) => {
          const S = STYLE[pos]
          const Icon = S.icon
          return (
            <div key={pos} className="flex flex-col gap-3">
              <div className="flex items-center gap-2 font-bold" style={{ color: S.color }}>
                <Icon size={18} /> {S.label}
              </div>
              {debate
                .filter((t) => t.position === pos)
                .map((t, i) => (
                  <motion.div
                    key={i}
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: i * 0.15 }}
                    className="rounded-xl border p-3 bg-canvas/60"
                    style={{ borderColor: S.color + '55' }}
                  >
                    <div className="flex justify-between text-[10px] text-sage-500 mb-1">
                      <span>Round {t.round}</span>
                      <span>
                        strength {'●'.repeat(t.strength)}
                        {'○'.repeat(4 - t.strength)}
                      </span>
                    </div>
                    <p className="text-sm text-sage-800 leading-relaxed">{t.argument}</p>
                    {t.claims.map((c, j) => {
                      const k = idx(c)
                      return (
                        <p
                          key={j}
                          className={`text-[12px] mt-2 ${k >= 0 ? 'text-sage-700' : 'text-sage-500 line-through'}`}
                          title={k >= 0 ? '' : 'Removed by the Citation Verifier: not supported by its source'}
                        >
                          • {c.text}
                          {k >= 0 && <Citation n={k + 1} c={citations[k]} />}
                        </p>
                      )
                    })}
                    {t.rebuttals?.map((r, j) => (
                      <p key={j} className="text-[11px] mt-1.5 text-sage-600 italic">
                        ↩ {r}
                      </p>
                    ))}
                  </motion.div>
                ))}
            </div>
          )
        })}
      </div>
    </div>
  )
}
