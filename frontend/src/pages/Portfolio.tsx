import { useEffect, useMemo, useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { AnimatePresence, motion } from 'framer-motion'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { Bar, BarChart, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import {
  ArrowLeft,
  ArrowRight,
  Check,
  ChevronDown,
  CloudLightning,
  Coins,
  Info,
  Landmark,
  Play,
  ShieldAlert,
  SlidersHorizontal,
  TrendingDown,
  Wallet,
} from 'lucide-react'
import { api, inr, pct } from '../api'
import { getProfile, markVisited, riskLimits } from '../progress'
import { isHistorical, type Portfolio as PortfolioData, type RateHikeStress, type StressResult } from '../types'
import { Skeleton } from '../components/ui'
import MoneyPlan, { computePlan, DEFAULT_PLAN, type PlanInputs } from '../components/portfolio/MoneyPlan'
import Holdings from '../components/portfolio/Holdings'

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

const STEPS = [
  { n: 1, title: 'Your money', sub: 'What you can afford', icon: Wallet },
  { n: 2, title: 'Your portfolio', sub: 'Where it goes', icon: Coins },
  { n: 3, title: 'What could happen', sub: 'Good and bad days', icon: CloudLightning },
] as const

const card = 'rounded-3xl bg-white ring-1 ring-black/5 shadow-[0_10px_40px_-20px_#0f2e2240]'

function SectionHead({
  icon: Icon,
  title,
  sub,
  tone = 'green',
}: {
  icon: typeof Wallet
  title: string
  sub: string
  tone?: 'green' | 'red' | 'amber'
}) {
  const c = { green: 'bg-green-50 text-green-700', red: 'bg-red-50 text-red-600', amber: 'bg-amber-50 text-amber-700' }[
    tone
  ]
  return (
    <div className="flex items-center gap-3">
      <span className={`w-9 h-9 rounded-xl flex items-center justify-center ${c}`}>
        <Icon size={18} />
      </span>
      <div>
        <h2 className="text-[17px] font-semibold tracking-tight">{title}</h2>
        <p className="text-[12.5px] text-sage-600">{sub}</p>
      </div>
    </div>
  )
}

export default function Portfolio() {
  const nav = useNavigate()
  useEffect(() => {
    markVisited('s8')
    markVisited('s9')
  }, [])
  const profile = getProfile()
  const [params, setParams] = useSearchParams()
  const step = (Number(params.get('step')) || 1) as 1 | 2 | 3
  const setStep = (s: 1 | 2 | 3) => setParams(s === 1 ? {} : { step: String(s) })
  const [plan, setPlan] = useState<PlanInputs>(() => {
    try {
      return { ...DEFAULT_PLAN, ...JSON.parse(localStorage.getItem('money-plan') || '{}') }
    } catch {
      return DEFAULT_PLAN
    }
  })
  useEffect(() => localStorage.setItem('money-plan', JSON.stringify(plan)), [plan])
  const money = useMemo(() => computePlan(plan, profile?.label), [plan, profile?.label])
  // the amount the "what could happen" step is sized on: your one-time amount plus a year of SIP
  const amount = Math.max(10_000, money.oneTimeStocks + money.monthlyStocks * 12)
  const amountLabel = money.oneTimeStocks
    ? `your ${inr(money.oneTimeStocks)} one-time plus a year of ${inr(money.monthlyStocks)}/month`
    : `a year of ${inr(money.monthlyStocks)}/month`

  const q = useQuery({
    queryKey: ['portfolio', profile?.label],
    queryFn: () => api.portfolio(riskLimits(profile), 1_000_000),
  })
  const scores = useQuery({ queryKey: ['scores'], queryFn: api.scores })
  const p = q.data
  const go = (s: 1 | 2 | 3) => {
    setStep(s)
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  return (
    <div className="mx-auto max-w-6xl px-5 py-8">
      {/* header */}
      <div className="flex flex-wrap items-end gap-4 mb-6">
        <div>
          <p className="text-[12px] font-medium text-green-700">Portfolio planner</p>
          <h1 className="text-3xl md:text-[34px] font-bold tracking-tight leading-tight">Plan your first portfolio</h1>
          <p className="text-sage-600 mt-1">
            Three short steps: what you can afford, where it goes, and what could happen to it.
          </p>
        </div>
        <div className="ml-auto flex gap-2 text-[11.5px]">
          <span className="px-3 py-1.5 rounded-full bg-white ring-1 ring-black/5">
            Risk profile: <b>{profile?.label ?? 'Balanced'}</b>
            {!profile && (
              <button onClick={() => nav('/know-yourself')} className="ml-1 text-green-700 underline">
                set yours
              </button>
            )}
          </span>
          <span className="px-3 py-1.5 rounded-full bg-amber-50 text-amber-800 ring-1 ring-amber-200">
            Paper money · no real trades
          </span>
        </div>
      </div>

      {/* stepper */}
      <div className={`${card} p-2 mb-6 grid grid-cols-3 gap-1`}>
        {STEPS.map((s) => {
          const active = step === s.n,
            done = step > s.n
          return (
            <button
              key={s.n}
              onClick={() => go(s.n)}
              className={`relative flex items-center gap-3 rounded-2xl px-4 py-3 text-left transition ${active ? 'bg-forest text-white' : 'hover:bg-[#f3f7f1]'}`}
            >
              <span
                className={`w-8 h-8 shrink-0 rounded-full flex items-center justify-center text-sm font-bold ${active ? 'bg-white text-forest' : done ? 'bg-green-600 text-white' : 'bg-[#eef3ec] text-sage-600'}`}
              >
                {done ? <Check size={16} /> : s.n}
              </span>
              <span className="min-w-0">
                <span className="block text-[14px] font-semibold leading-tight">{s.title}</span>
                <span className={`block text-[11.5px] ${active ? 'text-white/70' : 'text-sage-500'}`}>{s.sub}</span>
              </span>
            </button>
          )
        })}
      </div>

      <AnimatePresence mode="wait">
        <motion.div
          key={step}
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0, y: -6 }}
          transition={{ duration: 0.2 }}
        >
          {step === 1 && (
            <>
              <MoneyPlan value={plan} onChange={setPlan} profileLabel={profile?.label} />
              <NextBar
                onNext={() => go(2)}
                label="See where it goes"
                disabled={money.overspending}
                note={
                  money.overspending
                    ? 'Fix the monthly budget first'
                    : `You'll invest ${inr(money.monthlyStocks)} every month${money.oneTimeStocks ? ` and ${inr(money.oneTimeStocks)} now` : ''}.`
                }
              />
            </>
          )}

          {step === 2 &&
            (q.isLoading || !p ? (
              <Skeleton className="h-96" />
            ) : (
              <>
                <div className={`${card} px-6 py-5 mb-5 flex flex-wrap items-center gap-6`}>
                  <div className="flex-1 min-w-[260px]">
                    <p className="text-[13px] text-sage-600">In one sentence</p>
                    <p className="text-[18px] font-semibold leading-snug mt-1">
                      Your {inr(money.monthlyStocks)} every month
                      {money.oneTimeStocks ? ` (plus ${inr(money.oneTimeStocks)} now)` : ''} is spread across{' '}
                      <span className="text-green-700">
                        {Object.keys(p.weights).filter((k) => k !== 'CASH').length} companies
                      </span>{' '}
                      in <span className="text-green-700">{Object.keys(p.sectors).length} sectors</span>, with{' '}
                      {pct(p.weights.CASH ?? 0, 0)} kept aside as a cash buffer.
                    </p>
                  </div>
                  <div className="text-[12px] text-sage-600 max-w-[260px] flex gap-2">
                    <Info size={14} className="shrink-0 mt-0.5 text-green-700" />
                    No company gets more than {pct(p.limits.max_position, 0)} and no sector more than{' '}
                    {pct(p.limits.max_sector, 0)}: if one goes wrong, the rest keep you steady.
                  </div>
                </div>
                <Holdings
                  p={p}
                  stocks={scores.data?.stocks ?? []}
                  oneTime={money.oneTimeStocks}
                  monthly={money.monthlyStocks}
                />
                <div className="mt-5">
                  <AdjustYourself p={p} stocks={scores.data?.stocks ?? []} />
                </div>
                <NextBar
                  onBack={() => go(1)}
                  onNext={() => go(3)}
                  label="See what could happen"
                  note="Next: how this portfolio did in real crises."
                />
              </>
            ))}

          {step === 3 &&
            (q.isLoading || !p ? (
              <Skeleton className="h-96" />
            ) : (
              <>
                <WhatCouldHappen p={p} amount={amount} amountLabel={amountLabel} monthly={money.monthlyStocks} />
                <NextBar
                  onBack={() => go(2)}
                  onNext={() => nav('/judge')}
                  label="Finish: report card"
                  note="Research & education · paper trading only."
                />
              </>
            ))}
        </motion.div>
      </AnimatePresence>
      {q.isError && <p className="text-red-600 mt-4">{String(q.error)}</p>}
    </div>
  )
}

function NextBar({
  onNext,
  onBack,
  label,
  note,
  disabled,
}: {
  onNext: () => void
  onBack?: () => void
  label: string
  note?: string
  disabled?: boolean
}) {
  return (
    <div className="mt-6 flex flex-wrap items-center gap-3">
      {onBack && (
        <button
          onClick={onBack}
          className="px-4 py-2.5 rounded-xl ring-1 ring-black/10 bg-white text-sage-800 font-medium flex items-center gap-1.5 hover:bg-[#f7faf5]"
        >
          <ArrowLeft size={16} /> Back
        </button>
      )}
      {note && <p className="text-[13px] text-sage-600">{note}</p>}
      <button
        onClick={onNext}
        disabled={disabled}
        className="ml-auto px-5 py-3 rounded-xl bg-forest text-white font-semibold flex items-center gap-2 shadow-[0_10px_24px_-10px_#0f5c32] disabled:opacity-40 hover:translate-y-[-1px] transition"
      >
        {label} <ArrowRight size={16} />
      </button>
    </div>
  )
}

/** Plain-language risk: everything in rupees of the user's own plan; jargon tucked away. */
function WhatCouldHappen({
  p,
  amount,
  amountLabel,
  monthly,
}: {
  p: PortfolioData
  amount: number
  amountLabel: string
  monthly: number
}) {
  const [storm, setStorm] = useState(0)
  const [advanced, setAdvanced] = useState(false)
  const crises = p.stress.filter(isHistorical)
  const rate = p.stress.filter((s: StressResult): s is RateHikeStress => !isHistorical(s))
  const badDay = p.metrics.var95_daily * amount
  const worstFall = p.metrics.max_drawdown_2y * amount
  const costs = buyCosts(amount * (1 - (p.weights.CASH ?? 0.1)))
  const sipCost = buyCosts(monthly)
  return (
    <div className="flex flex-col gap-5">
      <div className={`${card} p-6`}>
        <SectionHead
          icon={TrendingDown}
          title="Normal ups and downs"
          sub={`Shown on ${amountLabel} (${inr(amount)}).`}
          tone="amber"
        />
        <div className="grid sm:grid-cols-3 gap-3 mt-5">
          {[
            {
              t: 'A bad day',
              v: `−${inr(Math.abs(badDay))}`,
              s: 'About 1 trading day in 20 you could lose at least this much. It usually comes back; it is normal.',
            },
            {
              t: 'The worst stretch (last 2 years)',
              v: `−${inr(Math.abs(worstFall))}`,
              s: `A ${pct(p.metrics.max_drawdown_2y, 1)} fall from a peak. Your limit is ${pct(p.limits.max_drawdown, 0)}: ${p.drawdown_note.toLowerCase()}.`,
            },
            {
              t: 'Compared with the market',
              v: p.metrics.beta < 1 ? 'Calmer' : 'Bumpier',
              s: `When the NIFTY 50 moves 1%, this portfolio tends to move about ${p.metrics.beta.toFixed(2)}%.`,
            },
          ].map((k) => (
            <div key={k.t} className="rounded-2xl bg-[#f8fbf6] ring-1 ring-black/5 p-4">
              <p className="text-[12px] text-sage-600">{k.t}</p>
              <p className="text-[24px] font-bold tracking-tight tabular-nums mt-1">{k.v}</p>
              <p className="text-[12px] text-sage-600 mt-1 leading-relaxed">{k.s}</p>
            </div>
          ))}
        </div>
      </div>

      <div className={`${card} p-6`}>
        <SectionHead
          icon={CloudLightning}
          title="If a real crisis happened again"
          sub="We replayed this exact portfolio through real market crashes."
          tone="red"
        />
        <div
          className={`grid gap-4 mt-5 ${crises.length >= 3 ? 'md:grid-cols-3' : crises.length === 2 ? 'md:grid-cols-2' : ''}`}
        >
          {crises.map((s, i) => {
            const after = amount * (1 + s.portfolio_return)
            const better = s.portfolio_return > s.nifty_return
            return (
              <div
                key={s.scenario}
                className="rounded-2xl ring-1 ring-black/5 p-4 bg-gradient-to-b from-white to-[#fbf8f6]"
              >
                <div className="flex justify-between items-start gap-2">
                  <p className="text-[13.5px] font-semibold leading-snug">{s.label}</p>
                  <button
                    onClick={() => setStorm(i + 1 + Math.random())}
                    className="text-[11.5px] flex items-center gap-1 text-green-700 shrink-0"
                    aria-label={`Replay ${s.label}`}
                  >
                    <Play size={12} /> replay
                  </button>
                </div>
                <p className="text-[13px] text-sage-700 mt-2 leading-relaxed">
                  Your {inr(amount)} would have become{' '}
                  <b className={s.portfolio_return < 0 ? 'text-red-600' : 'text-green-700'}>{inr(after)}</b> (
                  {pct(s.portfolio_return, 1)}).
                </p>
                <div className="h-20 mt-2">
                  <ResponsiveContainer>
                    <LineChart key={storm} data={s.path.map((v: number, k: number) => ({ k, v: v * amount }))}>
                      <YAxis hide domain={['auto', 'auto']} />
                      <ReferenceLine y={amount} stroke="#94a3b8" strokeDasharray="3 3" />
                      <Line
                        type="monotone"
                        dataKey="v"
                        stroke={s.portfolio_return < 0 ? '#ef4444' : '#16a34a'}
                        dot={false}
                        strokeWidth={2}
                        isAnimationActive={storm > 0}
                        animationDuration={2000}
                      />
                      <Tooltip
                        contentStyle={{ background: '#fff', border: '1px solid #e6ebe4', fontSize: 12 }}
                        formatter={(v) => inr(Number(v))}
                        labelFormatter={() => ''}
                      />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
                <p className={`text-[12px] mt-1 ${better ? 'text-green-700' : 'text-sage-600'}`}>
                  {better
                    ? `Held up better than the market (NIFTY ${pct(s.nifty_return, 1)}).`
                    : `The market did ${pct(s.nifty_return, 1)}.`}
                </p>
                <p className="text-[11.5px] text-sage-500">
                  Hardest hit: {s.worst_holding} ({pct(s.worst_holding_return, 0)})
                </p>
              </div>
            )
          })}
        </div>
        {rate.map((s) => (
          <div key="rh" className="mt-4 rounded-2xl bg-amber-50 ring-1 ring-amber-200 p-4 flex gap-3">
            <Landmark size={18} className="text-amber-700 shrink-0 mt-0.5" />
            <p className="text-[13px] text-amber-900 leading-relaxed">
              <b>If RBI raises interest rates:</b> after the last 6 real hikes, a portfolio like this moved{' '}
              <b>
                {s.portfolio_excess_vs_nifty > 0 ? '+' : ''}
                {pct(s.portfolio_excess_vs_nifty, 2)}
              </b>{' '}
              compared with the market within 5 days
              {s.portfolio_excess_vs_nifty >= 0 ? ' (it held up)' : ' (it lagged)'}. The most affected:{' '}
              {s.most_hurt.map(([sym, move]) => `${sym} (${pct(move, 1)})`).join(', ')}.
            </p>
          </div>
        ))}
        <p className="text-[12px] text-sage-500 mt-3 flex gap-1.5">
          <ShieldAlert size={13} className="shrink-0 mt-0.5" />
          Crashes feel scary while they happen. People who kept investing through 2020 recovered; people who sold at the
          bottom locked in the loss.
        </p>
      </div>

      <div className={`${card} p-6`}>
        <SectionHead
          icon={Coins}
          title="What it costs to buy"
          sub="Every purchase has small charges. Buying and selling often adds up."
        />
        <div className="grid md:grid-cols-[1fr_1.2fr] gap-6 mt-4 items-center">
          <div className="text-[14px] text-sage-800 leading-relaxed">
            <p>
              Buying this portfolio once ({inr(amount * (1 - (p.weights.CASH ?? 0.1)))}) costs about{' '}
              <b>{inr(costs.total)}</b> in charges.
            </p>
            {monthly > 0 && (
              <p className="mt-1">
                Each monthly SIP of {inr(monthly)} costs about <b>{inr(sipCost.total)}</b>.
              </p>
            )}
            <p className="text-[12px] text-sage-500 mt-2">
              You pay similar charges again when you sell, so trading a lot quietly eats returns (Barber &amp; Odean
              2000).
            </p>
          </div>
          <div className="h-40">
            <ResponsiveContainer>
              <BarChart
                data={[
                  ['Brokerage', costs.brokerage],
                  ['STT (tax)', costs.stt],
                  ['Stamp duty', costs.stamp],
                  ['GST', costs.gst],
                  ['Exchange', costs.exch],
                ].map(([n, v]) => ({ n, v }))}
              >
                <XAxis dataKey="n" tick={{ fill: '#6b7a70', fontSize: 11 }} tickLine={false} axisLine={false} />
                <YAxis hide />
                <Tooltip
                  contentStyle={{ background: '#fff', border: '1px solid #e6ebe4', fontSize: 12 }}
                  formatter={(v) => inr(Number(v))}
                />
                <Bar dataKey="v" fill="#16a34a" radius={[6, 6, 0, 0]} isAnimationActive={false} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className={card}>
        <button onClick={() => setAdvanced(!advanced)} className="w-full px-6 py-4 flex items-center gap-3 text-left">
          <SectionHead
            icon={Info}
            title="Details for experienced investors"
            sub="Value-at-Risk, CVaR, volatility, beta and the 2-year backtest."
          />
          <ChevronDown size={18} className={`ml-auto text-sage-500 transition ${advanced ? 'rotate-180' : ''}`} />
        </button>
        {advanced && (
          <div className="px-6 pb-6 border-t border-line pt-4">
            <div className="grid sm:grid-cols-5 gap-3">
              {[
                ['VaR 95% (1 day)', pct(p.metrics.var95_daily, 2)],
                ['CVaR 95%', pct(p.metrics.cvar95_daily, 2)],
                ['Volatility (annual)', pct(p.metrics.vol_annual, 1)],
                ['Beta vs NIFTY', p.metrics.beta.toFixed(2)],
                ['Max drawdown (2y)', pct(p.metrics.max_drawdown_2y, 1)],
              ].map(([a, b]) => (
                <div key={a} className="rounded-xl bg-[#f8fbf6] p-3">
                  <p className="text-[11px] text-sage-500">{a}</p>
                  <p className="text-lg font-bold tabular-nums">{b}</p>
                </div>
              ))}
            </div>
            <p className="text-[12px] text-sage-600 mt-4 mb-1">
              Backtest: ₹1 in this portfolio over the last 2 years · method: {p.method}
            </p>
            <div className="h-48">
              <ResponsiveContainer>
                <LineChart data={p.metrics.equity_curve}>
                  <XAxis dataKey="date" tick={{ fill: '#6b7a70', fontSize: 10 }} minTickGap={60} tickLine={false} />
                  <YAxis
                    domain={['auto', 'auto']}
                    tick={{ fill: '#6b7a70', fontSize: 10 }}
                    width={40}
                    tickLine={false}
                    axisLine={false}
                  />
                  <Tooltip contentStyle={{ background: '#fff', border: '1px solid #e6ebe4', fontSize: 12 }} />
                  <Line type="monotone" dataKey="value" stroke="#16a34a" dot={false} strokeWidth={2} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}

/** Optional: drag the weights yourself; limits light up when broken. */
function AdjustYourself({ p, stocks }: { p: PortfolioData; stocks: { symbol: string; sector: string }[] }) {
  const [open, setOpen] = useState(false)
  const base = useMemo(
    () =>
      Object.entries(p.weights)
        .filter(([k]) => k !== 'CASH')
        .sort((a, b) => b[1] - a[1]),
    [p],
  )
  const [mine, setMine] = useState<Record<string, number>>(() =>
    Object.fromEntries(base.map(([k, v]) => [k, Math.round(v * 100)])),
  )
  const secMap = Object.fromEntries(stocks.map((s) => [s.symbol, s.sector]))
  const total = Object.values(mine).reduce((a, b) => a + b, 0)
  const sectors: Record<string, number> = {}
  Object.entries(mine).forEach(([k, v]) => {
    const s = secMap[k] || 'Other'
    sectors[s] = (sectors[s] || 0) + v
  })
  const hhi = Object.values(mine).reduce((a, v) => a + Math.pow(v / (total || 1), 2), 0)
  const div = total ? 1 - hhi : 0
  return (
    <div className={card}>
      <button onClick={() => setOpen(!open)} className="w-full px-6 py-4 flex items-center gap-3 text-left">
        <SectionHead
          icon={SlidersHorizontal}
          title="Want to change it? Adjust it yourself"
          sub="Optional. Move the sliders; anything that breaks a safety limit turns red."
        />
        <ChevronDown size={18} className={`ml-auto text-sage-500 transition ${open ? 'rotate-180' : ''}`} />
      </button>
      {open && (
        <div className="grid md:grid-cols-[1fr_220px] gap-6 px-6 pb-6 pt-4 border-t border-line">
          <div className="flex flex-col gap-2.5">
            {Object.entries(mine).map(([k, v]) => {
              const over = v / 100 > p.limits.max_position + 1e-9
              return (
                <div key={k} className="flex items-center gap-3">
                  <span className="w-24 text-[12.5px] font-semibold">{k}</span>
                  <input
                    type="range"
                    min={0}
                    max={40}
                    value={v}
                    aria-label={`${k} allocation percent`}
                    onChange={(e) => setMine((m) => ({ ...m, [k]: Number(e.target.value) }))}
                    className={`flex-1 ${over ? 'accent-red-600' : 'accent-green-600'}`}
                  />
                  <span className={`w-11 text-right text-[13px] font-bold tabular-nums ${over ? 'text-red-600' : ''}`}>
                    {v}%
                  </span>
                </div>
              )
            })}
            <p className={`text-[12px] mt-1 ${total > 100 ? 'text-red-600 font-semibold' : 'text-sage-600'}`}>
              Invested {total}% · cash {Math.max(0, 100 - total)}%{total > 100 && ': that is more than 100%'}
            </p>
          </div>
          <div className="flex flex-col gap-3">
            <div className="rounded-2xl bg-[#f8fbf6] p-4 text-center">
              <p className="text-[12px] text-sage-600">Spread-out score</p>
              <p
                className={`text-3xl font-bold ${div > 0.8 ? 'text-green-700' : div > 0.6 ? 'text-amber-600' : 'text-red-600'}`}
              >
                {Math.round(div * 100)}
              </p>
              <p className="text-[11px] text-sage-500">
                {div > 0.8 ? 'Well diversified' : div > 0.6 ? 'Somewhat concentrated' : 'Too concentrated'}
              </p>
            </div>
            {Object.entries(sectors)
              .sort((a, b) => b[1] - a[1])
              .map(([s, v]) => {
                const over = v / 100 > p.limits.max_sector + 1e-9
                return (
                  <div key={s} className="text-[11.5px]">
                    <div className="flex justify-between">
                      <span>{s}</span>
                      <span className={over ? 'text-red-600 font-bold' : 'tabular-nums'}>{v}%</span>
                    </div>
                    <div className="h-1.5 rounded-full bg-[#eef3ec] overflow-hidden">
                      <div
                        className="h-full rounded-full"
                        style={{ width: `${Math.min(100, v)}%`, background: over ? '#ef4444' : '#16a34a' }}
                      />
                    </div>
                  </div>
                )
              })}
          </div>
        </div>
      )}
    </div>
  )
}
