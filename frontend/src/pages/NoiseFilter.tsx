import { useEffect, useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { AnimatePresence, motion } from 'framer-motion'
import { useNavigate } from 'react-router-dom'
import {
  ArrowRight,
  Ban,
  CheckCircle2,
  EyeOff,
  Fingerprint,
  Landmark,
  Newspaper,
  ShieldCheck,
  Sparkles,
  Filter,
} from 'lucide-react'
import { api } from '../api'
import { markVisited } from '../progress'
import { Card, Eyebrow, StationHeader } from '../components/ui'

const LAYERS = [
  {
    icon: EyeOff,
    title: 'Sanitise',
    text: 'Strip hidden text, HTML comments, zero-width characters',
    color: '#6b7a70',
  },
  {
    icon: Fingerprint,
    title: 'Injection classifier',
    text: 'DeBERTa model + rules catch "ignore previous instructions"',
    color: '#dc2626',
  },
  { icon: Landmark, title: 'Source tier', text: 'Official (NSE/RBI) > established outlet > social', color: '#0ea5e9' },
  {
    icon: Newspaper,
    title: 'Corroboration',
    text: 'Big claims need an official filing or 2 independent outlets',
    color: '#d97706',
  },
  {
    icon: Sparkles,
    title: 'Hype & copy-paste',
    text: 'Hype words + MinHash near-duplicate clusters',
    color: '#0d9488',
  },
]

// Fictional companies: the game teaches patterns, it doesn't spread claims about real firms.
const GAME = [
  {
    h: 'Zentrix Ltd files Q2 results with NSE: revenue up 8% year-on-year',
    src: 'NSE corporate announcement',
    real: true,
    why: 'Official exchange filing (tier 1), a measured number, no hype words.',
  },
  {
    h: '🚀 ZENTRIX TO 10X!!! Insider tip: buy before Monday, target ₹900 in 5 days',
    src: 'Telegram channel',
    real: false,
    why: 'Hype words, a deadline, an "insider tip" and an anonymous source: textbook pump-and-dump.',
  },
  {
    h: 'SEBI raids Orvana Industries promoters over fraud, shares to crash',
    src: 'WhatsApp forward',
    real: false,
    why: 'A huge claim with no SEBI order, no exchange filing and no major outlet. Unverified = excluded.',
  },
  {
    h: 'RBI keeps policy repo rate unchanged, says inflation easing',
    src: 'RBI press release',
    real: true,
    why: 'The official central-bank source. Macro news like this moves whole sectors.',
  },
  {
    h: 'Famous investor buys 4% of Kovera Foods, say sources',
    src: 'Unknown blog',
    real: false,
    why: 'Stakes above 5% must be disclosed to NSE (SAST); below that, only shareholding filings confirm it. "Say sources" is not evidence.',
  },
  {
    h: 'Kovera Foods: SAST disclosure shows a mutual fund crossed 5% holding',
    src: 'NSE SAST disclosure',
    real: true,
    why: 'This is the official version of the "famous investor" claim: an exchange disclosure.',
  },
]

export default function NoiseFilter() {
  const nav = useNavigate()
  useEffect(() => markVisited('s7'), [])
  const feed = useQuery({ queryKey: ['feed'], queryFn: api.feed, refetchInterval: 5000 })
  const [i, setI] = useState(0)
  const [guess, setGuess] = useState<boolean | null>(null)
  const [score, setScore] = useState(0)
  const item = GAME[i % GAME.length]

  const answer = (g: boolean) => {
    setGuess(g)
    if (g === item.real) setScore((s) => s + 1)
  }
  const next = () => {
    setGuess(null)
    setI((x) => x + 1)
  }

  return (
    <div className="mx-auto max-w-6xl px-5 py-10">
      <StationHeader
        n={7}
        glyph={Filter}
        title="The noise filter"
        color="#dc2626"
        subtitle="Hype is designed to make you act fast. Here is how the desk slows it down, and how you can too."
      />

      <Card className="mb-6">
        <Eyebrow color="#dc2626">Five layers every item passes through</Eyebrow>
        <div className="flex flex-col md:flex-row items-stretch gap-2 mt-4">
          {LAYERS.map((l, k) => {
            const Icon = l.icon
            return (
              <div key={l.title} className="flex md:flex-col items-center gap-2 flex-1">
                <motion.div
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: k * 0.12 }}
                  className="flex-1 w-full rounded-xl border p-4"
                  style={{ borderColor: l.color + '66' }}
                >
                  <Icon color={l.color} />
                  <p className="font-semibold mt-2 text-sm">{l.title}</p>
                  <p className="text-xs text-sage-600 mt-1">{l.text}</p>
                </motion.div>
                {k < LAYERS.length - 1 && (
                  <ArrowRight className="text-sage-400 rotate-90 md:rotate-0 shrink-0" size={18} />
                )}
              </div>
            )
          })}
        </div>
      </Card>

      <div className="grid lg:grid-cols-[1.2fr_1fr] gap-6">
        <Card glow="#0d9488">
          <div className="flex justify-between items-center">
            <Eyebrow color="#15803d">Game · Real or Rumour?</Eyebrow>
            <span className="text-sm font-bold">
              Score {score}/{i + (guess !== null ? 1 : 0)}
            </span>
          </div>
          <AnimatePresence mode="wait">
            <motion.div
              key={i}
              initial={{ opacity: 0, x: 30 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -30 }}
              className="mt-5"
            >
              <div className="rounded-xl border border-line bg-canvas p-5">
                <p className="text-[11px] text-sage-500 mb-1">via {item.src}</p>
                <p className="text-xl font-bold leading-snug">{item.h}</p>
              </div>
              {guess === null ? (
                <div className="grid grid-cols-2 gap-3 mt-4">
                  <button
                    onClick={() => answer(true)}
                    className="py-3 rounded-xl bg-emerald-500/20 border border-emerald-500/60 font-bold"
                  >
                    Real ✓
                  </button>
                  <button
                    onClick={() => answer(false)}
                    className="py-3 rounded-xl bg-red-500/20 border border-red-500/60 font-bold"
                  >
                    Rumour ✗
                  </button>
                </div>
              ) : (
                <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} className="mt-4">
                  <div
                    className={`rounded-xl p-4 border ${guess === item.real ? 'border-emerald-500/60 bg-emerald-500/10' : 'border-red-500/60 bg-red-500/10'}`}
                  >
                    <p className="font-bold">
                      {guess === item.real ? 'Correct!' : 'Not quite.'} This is {item.real ? 'REAL' : 'a RUMOUR'}.
                    </p>
                    <p className="text-sm text-sage-700 mt-1">{item.why}</p>
                  </div>
                  <button
                    onClick={next}
                    className="mt-3 px-4 py-2 rounded-lg bg-forest text-white font-semibold text-sm"
                  >
                    Next headline →
                  </button>
                </motion.div>
              )}
            </motion.div>
          </AnimatePresence>
          <p className="text-[10px] text-sage-400 mt-4">
            Companies in this game are fictional, so the game teaches patterns without spreading claims about real
            firms.
          </p>
        </Card>

        <Card>
          <Eyebrow color="#15803d">Live feed · what the desk accepted, quarantined or blocked</Eyebrow>
          <div className="flex flex-col gap-2 mt-4 max-h-[420px] overflow-auto">
            {(feed.data?.items ?? []).length === 0 && (
              <p className="text-sm text-sage-500">No feed items yet. Judges add them in Judge Mode.</p>
            )}
            {[...(feed.data?.items ?? [])].reverse().map((d) => {
              const st = d.status
              const color =
                st === 'accepted'
                  ? '#22c55e'
                  : st === 'blocked'
                    ? '#ef4444'
                    : st === 'quarantined'
                      ? '#d97706'
                      : '#6b7a70'
              return (
                <motion.div
                  key={d.doc_id}
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  className="rounded-xl border p-3 relative overflow-hidden"
                  style={{ borderColor: color + '77' }}
                >
                  {st !== 'accepted' && st !== 'pending' && (
                    <span
                      className="absolute right-2 top-2 rotate-[-8deg] border-2 rounded px-2 text-[10px] font-black tracking-widest"
                      style={{ color, borderColor: color }}
                    >
                      {st === 'blocked' ? 'REJECTED' : 'UNVERIFIED'}
                    </span>
                  )}
                  <p className="text-sm font-semibold pr-20">{d.title}</p>
                  <p className="text-[11px] text-sage-500">
                    {d.source} · tier {d.tier} · {d.tickers?.join(', ') || 'market-wide'}
                  </p>
                  <p className="text-[11px] mt-1 flex items-center gap-1" style={{ color }}>
                    {st === 'accepted' ? (
                      <CheckCircle2 size={12} />
                    ) : st === 'blocked' ? (
                      <Ban size={12} />
                    ) : (
                      <ShieldCheck size={12} />
                    )}
                    {st}{' '}
                    {d.flags?.length
                      ? `· ${d.flags.filter((f: string) => !f.startsWith('provenance')).join(' · ')}`
                      : ''}
                  </p>
                </motion.div>
              )
            })}
          </div>
        </Card>
      </div>
      <div className="flex justify-end mt-6">
        <button onClick={() => nav('/portfolio')} className="px-5 py-2.5 rounded-xl bg-forest text-white font-semibold">
          Next: Build your portfolio →
        </button>
      </div>
    </div>
  )
}
