import { motion } from 'framer-motion'
import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from 'recharts'
import { CheckCircle2, AlertTriangle, Layers } from 'lucide-react'
import { inr, pct } from '../../api'
import CompanyLogo from '../CompanyLogo'
import type { Portfolio, ScoredStock } from '../../types'

export const SECTOR_COLORS = [
  '#15803d',
  '#0ea5e9',
  '#f59e0b',
  '#8b5cf6',
  '#ef4444',
  '#14b8a6',
  '#ec4899',
  '#64748b',
  '#84cc16',
  '#f97316',
]

/** Professional holdings view: sector donut + a table with ₹ one-time, ₹ per month and approximate shares. */
export default function Holdings({
  p,
  stocks,
  oneTime,
  monthly,
}: {
  p: Portfolio
  stocks: ScoredStock[]
  oneTime: number
  monthly: number
}) {
  const info = Object.fromEntries(stocks.map((s) => [s.symbol, s]))
  const rows = Object.entries(p.weights)
    .filter(([k]) => k !== 'CASH')
    .sort((a, b) => b[1] - a[1])
  const cash = p.weights.CASH ?? 0
  const sectors = Object.entries(p.sectors).sort((a, b) => b[1] - a[1])
  const colorOf = Object.fromEntries(sectors.map(([s], i) => [s, SECTOR_COLORS[i % SECTOR_COLORS.length]]))
  const donut = [...sectors.map(([s, v]) => ({ name: s, value: v })), { name: 'Cash buffer', value: cash }]
  const maxW = Math.max(...rows.map(([, w]) => w), 0.01)
  const ok = !p.limit_breaches.length

  return (
    <section className="rounded-3xl bg-white ring-1 ring-black/5 shadow-[0_10px_40px_-20px_#0f2e2240] overflow-hidden">
      <div className="px-6 pt-5 pb-4 border-b border-line flex flex-wrap items-center gap-3">
        <span className="w-9 h-9 rounded-xl bg-green-50 text-green-700 flex items-center justify-center">
          <Layers size={18} />
        </span>
        <div>
          <h2 className="text-[17px] font-semibold tracking-tight">Where your money goes</h2>
          <p className="text-[12.5px] text-sage-600" title={`Method: ${p.method}`}>
            Chosen by the desk's Risk Manager from its research, spread out so no single company or sector can sink you.
          </p>
        </div>
        <span
          className={`ml-auto text-[11.5px] px-3 py-1 rounded-full flex items-center gap-1.5 ${ok ? 'bg-green-50 text-green-800' : 'bg-red-50 text-red-700'}`}
        >
          {ok ? <CheckCircle2 size={13} /> : <AlertTriangle size={13} />}
          {ok
            ? `Within limits: ≤${pct(p.limits.max_position, 0)} per stock · ≤${pct(p.limits.max_sector, 0)} per sector`
            : p.limit_breaches.join(', ')}
        </span>
      </div>

      <div className="grid lg:grid-cols-[300px_1fr]">
        {/* sector donut */}
        <div className="p-6 border-b lg:border-b-0 lg:border-r border-line bg-[#fbfdf9]">
          <div className="relative h-52">
            <ResponsiveContainer>
              <PieChart>
                <Pie
                  data={donut}
                  dataKey="value"
                  nameKey="name"
                  innerRadius={62}
                  outerRadius={92}
                  paddingAngle={1.5}
                  stroke="none"
                  isAnimationActive={false}
                >
                  {donut.map((d) => (
                    <Cell key={d.name} fill={d.name === 'Cash buffer' ? '#e2e8e0' : colorOf[d.name]} />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{ background: '#fff', border: '1px solid #e6ebe4', fontSize: 12 }}
                  formatter={(v, n) => [pct(Number(v), 1), n]}
                />
              </PieChart>
            </ResponsiveContainer>
            <div className="absolute inset-0 flex flex-col items-center justify-center pointer-events-none">
              <p className="text-[11px] text-sage-500">Invested</p>
              <p className="text-2xl font-bold tabular-nums">{pct(1 - cash, 0)}</p>
              <p className="text-[11px] text-sage-500">
                {rows.length} stocks · {sectors.length} sectors
              </p>
            </div>
          </div>
          <div className="flex flex-col gap-1.5 mt-3">
            {sectors.map(([s, v]) => (
              <div key={s} className="flex items-center gap-2 text-[12px]">
                <span className="w-2.5 h-2.5 rounded-sm" style={{ background: colorOf[s] }} />
                <span className="text-sage-800">{s}</span>
                <span className="ml-auto tabular-nums text-sage-600">{pct(v, 1)}</span>
              </div>
            ))}
            <div className="flex items-center gap-2 text-[12px] text-sage-500">
              <span className="w-2.5 h-2.5 rounded-sm bg-[#e2e8e0]" />
              Cash buffer<span className="ml-auto tabular-nums">{pct(cash, 1)}</span>
            </div>
          </div>
          <p className="text-[11px] text-sage-500 mt-3">{p.drawdown_note}</p>
        </div>

        {/* holdings table */}
        <div className="overflow-x-auto">
          <table className="w-full text-[13px]">
            <thead>
              <tr className="text-[11px] uppercase tracking-wide text-sage-500 border-b border-line">
                <th className="text-left font-medium px-5 py-3">Company</th>
                <th className="text-left font-medium px-3 py-3 w-[26%]">Weight</th>
                {oneTime > 0 && <th className="text-right font-medium px-3 py-3">One-time</th>}
                {monthly > 0 && <th className="text-right font-medium px-3 py-3">Every month</th>}
                {oneTime > 0 && <th className="text-right font-medium px-5 py-3">≈ Shares</th>}
              </tr>
            </thead>
            <tbody>
              {rows.map(([sym, w], i) => {
                const s = info[sym]
                const sec = s?.sector ?? '—'
                const amt = w * oneTime
                const shares = s?.price ? Math.floor(amt / s.price) : null
                return (
                  <motion.tr
                    key={sym}
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    transition={{ delay: i * 0.02 }}
                    className="border-b border-line/70 last:border-0 hover:bg-[#f7faf5]"
                  >
                    <td className="px-5 py-2.5">
                      <div className="flex items-center gap-3">
                        <CompanyLogo symbol={sym} name={s?.name} size={32} rounded="rounded-lg" />
                        <div className="min-w-0">
                          <p className="font-semibold leading-tight">{sym}</p>
                          <p className="text-[11px] text-sage-500 truncate max-w-[180px]">{s?.name}</p>
                        </div>
                        <span
                          className="hidden md:inline text-[10.5px] px-2 py-0.5 rounded-full ml-1"
                          style={{ background: (colorOf[sec] ?? '#64748b') + '18', color: colorOf[sec] ?? '#475569' }}
                        >
                          {sec}
                        </span>
                      </div>
                    </td>
                    <td className="px-3 py-2.5">
                      <div className="flex items-center gap-2">
                        <div className="flex-1 h-1.5 rounded-full bg-[#eef3ec] overflow-hidden">
                          <motion.div
                            initial={{ width: 0 }}
                            animate={{ width: `${(w / maxW) * 100}%` }}
                            transition={{ duration: 0.6, delay: i * 0.02 }}
                            className="h-full rounded-full"
                            style={{ background: colorOf[sec] ?? '#16a34a' }}
                          />
                        </div>
                        <span className="w-12 text-right tabular-nums font-semibold">{pct(w, 1)}</span>
                      </div>
                    </td>
                    {oneTime > 0 && <td className="px-3 py-2.5 text-right tabular-nums">{inr(amt)}</td>}
                    {monthly > 0 && (
                      <td className="px-3 py-2.5 text-right tabular-nums font-medium">{inr(w * monthly)}</td>
                    )}
                    {oneTime > 0 && (
                      <td className="px-5 py-2.5 text-right tabular-nums text-sage-600">
                        {shares == null ? (
                          '—'
                        ) : shares > 0 ? (
                          shares
                        ) : (
                          <span title={`One share costs ${inr(s!.price!)}`} className="text-amber-700">
                            &lt;1
                          </span>
                        )}
                      </td>
                    )}
                  </motion.tr>
                )
              })}
            </tbody>
            <tfoot>
              <tr className="bg-[#f7faf5] text-[12.5px]">
                <td className="px-5 py-3 font-semibold">
                  Total <span className="font-normal text-sage-500">(incl. {pct(cash, 0)} kept as a cash buffer)</span>
                </td>
                <td />
                {oneTime > 0 && <td className="px-3 py-3 text-right font-bold tabular-nums">{inr(oneTime)}</td>}
                {monthly > 0 && <td className="px-3 py-3 text-right font-bold tabular-nums">{inr(monthly)}</td>}
                {oneTime > 0 && <td className="px-5 py-3 text-right text-[11px] text-sage-500">paper only</td>}
              </tr>
            </tfoot>
          </table>
          {oneTime > 0 && rows.some(([sym, w]) => info[sym]?.price && w * oneTime < (info[sym]!.price as number)) && (
            <p className="px-5 py-2 text-[11.5px] text-amber-800 bg-amber-50 border-t border-amber-100">
              "&lt;1" means your amount is less than one share. Index funds or ETFs let small amounts spread across many
              companies.
            </p>
          )}
        </div>
      </div>
    </section>
  )
}
