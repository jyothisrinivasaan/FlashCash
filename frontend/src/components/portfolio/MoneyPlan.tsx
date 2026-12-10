import { useMemo } from 'react'
import { motion } from 'framer-motion'
import { Area, AreaChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Info, PiggyBank, ShieldCheck, TrendingUp, Wallet } from 'lucide-react'
import { inr } from '../../api'

export type PlanInputs = { salary: number; expenses: number; savings: number; emergencyMonths: number }
export const DEFAULT_PLAN: PlanInputs = { salary: 60000, expenses: 35000, savings: 150000, emergencyMonths: 6 }

// Share of investable money that goes into stocks, by risk profile (the rest: FD / debt funds / RD).
const EQUITY_SHARE: Record<string, number> = { Careful: 0.4, Balanced: 0.6, Growth: 0.75 }
const ILLUSTRATIVE = [
  { key: 'low', label: 'Weak years', rate: 0.06, color: '#94a3b8' },
  { key: 'mid', label: 'Typical (illustrative)', rate: 0.1, color: '#16a34a' },
  { key: 'high', label: 'Strong years', rate: 0.13, color: '#0d9488' },
]

export type Plan = ReturnType<typeof computePlan>

/** Pure money-plan arithmetic: emergency fund first, then a stocks / safer split by risk profile. */
export function computePlan(i: PlanInputs, profileLabel = 'Balanced') {
  const surplus = Math.max(0, i.salary - i.expenses)
  const emergencyTarget = i.expenses * i.emergencyMonths
  const emergencyGap = Math.max(0, emergencyTarget - i.savings)
  const toEmergency = emergencyGap > 0 ? Math.min(emergencyGap, surplus * 0.5) : 0
  const investable = (surplus - toEmergency) * 0.8 // keep 20% of what's left as free money for life and goals
  const equityShare = EQUITY_SHARE[profileLabel] ?? 0.6
  const monthlyStocks = Math.round((investable * equityShare) / 100) * 100
  const monthlySafer = Math.round((investable * (1 - equityShare)) / 100) * 100
  const freeToSpend = Math.max(0, surplus - toEmergency - monthlyStocks - monthlySafer)
  const spareSavings = Math.max(0, i.savings - emergencyTarget)
  const oneTimeStocks = Math.round((spareSavings * equityShare) / 1000) * 1000
  return {
    surplus,
    emergencyTarget,
    emergencyGap,
    toEmergency,
    monthsToEmergency: toEmergency ? Math.ceil(emergencyGap / toEmergency) : 0,
    equityShare,
    monthlyStocks,
    monthlySafer,
    freeToSpend,
    oneTimeStocks,
    savingsRate: i.salary ? surplus / i.salary : 0,
    overspending: i.expenses >= i.salary,
  }
}

function sipValue(monthly: number, rate: number, years: number) {
  const r = rate / 12
  const n = years * 12
  return r ? monthly * ((Math.pow(1 + r, n) - 1) / r) * (1 + r) : monthly * n
}

function Field({
  label,
  hint,
  value,
  onChange,
  step = 1000,
}: {
  label: string
  hint: string
  value: number
  onChange: (v: number) => void
  step?: number
}) {
  return (
    <label className="flex flex-col gap-1">
      <span className="text-[12px] font-medium text-sage-700">{label}</span>
      <div className="flex items-center rounded-xl border border-line bg-white focus-within:border-green-600 focus-within:ring-2 focus-within:ring-green-600/15 px-3">
        <span className="text-sage-500 text-sm mr-1">₹</span>
        <input
          type="number"
          inputMode="numeric"
          min={0}
          step={step}
          value={value || ''}
          aria-label={label}
          onChange={(e) => onChange(Math.max(0, Number(e.target.value) || 0))}
          className="w-full py-2.5 bg-transparent outline-none text-[15px] font-semibold tabular-nums"
        />
      </div>
      <span className="text-[11px] text-sage-500">{hint}</span>
    </label>
  )
}

