import { useEffect, useMemo, useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { motion } from 'framer-motion'
import { useNavigate } from 'react-router-dom'
import {
  Bar,
  BarChart,
  Cell,
  Line,
  LineChart,
  Pie,
  PieChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { CloudLightning, Play } from 'lucide-react'
import { api, inr, pct } from '../api'
import { getProfile, markVisited } from '../progress'
import { Card, Disclosure, Eyebrow, Skeleton, StationHeader } from '../components/ui'

const COLORS = [
  '#22c55e',
  '#0ea5e9',
  '#16a34a',
  '#16a34a',
  '#f472b6',
  '#14b8a6',
  '#f97316',
  '#a3e635',
  '#0d9488',
  '#6b7a70',
  '#facc15',
  '#22c55e',
]

// Approximate Indian delivery-trade costs (equity, buy side)
function buyCosts(value: number) {
  const brokerage = Math.min(20, value * 0.0003)
  const stt = value * 0.001
  const exch = value * 0.0000297
  const sebi = value * 1e-6
  const stamp = value * 0.00015
  const gst = 0.18 * (brokerage + exch + sebi)
  return { brokerage, stt, exch, sebi, stamp, gst, total: brokerage + stt + exch + sebi + stamp + gst }
}

export default function Portfolio() {
  const nav = useNavigate()
  useEffect(() => {
    markVisited('s8')
    markVisited('s9')
  }, [])
  const profile = getProfile()
  const capital = 1_000_000
  const q = useQuery({
    queryKey: ['portfolio', profile?.label],
    queryFn: () => api.portfolio(profile ? ({ ...profile, label: undefined } as any) : {}, capital),
  })
  const [mine, setMine] = useState<Record<string, number>>({})
  const [storm, setStorm] = useState(0)

  const p = q.data
  const weights = useMemo(
    () =>
      Object.entries(p?.weights ?? {})
        .filter(([k]) => k !== 'CASH')
        .sort((a: any, b: any) => b[1] - a[1]) as [string, number][],
    [p],
  )
  useEffect(() => {
    if (weights.length) setMine(Object.fromEntries(weights.map(([k, v]) => [k, Math.round(v * 100)])))
  }, [weights])

  const lim = p?.limits ?? { max_position: 0.2, max_sector: 0.35 }
  const sectorOf = useQuery({ queryKey: ['universe'], queryFn: api.universe })
  const secMap: Record<string, string> = Object.fromEntries(
    (sectorOf.data?.stocks ?? []).map((s: any) => [s.symbol, s.sector]),
  )
  const myTotal = Object.values(mine).reduce((a, b) => a + b, 0)
  const mySectors: Record<string, number> = {}
  Object.entries(mine).forEach(([k, v]) => {
    mySectors[secMap[k] || '?'] = (mySectors[secMap[k] || '?'] || 0) + v
  })
  const hhi = Object.values(mine).reduce((a, v) => a + Math.pow(v / (myTotal || 1), 2), 0)
  const diversification = myTotal ? 1 - hhi : 0
  const costs = buyCosts(capital * (1 - (p?.weights?.CASH ?? 0.1)))

  return (
    <div className="mx-auto max-w-7xl px-5 py-10">
      <StationHeader
        n="8–9"
        title="Build your portfolio · weather the storm"
        color="#15803d"
        subtitle={`Paper money only: ${inr(capital)}. The Risk Manager uses Black-Litterman with the desk's forecasts as views, inside ${profile ? `your "${profile.label}"` : 'default'} limits.`}
      />
      {q.isLoading ? (
        <Skeleton className="h-96" />
      ) : q.isError ? (
        <p className="text-red-400">{String(q.error)}</p>
      ) : (
        p && (
          <>
            <div className="grid lg:grid-cols-[1fr_1.3fr] gap-5 mb-6">
              <Card glow="#d97706">
                <Eyebrow color="#15803d">Risk Manager's suggestion · {p.method}</Eyebrow>
                <div className="h-64 mt-2">
                  <ResponsiveContainer>
                    <PieChart>
                      <Pie
                        data={Object.entries(p.weights).map(([k, v]) => ({ name: k, value: v as number }))}
                        dataKey="value"
                        nameKey="name"
                        innerRadius={60}
                        outerRadius={100}
                        paddingAngle={2}
                      >
                        {Object.keys(p.weights).map((k, i) => (
                          <Cell key={k} fill={k === 'CASH' ? '#d3dacf' : COLORS[i % COLORS.length]} />
                        ))}
                      </Pie>
                      <Tooltip
                        contentStyle={{ background: '#ffffff', border: '1px solid #e6ebe4' }}
                        formatter={(v: any, n: any) => [`${pct(Number(v), 1)} · ${inr(Number(v) * capital)}`, n]}
                      />
                    </PieChart>
                  </ResponsiveContainer>
                </div>
                <div className="grid grid-cols-2 gap-2 text-xs">
                  {Object.entries(p.weights).map(([k, v], i) => (
                    <div key={k} className="flex items-center gap-2">
                      <span
                        className="w-2.5 h-2.5 rounded-full"
                        style={{ background: k === 'CASH' ? '#d3dacf' : COLORS[i % COLORS.length] }}
                      />
                      {k}
                      <span className="ml-auto text-slate-400">{pct(v as number, 1)}</span>
                    </div>
                  ))}
                </div>
                <p className={`mt-3 text-xs ${p.limit_breaches.length ? 'text-red-400' : 'text-emerald-400'}`}>
                  {p.limit_breaches.length
                    ? `Limit breaches: ${p.limit_breaches.join(', ')}`
                    : '✓ All position and sector limits respected'}
                </p>
                <p className="text-xs text-slate-400 mt-1">{p.drawdown_note}</p>
              </Card>

              <Card>
                <Eyebrow color="#15803d">Your turn · drag to allocate (guardrails glow when you break a limit)</Eyebrow>
                <div className="grid md:grid-cols-[1fr_180px] gap-5 mt-4">
                  <div className="flex flex-col gap-2.5">
                    {Object.entries(mine).map(([k, v]) => {
                      const over = v / 100 > lim.max_position + 1e-9
                      return (
                        <div key={k} className="flex items-center gap-3">
                          <span className="w-24 text-xs font-semibold">{k}</span>
                          <input
                            type="range"
                            aria-label={`${k} allocation percent`}
                            min={0}
                            max={40}
                            value={v}
                            onChange={(e) => setMine((m) => ({ ...m, [k]: Number(e.target.value) }))}
                            className="flex-1 accent-green-600"
                          />
                          <motion.span
                            animate={{ color: over ? '#ef4444' : '#0f2e22', scale: over ? 1.1 : 1 }}
                            className="w-12 text-right text-sm font-bold"
                          >
                            {v}%
                          </motion.span>
                        </div>
                      )
                    })}
                    <p className={`text-xs mt-1 ${myTotal > 100 ? 'text-red-400' : 'text-slate-400'}`}>
                      Invested {myTotal}% · cash {Math.max(0, 100 - myTotal)}% {myTotal > 100 && '(over 100%!)'}
                    </p>
                  </div>
                  <div className="flex flex-col items-center gap-3">
                    <div className="relative w-36 h-36">
                      <svg viewBox="0 0 100 100" className="w-full h-full -rotate-90">
                        <circle cx="50" cy="50" r="42" stroke="#e2e8e0" strokeWidth="10" fill="none" />
                        <motion.circle
                          cx="50"
                          cy="50"
                          r="42"
                          stroke={diversification > 0.8 ? '#22c55e' : diversification > 0.6 ? '#16a34a' : '#ef4444'}
                          strokeWidth="10"
                          fill="none"
                          strokeDasharray={264}
                          animate={{ strokeDashoffset: 264 * (1 - diversification) }}
                          strokeLinecap="round"
                        />
                      </svg>
                      <div className="absolute inset-0 flex flex-col items-center justify-center">
                        <p className="text-2xl font-extrabold">{Math.round(diversification * 100)}</p>
                        <p className="text-[10px] text-slate-400">diversification</p>
                      </div>
                    </div>
                    <div className="w-full flex flex-col gap-1">
                      {Object.entries(mySectors).map(([s, v]) => {
                        const over = v / 100 > lim.max_sector + 1e-9
                        return (
                          <div key={s} className="text-[11px]">
                            <div className="flex justify-between">
                              <span>{s}</span>
                              <span className={over ? 'text-red-400 font-bold' : ''}>{v}%</span>
                            </div>
                            <div className="h-1.5 rounded bg-line relative overflow-hidden">
                              <div
                                className="h-full"
                                style={{
                                  width: `${Math.min(100, v)}%`,
                                  background: over ? '#ef4444' : '#16a34a',
                                  boxShadow: over ? '0 0 10px #ef4444' : undefined,
                                }}
                              />
                              <div
                                className="absolute top-0 h-full w-0.5 bg-white/60"
                                style={{ left: `${lim.max_sector * 100}%` }}
                              />
                            </div>
                          </div>
                        )
                      })}
                    </div>
                  </div>
                </div>
              </Card>
            </div>

            <div className="grid md:grid-cols-5 gap-3 mb-6">
              {[
                ['Bad day (VaR 95%)', pct(p.metrics.var95_daily, 2), '1 day in 20 you could lose at least this'],
                ['Very bad days (CVaR)', pct(p.metrics.cvar95_daily, 2), 'average of the worst 5% of days'],
                ['Yearly bumpiness', pct(p.metrics.vol_annual, 1), 'annual volatility'],
                ['Beta vs NIFTY', p.metrics.beta, 'moves this much per 1% NIFTY move'],
                [
                  'Worst fall (2y backtest)',
                  pct(p.metrics.max_drawdown_2y, 1),
                  `limit ${pct(p.limits.max_drawdown, 0)}`,
                ],
              ].map(([a, b, c]) => (
                <Card key={a as string}>
                  <p className="text-[11px] text-slate-400">{a}</p>
                  <p className="text-2xl font-bold mt-1">{b}</p>
                  <p className="text-[10px] text-slate-500 mt-1">{c}</p>
                </Card>
              ))}
            </div>

            <Card className="mb-6" glow="#ef4444">
              <div className="flex items-center gap-3 mb-4">
                <CloudLightning color="#ef4444" />
                <div>
                  <Eyebrow color="#15803d">Station 9 · weather the storm</Eyebrow>
                  <p className="text-sm text-slate-400">Replay real crises on this exact portfolio.</p>
                </div>
              </div>
              <div className="grid md:grid-cols-3 gap-4">
                {p.stress
                  .filter((s: any) => s.path)
                  .map((s: any, i: number) => (
                    <div key={s.scenario} className="rounded-xl border border-line p-4">
                      <div className="flex justify-between items-start">
                        <p className="text-sm font-semibold">{s.label}</p>
                        <button
                          onClick={() => setStorm(i + 1 + Math.random())}
                          className="text-xs flex items-center gap-1 text-sky-400"
                        >
                          <Play size={12} /> play
                        </button>
                      </div>
                      <div className="h-28 mt-2">
                        <ResponsiveContainer>
                          <LineChart key={storm} data={s.path.map((v: number, k: number) => ({ k, v: v * capital }))}>
                            <YAxis hide domain={['auto', 'auto']} />
                            <ReferenceLine y={capital} stroke="#52625a" strokeDasharray="3 3" />
                            <Line
                              type="monotone"
                              dataKey="v"
                              stroke={s.portfolio_return < 0 ? '#ef4444' : '#22c55e'}
                              dot={false}
                              strokeWidth={2}
                              animationDuration={2500}
                            />
                            <Tooltip
                              contentStyle={{ background: '#ffffff', border: '1px solid #e6ebe4' }}
                              formatter={(v: any) => inr(Number(v))}
                              labelFormatter={() => ''}
                            />
                          </LineChart>
                        </ResponsiveContainer>
                      </div>
                      <div className="flex justify-between text-xs mt-2">
                        <span>
                          Portfolio{' '}
                          <b className={s.portfolio_return < 0 ? 'text-red-400' : 'text-emerald-400'}>
                            {pct(s.portfolio_return, 1)}
                          </b>
                        </span>
                        <span>
                          NIFTY <b>{pct(s.nifty_return, 1)}</b>
                        </span>
                      </div>
                      <p className="text-[11px] text-slate-500 mt-1">
                        Worst holding: {s.worst_holding} ({pct(s.worst_holding_return, 0)})
                      </p>
                    </div>
                  ))}
              </div>
              {p.stress
                .filter((s: any) => s.scenario === 'rate_hike_50bp')
                .map((s: any) => (
                  <div key="rh" className="mt-4 rounded-xl border border-amber-500/40 bg-amber-500/5 p-4">
                    <p className="text-sm font-semibold">{s.label}</p>
                    <p className="text-xs text-slate-300 mt-1">
                      Expected 5-day move vs NIFTY:{' '}
                      <b className={s.portfolio_excess_vs_nifty < 0 ? 'text-red-400' : 'text-emerald-400'}>
                        {pct(s.portfolio_excess_vs_nifty, 2)}
                      </b>
                      . Most hurt: {s.most_hurt.map((m: any) => `${m[0]} (${pct(m[1], 1)})`).join(', ')}
                    </p>
                  </div>
                ))}
            </Card>

            <div className="grid lg:grid-cols-2 gap-5 mb-6">
              <Card>
                <Eyebrow>Backtest · this portfolio over the last 2 years (₹1 → )</Eyebrow>
                <div className="h-52 mt-3">
                  <ResponsiveContainer>
                    <LineChart data={p.metrics.equity_curve}>
                      <XAxis dataKey="date" tick={{ fill: '#6b7a70', fontSize: 10 }} minTickGap={50} />
                      <YAxis domain={['auto', 'auto']} tick={{ fill: '#6b7a70', fontSize: 10 }} />
                      <Tooltip contentStyle={{ background: '#ffffff', border: '1px solid #e6ebe4' }} />
                      <Line type="monotone" dataKey="value" stroke="#d97706" dot={false} strokeWidth={2} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </Card>
              <Card>
                <Eyebrow>The hidden cost of trading · buying this portfolio once</Eyebrow>
                <div className="h-52 mt-3">
                  <ResponsiveContainer>
                    <BarChart
                      data={[
                        ['Brokerage', costs.brokerage],
                        ['STT', costs.stt],
                        ['Stamp duty', costs.stamp],
                        ['GST', costs.gst],
                        ['Exchange', costs.exch],
                      ].map(([n, v]) => ({ n, v }))}
                    >
                      <XAxis dataKey="n" tick={{ fill: '#6b7a70', fontSize: 11 }} />
                      <YAxis tick={{ fill: '#6b7a70', fontSize: 10 }} tickFormatter={(v) => inr(v)} width={60} />
                      <Tooltip
                        contentStyle={{ background: '#ffffff', border: '1px solid #e6ebe4' }}
                        formatter={(v: any) => inr(Number(v))}
                      />
                      <Bar dataKey="v" fill="#f97316" radius={4} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
                <p className="text-xs text-slate-400">
                  Total ≈ <b>{inr(costs.total)}</b> each time you buy, and again when you sell. Overtrading quietly eats
                  returns (Barber & Odean 2000).
                </p>
              </Card>
            </div>
            <Disclosure />
          </>
        )
      )}
      <div className="flex justify-end mt-6">
        <button onClick={() => nav('/judge')} className="px-5 py-2.5 rounded-xl bg-white text-black font-semibold">
          Next: Report card & control room →
        </button>
      </div>
    </div>
  )
}
