import { useEffect, useMemo, useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { AnimatePresence, motion } from 'framer-motion'
import { useNavigate } from 'react-router-dom'
import { Area, AreaChart, ReferenceDot, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { api, inr } from '../api'
import { markVisited, setProfile, type Profile } from '../progress'
import { Card, Eyebrow, Skeleton, StationHeader } from '../components/ui'
import { HeartPulse } from 'lucide-react'

const QUIZ = [
  {
    q: 'When will you need this money?',
    a: [
      ['Within 1 year', 0],
      ['1–5 years', 1],
      ['5+ years', 2],
    ],
  },
  {
    q: 'How would you feel if ₹1 lakh became ₹80,000 for a few months?',
    a: [
      ['I could not sleep', 0],
      ['Uneasy but OK', 1],
      ['Fine, it is long term', 2],
    ],
  },
  {
    q: 'Have you invested in shares or mutual funds before?',
    a: [
      ['Never', 0],
      ['A little', 1],
      ['Yes, for years', 2],
    ],
  },
  {
    q: 'Do you have an emergency fund (6 months of expenses)?',
    a: [
      ['No', 0],
      ['Partly', 1],
      ['Yes', 2],
    ],
  },
] as const

const PROFILES: Profile[] = [
  { label: 'Careful', max_position: 0.1, max_sector: 0.25, max_drawdown: 0.1, cash_floor: 0.3 },
  { label: 'Balanced', max_position: 0.15, max_sector: 0.3, max_drawdown: 0.15, cash_floor: 0.15 },
  { label: 'Growth', max_position: 0.2, max_sector: 0.35, max_drawdown: 0.15, cash_floor: 0.1 },
]

export default function KnowYourself() {
  const nav = useNavigate()
  useEffect(() => markVisited('s2'), [])
  const crash = useQuery({ queryKey: ['crash'], queryFn: () => api.crashSim(100000) })
  const [step, setStep] = useState(0) // 0 = before crash, 1 = at bottom (decision), 2 = revealed
  const [choice, setChoice] = useState<string | null>(null)
  const [answers, setAnswers] = useState<number[]>([])

  const data = useMemo(() => crash.data?.series ?? [], [crash.data])
  const bottomIdx = useMemo(() => data.findIndex((d) => d.date === crash.data?.bottom_date), [data, crash.data])
  const shown =
    step === 0
      ? data.slice(0, Math.max(1, Math.floor(bottomIdx * 0.5)))
      : step === 1
        ? data.slice(0, bottomIdx + 1)
        : data
  const score = answers.reduce((a, b) => a + b, 0)
  const profile = answers.length === QUIZ.length ? PROFILES[score <= 3 ? 0 : score <= 6 ? 1 : 2] : null
  useEffect(() => {
    if (profile) setProfile(profile)
  }, [profile])

  const outcome =
    choice && crash.data
      ? {
          sell: {
            text: `You locked in ${inr(crash.data.bottom_value)}. A year later, holding would have been worth ${inr(crash.data.end_value)}.`,
            color: '#ef4444',
          },
          hold: {
            text: `You held. By March 2021 your money was back to ${inr(crash.data.end_value)}. Patience paid, this time.`,
            color: '#22c55e',
          },
          buy: {
            text: `You bought more near the bottom: the boldest choice. It worked in 2020, but it only works with money you won't need soon.`,
            color: '#0ea5e9',
          },
        }[choice]
      : null

  return (
    <div className="mx-auto max-w-6xl px-5 py-10">
      <StationHeader
        n={2}
        glyph={HeartPulse}
        title="Know yourself"
        color="#15803d"
        subtitle="Investing is as much about your nerves as about numbers. Feel a real crash first, then tell us about you."
      />

      <Card className="mb-6" glow={step === 1 ? '#ef4444' : undefined}>
        <Eyebrow color="#15803d">The crash simulator · real NIFTY 50 data, 2020</Eyebrow>
        {crash.isLoading ? (
          <Skeleton className="h-72 mt-4" />
        ) : (
          <div className="grid md:grid-cols-[1.4fr_1fr] gap-6 mt-4 items-center">
            <div className="h-72">
              <ResponsiveContainer>
                <AreaChart data={shown}>
                  <defs>
                    <linearGradient id="cg" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0%" stopColor={step === 1 ? '#ef4444' : '#0ea5e9'} stopOpacity={0.4} />
                      <stop offset="100%" stopColor="#000" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <XAxis dataKey="date" tick={{ fill: '#6b7a70', fontSize: 10 }} minTickGap={50} />
                  <YAxis
                    domain={[50000, 130000]}
                    tick={{ fill: '#6b7a70', fontSize: 10 }}
                    tickFormatter={(v) => inr(v)}
                    width={78}
                  />
                  <Tooltip
                    contentStyle={{ background: '#ffffff', border: '1px solid #e6ebe4' }}
                    formatter={(v) => inr(Number(v))}
                  />
                  <Area
                    type="monotone"
                    dataKey="value"
                    stroke={step === 1 ? '#ef4444' : '#0ea5e9'}
                    fill="url(#cg)"
                    strokeWidth={2}
                    isAnimationActive
                  />
                  {step >= 1 && crash.data && (
                    <ReferenceDot
                      x={crash.data.bottom_date}
                      y={crash.data.bottom_value}
                      r={6}
                      fill="#ef4444"
                      stroke="#fff"
                    />
                  )}
                </AreaChart>
              </ResponsiveContainer>
            </div>
            <div>
              <AnimatePresence mode="wait">
                {step === 0 && (
                  <motion.div key="s0" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}>
                    <p className="text-lg">
                      It's January 2020. You invest <b>{inr(100000)}</b> in the NIFTY 50.
                    </p>
                    <p className="text-sage-600 text-sm mt-2">News of a new virus is spreading…</p>
                    <button
                      onClick={() => setStep(1)}
                      className="mt-4 px-4 py-2 rounded-lg bg-red-500 text-white font-semibold"
                    >
                      Fast-forward to March →
                    </button>
                  </motion.div>
                )}
                {step === 1 && crash.data && (
                  <motion.div
                    key="s1"
                    initial={{ opacity: 0, scale: 0.97 }}
                    animate={{ opacity: 1, scale: 1 }}
                    exit={{ opacity: 0 }}
                  >
                    <p className="text-sm text-red-700">{crash.data.bottom_date}</p>
                    <p className="text-4xl font-extrabold text-red-600 mt-1">{inr(crash.data.bottom_value)}</p>
                    <p className="text-sage-700 mt-1">
                      Your ₹1 lakh is down {Math.round((1 - crash.data.bottom_value / 100000) * 100)}%. Every headline
                      says it will get worse. What do you do?
                    </p>
                    <div className="grid grid-cols-3 gap-2 mt-4">
                      {[
                        ['sell', 'Sell everything'],
                        ['hold', 'Hold'],
                        ['buy', 'Buy more'],
                      ].map(([k, l]) => (
                        <button
                          key={k}
                          onClick={() => {
                            setChoice(k)
                            setStep(2)
                          }}
                          className="px-3 py-2.5 rounded-lg border border-line hover:bg-line text-sm font-semibold"
                        >
                          {l}
                        </button>
                      ))}
                    </div>
                  </motion.div>
                )}
                {step === 2 && outcome && (
                  <motion.div key="s2" initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
                    <p className="text-lg font-semibold" style={{ color: outcome.color }}>
                      {outcome.text}
                    </p>
                    <p className="text-sage-600 text-sm mt-3">
                      Losses hurt about twice as much as equal gains feel good (<i>loss aversion</i>, Kahneman & Tversky
                      1979). Knowing this about yourself is the first step.
                    </p>
                    <button
                      onClick={() => {
                        setStep(0)
                        setChoice(null)
                      }}
                      className="mt-3 text-xs text-teal-700 hover:underline"
                    >
                      Replay
                    </button>
                  </motion.div>
                )}
              </AnimatePresence>
            </div>
          </div>
        )}
      </Card>

      <Card>
        <Eyebrow color="#15803d">Your risk profile</Eyebrow>
        <div className="grid md:grid-cols-2 gap-4 mt-4">
          {QUIZ.map((item, qi) => (
            <div key={qi} className="rounded-xl border border-line p-4">
              <p className="text-sm font-semibold mb-2">{item.q}</p>
              <div className="flex flex-wrap gap-2">
                {item.a.map(([label, v]) => (
                  <button
                    key={label}
                    onClick={() =>
                      setAnswers((a) => {
                        const n = [...a]
                        n[qi] = v
                        return n.slice(0, QUIZ.length)
                      })
                    }
                    className={`text-xs px-3 py-1.5 rounded-lg border ${answers[qi] === v ? 'bg-green-600 text-white border-green-600' : 'border-line hover:border-sage-500'}`}
                  >
                    {label}
                  </button>
                ))}
              </div>
            </div>
          ))}
        </div>
        {profile && (
          <motion.div
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            className="mt-5 rounded-xl bg-emerald-500/10 border border-emerald-600/40 p-4 flex flex-wrap items-center gap-6"
          >
            <div>
              <p className="text-xs text-green-700">You are</p>
              <p className="text-3xl font-extrabold">{profile.label}</p>
            </div>
            {[
              ['Max per stock', profile.max_position],
              ['Max per sector', profile.max_sector],
              ['Drawdown limit', profile.max_drawdown],
              ['Cash kept', profile.cash_floor],
            ].map(([l, v]) => (
              <div key={l as string}>
                <p className="text-[11px] text-sage-600">{l}</p>
                <p className="text-xl font-bold">{Math.round((v as number) * 100)}%</p>
              </div>
            ))}
            <p className="text-xs text-sage-600 w-full">
              The Risk Manager will enforce these limits on your paper portfolio.
            </p>
          </motion.div>
        )}
      </Card>
      <div className="flex justify-end mt-6">
        <button onClick={() => nav('/desk/TCS')} className="px-5 py-2.5 rounded-xl bg-forest text-white font-semibold">
          Next: Meet the desk →
        </button>
      </div>
    </div>
  )
}