export default function MoneyPlan({
  value,
  onChange,
  profileLabel,
}: {
  value: PlanInputs
  onChange: (v: PlanInputs) => void
  profileLabel?: string
}) {
  const p = useMemo(() => computePlan(value, profileLabel), [value, profileLabel])
  const segments = [
    { label: 'Expenses', v: value.expenses, color: '#cbd5c4' },
    { label: 'Emergency fund', v: p.toEmergency, color: '#f59e0b' },
    { label: 'Stocks (SIP)', v: p.monthlyStocks, color: '#16a34a' },
    { label: 'Safer savings', v: p.monthlySafer, color: '#0ea5e9' },
    { label: 'Free to spend', v: p.freeToSpend, color: '#e2e8f0' },
  ].filter((s) => s.v > 0)
  const total = Math.max(value.salary, value.expenses)
  const projection = useMemo(
    () =>
      Array.from({ length: 11 }, (_, y) => {
        const [low, mid, high] = ILLUSTRATIVE.map((s) => Math.round(sipValue(p.monthlyStocks, s.rate, y)))
        return { year: y === 0 ? 'Now' : `${y}y`, invested: p.monthlyStocks * 12 * y, low, mid, high }
      }),
    [p.monthlyStocks],
  )
  const ten = projection[10]

  return (
    <section className="rounded-3xl bg-white ring-1 ring-black/5 shadow-[0_10px_40px_-20px_#0f2e2240] overflow-hidden">
      <div className="px-6 pt-5 pb-4 border-b border-line flex items-center gap-3">
        <span className="w-9 h-9 rounded-xl bg-green-50 text-green-700 flex items-center justify-center">
          <Wallet size={18} />
        </span>
        <div>
          <h2 className="text-[17px] font-semibold tracking-tight">Your money plan</h2>
          <p className="text-[12.5px] text-sage-600">
            Start from your salary: safety first, then a sensible amount for stocks.
          </p>
        </div>
        <span className="ml-auto text-[11px] px-2.5 py-1 rounded-full bg-sage-100 text-sage-700">
          Profile: <b>{profileLabel ?? 'Balanced'}</b> · {Math.round(p.equityShare * 100)}% of investing in stocks
        </span>
      </div>

      <div className="grid lg:grid-cols-[300px_1fr] gap-0">
        <div className="p-6 flex flex-col gap-4 border-b lg:border-b-0 lg:border-r border-line bg-[#fbfdf9]">
          <Field
            label="Monthly take-home salary"
            hint="After tax and PF"
            value={value.salary}
            onChange={(v) => onChange({ ...value, salary: v })}
          />
          <Field
            label="Monthly expenses"
            hint="Rent, food, bills, EMIs"
            value={value.expenses}
            onChange={(v) => onChange({ ...value, expenses: v })}
          />
          <Field
            label="Savings you already have"
            hint="Bank + FD you can access"
            value={value.savings}
            step={5000}
            onChange={(v) => onChange({ ...value, savings: v })}
          />
          <label className="flex flex-col gap-1">
            <span className="text-[12px] font-medium text-sage-700">
              Emergency fund: {value.emergencyMonths} months of expenses
            </span>
            <input
              type="range"
              min={3}
              max={12}
              value={value.emergencyMonths}
              aria-label="Emergency fund months"
              onChange={(e) => onChange({ ...value, emergencyMonths: Number(e.target.value) })}
              className="accent-green-600"
            />
          </label>
        </div>

        <div className="p-6 flex flex-col gap-5">
          {p.overspending ? (
            <div className="rounded-2xl bg-red-50 ring-1 ring-red-200 p-4 text-sm text-red-800">
              Your expenses are equal to or more than your salary. Before investing, the best return is cutting costs or
              clearing expensive debt. FlashCash won't suggest putting money into stocks yet.
            </div>
          ) : (
            <>
              <div className="grid sm:grid-cols-3 gap-3">
                {[
                  {
                    icon: TrendingUp,
                    label: 'Into stocks every month',
                    v: inr(p.monthlyStocks),
                    sub: 'as a SIP, spread over the portfolio below',
                    accent: '#16a34a',
                  },
                  {
                    icon: PiggyBank,
                    label: 'One-time into stocks now',
                    v: p.oneTimeStocks ? inr(p.oneTimeStocks) : 'Not yet',
                    sub: p.oneTimeStocks ? 'from savings above your emergency fund' : 'build the emergency fund first',
                    accent: '#0f5c32',
                  },
                  {
                    icon: ShieldCheck,
                    label: 'Emergency fund',
                    v: p.emergencyGap ? `${inr(p.emergencyGap)} to go` : 'Ready ✓',
                    sub: p.emergencyGap
                      ? `≈ ${p.monthsToEmergency} months at ${inr(p.toEmergency)}/month`
                      : `${inr(p.emergencyTarget)} set aside`,
                    accent: '#d97706',
                  },
                ].map((k, i) => (
                  <motion.div
                    key={k.label}
                    initial={{ opacity: 0, y: 6 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: i * 0.05 }}
                    className="rounded-2xl ring-1 ring-black/5 p-4 bg-gradient-to-b from-white to-[#f7faf5]"
                  >
                    <k.icon size={16} style={{ color: k.accent }} />
                    <p className="text-[11.5px] text-sage-600 mt-2">{k.label}</p>
                    <p className="text-[22px] font-bold tracking-tight tabular-nums" style={{ color: k.accent }}>
                      {k.v}
                    </p>
                    <p className="text-[11px] text-sage-500">{k.sub}</p>
                  </motion.div>
                ))}
              </div>

              <div>
                <div className="flex justify-between text-[12px] text-sage-600 mb-1.5">
                  <span>Where your {inr(value.salary)} salary goes each month</span>
                  <span>
                    Savings rate{' '}
                    <b className={p.savingsRate >= 0.2 ? 'text-green-700' : 'text-amber-700'}>
                      {Math.round(p.savingsRate * 100)}%
                    </b>{' '}
                    {p.savingsRate >= 0.2 ? '(healthy: 20%+)' : '(aim for 20%+)'}
                  </span>
                </div>
                <div className="flex h-4 rounded-full overflow-hidden ring-1 ring-black/5">
                  {segments.map((s) => (
                    <motion.div
                      key={s.label}
                      initial={{ width: 0 }}
                      animate={{ width: `${(s.v / total) * 100}%` }}
                      transition={{ duration: 0.6 }}
                      style={{ background: s.color }}
                      title={`${s.label}: ${inr(s.v)}`}
                    />
                  ))}
                </div>
                <div className="flex flex-wrap gap-x-4 gap-y-1 mt-2">
                  {segments.map((s) => (
                    <span key={s.label} className="text-[11.5px] text-sage-700 flex items-center gap-1.5">
                      <span className="w-2.5 h-2.5 rounded-sm" style={{ background: s.color }} />
                      {s.label} <b className="tabular-nums">{inr(s.v)}</b>
                    </span>
                  ))}
                </div>
              </div>

              {p.monthlyStocks > 0 && (
                <div className="grid md:grid-cols-[1fr_220px] gap-4 items-center">
                  <div className="h-36">
                    <ResponsiveContainer>
                      <AreaChart data={projection} margin={{ left: 0, right: 8, top: 6, bottom: 0 }}>
                        <XAxis
                          dataKey="year"
                          tick={{ fill: '#6b7a70', fontSize: 10 }}
                          tickLine={false}
                          axisLine={false}
                        />
                        <YAxis hide />
                        <Tooltip
                          contentStyle={{ background: '#fff', border: '1px solid #e6ebe4', fontSize: 12 }}
                          formatter={(v) => inr(Number(v))}
                        />
                        <Area
                          dataKey="high"
                          name="Strong years (13%)"
                          stroke="#0d9488"
                          fill="#0d9488"
                          fillOpacity={0.08}
                          strokeWidth={1}
                          isAnimationActive={false}
                        />
                        <Area
                          dataKey="mid"
                          name="Typical (10%)"
                          stroke="#16a34a"
                          fill="#16a34a"
                          fillOpacity={0.18}
                          strokeWidth={2}
                          isAnimationActive={false}
                        />
                        <Area
                          dataKey="low"
                          name="Weak years (6%)"
                          stroke="#94a3b8"
                          fill="#94a3b8"
                          fillOpacity={0.08}
                          strokeWidth={1}
                          isAnimationActive={false}
                        />
                        <Area
                          dataKey="invested"
                          name="You put in"
                          stroke="#0f2e22"
                          strokeDasharray="4 3"
                          fill="none"
                          strokeWidth={1.2}
                          isAnimationActive={false}
                        />
                      </AreaChart>
                    </ResponsiveContainer>
                  </div>
                  <div className="text-[12.5px] text-sage-700 leading-relaxed">
                    <p>
                      In 10 years you'd put in <b>{inr(ten.invested)}</b>.
                    </p>
                    <p>
                      It could grow to roughly <b className="text-green-700">{inr(ten.mid)}</b>, but anywhere from{' '}
                      {inr(ten.low)} to {inr(ten.high)} is realistic.
                    </p>
                    <p className="text-[11px] text-sage-500 mt-1 flex gap-1">
                      <Info size={12} className="shrink-0 mt-0.5" />
                      Illustrative compounding only. Markets can fall; no return is promised.
                    </p>
                  </div>
                </div>
              )}
            </>
          )}
        </div>
      </div>
    </section>
  )
}
