import { useEffect, useMemo, useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { motion } from 'framer-motion'
import { useNavigate } from 'react-router-dom'
import { Area, CartesianGrid, Legend, Line, ResponsiveContainer, Tooltip, XAxis, YAxis, ComposedChart } from 'recharts'
import { api, inr, pct } from '../api'
import { markVisited } from '../progress'
import { Card, Eyebrow, Skeleton, SourceLink, StationHeader } from '../components/ui'

const PRESETS = [
  { year: '2008-01-01', label: '2008 · before the global crash' },
  { year: '2015-01-01', label: '2015' },
  { year: '2020-02-01', label: 'Feb 2020 · just before COVID' },
  { year: '2022-04-01', label: 'Apr 2022 · RBI starts hiking' },
]

export default function TimeMachine() {
  const nav = useNavigate()
  const [start, setStart] = useState('2015-01-01')
  const [amount, setAmount] = useState(10000)
  useEffect(() => {
    markVisited('s0')
    markVisited('s1')
  }, [])
  const q = useQuery({ queryKey: ['tm', start, amount], queryFn: () => api.timeMachine(start, amount) })
  const series = useMemo(() => q.data?.series ?? [], [q.data])
  const last = series[series.length - 1]
  const years = useMemo(
    () => (series.length ? (new Date(last.date).getTime() - new Date(series[0].date).getTime()) / 3.156e10 : 0),
    [series, last],
  )

  return (
    <div className="mx-auto max-w-6xl px-5 py-10">
      <StationHeader
        n="0–1"
        title="Why invest? · The Time Machine"
        color="#15803d"
        subtitle="Go back in time with real money. Watch what cash, a fixed deposit, gold and the NIFTY 50 did with it."
      />

      {/* Station 0: inflation */}
      <Card className="mb-6" glow="#16a34a">
        <div className="grid md:grid-cols-[1fr_1.2fr] gap-6 items-center">
          <div>
            <Eyebrow color="#15803d">Station 0 · money that sits still</Eyebrow>
            <h2 className="text-2xl font-bold mt-2">Your {inr(amount)} under the mattress</h2>
            <p className="text-slate-400 mt-2 text-sm">
              Prices rise every year (about 5–6% in India). Cash that doesn't grow buys less and less.
            </p>
          </div>
          <div className="flex items-end gap-3 h-40">
            {[0, 5, 10, 15, 20].map((y) => {
              const v = amount / Math.pow(1.055, y)
              return (
                <div key={y} className="flex-1 flex flex-col items-center gap-1">
                  <span className="text-[11px] text-slate-300">{inr(v)}</span>
                  <motion.div
                    initial={{ height: 0 }}
                    animate={{ height: `${(v / amount) * 120}px` }}
                    transition={{ delay: y / 30, duration: 0.8 }}
                    className="w-full rounded-t-lg bg-gradient-to-t from-violet-700 to-violet-400"
                  />
                  <span className="text-[11px] text-slate-500">{y === 0 ? 'today' : `+${y}y`}</span>
                </div>
              )
            })}
          </div>
        </div>
      </Card>

      {/* Station 1: the race */}
      <Card>
        <div className="flex flex-wrap items-end gap-4 mb-4">
          <div>
            <Eyebrow color="#15803d">Station 1 · the race</Eyebrow>
            <p className="text-sm text-slate-400 mt-1">Pick a starting point and an amount.</p>
          </div>
          <div className="flex flex-wrap gap-2 ml-auto">
            {PRESETS.map((p) => (
              <button
                key={p.year}
                onClick={() => setStart(p.year)}
                className={`text-xs px-3 py-1.5 rounded-lg border ${start === p.year ? 'bg-emerald-400 text-black border-emerald-400' : 'border-line hover:border-slate-500'}`}
              >
                {p.label}
              </button>
            ))}
            <select
              aria-label="Starting amount"
              value={amount}
              onChange={(e) => setAmount(Number(e.target.value))}
              className="bg-ink border border-line rounded-lg text-xs px-2"
            >
              {[1000, 10000, 100000].map((a) => (
                <option key={a} value={a}>
                  {inr(a)}
                </option>
              ))}
            </select>
          </div>
        </div>

        {q.isLoading ? (
          <Skeleton className="h-80" />
        ) : q.isError ? (
          <p className="text-red-400">Could not load data: {String(q.error)}</p>
        ) : (
          <>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-5">
              {[
                { k: 'cash_real', label: 'Cash (after inflation)', color: '#16a34a' },
                { k: 'fd', label: 'Fixed deposit (6.5%)', color: '#6b7a70' },
                { k: 'gold', label: 'Gold', color: '#d97706' },
                { k: 'nifty', label: 'NIFTY 50', color: '#16a34a' },
              ].map((s) => (
                <motion.div
                  key={s.k}
                  initial={{ opacity: 0, y: 8 }}
                  animate={{ opacity: 1, y: 0 }}
                  className="rounded-xl border border-line p-3"
                  style={{ borderColor: s.color + '55' }}
                >
                  <p className="text-[11px] text-slate-400">{s.label}</p>
                  <p className="text-2xl font-extrabold" style={{ color: s.color }}>
                    {last?.[s.k] ? inr(last[s.k]) : '—'}
                  </p>
                  <p className="text-[11px] text-slate-500">
                    {last?.[s.k] ? `${(last[s.k] / amount).toFixed(1)}× in ${years.toFixed(1)} years` : ''}
                  </p>
                </motion.div>
              ))}
            </div>
            <div className="h-80">
              <ResponsiveContainer>
                <ComposedChart data={series}>
                  <defs>
                    <linearGradient id="ng" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0%" stopColor="#16a34a" stopOpacity={0.35} />
                      <stop offset="100%" stopColor="#16a34a" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid stroke="#e2e8e0" vertical={false} />
                  <XAxis dataKey="date" tick={{ fill: '#6b7a70', fontSize: 11 }} minTickGap={60} />
                  <YAxis tick={{ fill: '#6b7a70', fontSize: 11 }} tickFormatter={(v) => inr(v)} width={80} />
                  <Tooltip
                    contentStyle={{ background: '#ffffff', border: '1px solid #e6ebe4' }}
                    formatter={(v: any) => inr(Number(v))}
                  />
                  <Legend />
                  <Area
                    type="monotone"
                    dataKey="nifty"
                    name="NIFTY 50"
                    stroke="#16a34a"
                    fill="url(#ng)"
                    strokeWidth={2}
                  />
                  <Line type="monotone" dataKey="gold" name="Gold" stroke="#d97706" dot={false} strokeWidth={2} />
                  <Line
                    type="monotone"
                    dataKey="fd"
                    name="Fixed deposit"
                    stroke="#6b7a70"
                    dot={false}
                    strokeDasharray="5 5"
                  />
                  <Line type="monotone" dataKey="cash_real" name="Cash (real value)" stroke="#16a34a" dot={false} />
                </ComposedChart>
              </ResponsiveContainer>
            </div>
            <div className="grid md:grid-cols-3 gap-3 mt-5">
              <div className="rounded-xl bg-ink/60 border border-line p-4">
                <p className="text-xs text-slate-400">NIFTY yearly growth (CAGR)</p>
                <p className="text-2xl font-bold text-emerald-400">{pct(q.data.nifty_cagr, 1)}</p>
                <p className="text-[11px] text-slate-500">Compounding: growth on top of growth.</p>
              </div>
              <div className="rounded-xl bg-ink/60 border border-line p-4">
                <p className="text-xs text-slate-400">But the worst fall along the way</p>
                <p className="text-2xl font-bold text-red-400">{pct(q.data.worst_drawdown, 0)}</p>
                <p className="text-[11px] text-slate-500">
                  around {q.data.worst_drawdown_date}. Returns come with bumps.
                </p>
              </div>
              <div className="rounded-xl bg-ink/60 border border-line p-4">
                <p className="text-xs text-slate-400">Best day / worst day</p>
                <p className="text-2xl font-bold">
                  <span className="text-emerald-400">+{pct(q.data.best_day, 1)}</span> /{' '}
                  <span className="text-red-400">{pct(q.data.worst_day, 1)}</span>
                </p>
                <p className="text-[11px] text-slate-500">Missing a few best days hurts a lot.</p>
              </div>
            </div>
            <div className="mt-3 flex gap-4">
              <SourceLink href="https://finance.yahoo.com/quote/%5ENSEI/history" label="NIFTY 50 prices (yfinance)" />
              <SourceLink href="https://finance.yahoo.com/quote/GOLDBEES.NS/history" label="GOLDBEES ETF (yfinance)" />
            </div>
          </>
        )}
      </Card>
      <div className="flex justify-end mt-6">
        <button
          onClick={() => nav('/know-yourself')}
          className="px-5 py-2.5 rounded-xl bg-white text-black font-semibold"
        >
          Next: Know yourself →
        </button>
      </div>
    </div>
  )
}
