import { useQuery } from '@tanstack/react-query'
import {
  Area,
  ComposedChart,
  Line,
  ReferenceDot,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { CalendarDays, Flag } from 'lucide-react'
import { api, inr, pct } from '../api'
import { SourceLink } from './ui'

/** The road ahead: last 40 days of price, then a 4-week fan of likely paths, with upcoming events marked. */
export default function RoadAhead({ symbol }: { symbol: string }) {
  const q = useQuery({ queryKey: ['road', symbol], queryFn: () => api.road(symbol) })
  if (q.isLoading) return <p className="text-xs text-slate-500">mapping the road ahead…</p>
  if (!q.data) return null
  const d = q.data
  // bands: stack p5 base + (p25-p5) + (p75-p25) + (p95-p75)
  const data = [
    ...d.history.map((h: any) => ({ date: h.date, close: h.close })),
    ...d.fan.map((f: any) => ({
      date: f.date,
      base: f.p5,
      b1: f.p25 - f.p5,
      b2: f.p75 - f.p25,
      b3: f.p95 - f.p75,
      median: f.p50,
      ...f,
    })),
  ]
  const evDates = new Set(d.events.map((e: any) => e.date))
  return (
    <div className="rounded-xl border border-line bg-ink/50 p-3">
      <div className="flex flex-wrap items-baseline gap-x-4 gap-y-1">
        <p className="text-sm font-semibold flex items-center gap-1">
          <Flag size={13} className="text-sky-400" /> The road ahead · next 4 weeks
        </p>
        <p className="text-[11px] text-slate-400">
          90% of paths end between <b>{inr(d.range_90[0])}</b> and <b>{inr(d.range_90[1])}</b> (now {inr(d.last)})
        </p>
      </div>
      <div className="h-52 mt-2">
        <ResponsiveContainer>
          <ComposedChart data={data}>
            <XAxis dataKey="date" tick={{ fill: '#6b7a70', fontSize: 10 }} minTickGap={40} />
            <YAxis
              domain={['auto', 'auto']}
              tick={{ fill: '#6b7a70', fontSize: 10 }}
              width={60}
              tickFormatter={(v) => `₹${Math.round(v)}`}
            />
            <Tooltip
              contentStyle={{ background: '#ffffff', border: '1px solid #e6ebe4', fontSize: 11 }}
              formatter={(v: any, n: any) =>
                (['close', 'median', 'p5', 'p95'].includes(n)
                  ? [inr(Number(v)), n === 'p5' ? '5% worst' : n === 'p95' ? '5% best' : n]
                  : null) as any
              }
            />
            <Area dataKey="base" stackId="f" stroke="none" fill="transparent" />
            <Area dataKey="b1" stackId="f" stroke="none" fill="#0ea5e9" fillOpacity={0.12} />
            <Area dataKey="b2" stackId="f" stroke="none" fill="#0ea5e9" fillOpacity={0.3} />
            <Area dataKey="b3" stackId="f" stroke="none" fill="#0ea5e9" fillOpacity={0.12} />
            <Line dataKey="close" stroke="#e2e8e0" dot={false} strokeWidth={2} />
            <Line dataKey="median" stroke="#0ea5e9" strokeDasharray="4 4" dot={false} />
            <ReferenceLine x={d.last_date} stroke="#52625a" label={{ value: 'today', fill: '#6b7a70', fontSize: 10 }} />
            {d.fan
              .filter((f: any) => evDates.has(f.date))
              .map((f: any) => (
                <ReferenceDot key={f.date} x={f.date} y={f.p95} r={5} fill="#d97706" stroke="#ffffff" />
              ))}
          </ComposedChart>
        </ResponsiveContainer>
      </div>
      <div className="grid grid-cols-2 md:grid-cols-4 gap-2 text-center mt-1">
        {[
          ['ends higher', d.odds.up, '#22c55e'],
          ['up 5%+', d.odds.up_5, '#22c55e'],
          ['down 5%+', d.odds.down_5, '#ef4444'],
          ['down 10%+', d.odds.down_10, '#ef4444'],
        ].map(([l, v, c]) => (
          <div key={l as string} className="rounded-lg border border-line py-1.5">
            <p className="text-lg font-bold" style={{ color: c as string }}>
              {pct(v as number)}
            </p>
            <p className="text-[10px] text-slate-500">chance it {l as string}</p>
          </div>
        ))}
      </div>
      <div className="mt-2 flex flex-col gap-1">
        {d.events.map((e: any, i: number) => (
          <p key={i} className="text-[11px] flex items-center gap-2">
            <CalendarDays size={12} className={e.type === 'horizon' ? 'text-sky-400' : 'text-amber-400'} />
            <span className="text-slate-400 w-20">{e.date}</span>
            <span className="text-slate-200 flex-1">{e.label}</span>
            {e.url && <SourceLink href={e.url} label="NSE" />}
          </p>
        ))}
      </div>
      <p className="text-[10px] text-slate-600 mt-1">
        {d.method}. A range of possibilities, not a prediction of the price.
      </p>
    </div>
  )
}
