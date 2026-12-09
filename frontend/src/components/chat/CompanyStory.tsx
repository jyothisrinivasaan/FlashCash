import { motion } from 'framer-motion'
import { Area, AreaChart, ReferenceDot, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Building, CalendarClock, Landmark, MapPin, Rocket, Users } from 'lucide-react'
import { inr, pct } from '../../api'
import { SourceLink } from '../ui'

/** 'Meet the company': basics and history, shown instantly while the agents work. */
export default function CompanyStory({ s }: { s: any }) {
  if (!s)
    return (
      <div className="p-5 flex flex-col gap-3">
        <div className="h-6 w-1/2 rounded shimmer" />
        <div className="h-4 w-5/6 rounded shimmer" />
        <div className="h-24 rounded-xl shimmer" />
      </div>
    )
  const f = s.facts
  const tiles = [
    f.founded && { icon: Rocket, label: 'Founded', value: f.founded },
    f.listed_on_nse && { icon: Landmark, label: 'On NSE since', value: f.listed_on_nse },
    f.headquarters && { icon: MapPin, label: 'Headquarters', value: f.headquarters },
    f.employees && { icon: Users, label: 'People employed', value: Number(f.employees).toLocaleString('en-IN') },
    f.market_cap && { icon: Building, label: 'Company value', value: f.market_cap_relatable },
  ].filter(Boolean) as { icon: any; label: string; value: string }[]
  const j = s.journey
  return (
    <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="overflow-hidden">
      <div className="p-5 pb-3 flex gap-4 items-start">
        <div className="w-14 h-14 rounded-2xl bg-gradient-to-br from-violet-500 to-cyan-400 flex items-center justify-center text-2xl font-black shrink-0 shadow-[0_0_30px_#22c55e66]">
          {s.name.replace(/^the /i, '')[0]}
        </div>
        <div className="min-w-0">
          <p className="text-[11px] uppercase tracking-[0.25em] text-slate-500">Meet the company</p>
          <h3 className="text-xl font-extrabold leading-tight">{s.name}</h3>
          <p className="text-xs text-slate-400">
            {s.symbol} · {s.sector}
            {s.industry ? ` · ${s.industry}` : ''}
          </p>
        </div>
      </div>
      <div className="px-5 flex flex-col gap-2">
        <p className="text-[15px] text-slate-100 leading-relaxed">{s.intro.plain_intro}</p>
        {s.intro.how_it_makes_money && (
          <p className="text-sm text-slate-300">
            <b className="text-emerald-300">How it makes money:</b> {s.intro.how_it_makes_money}
          </p>
        )}
        {s.intro.everyday_example && (
          <p className="text-sm text-slate-300">
            <b className="text-sky-300">In your daily life:</b> {s.intro.everyday_example}
          </p>
        )}
      </div>
      {tiles.length > 0 && (
        <div className="grid grid-cols-2 md:grid-cols-5 gap-2 px-5 mt-4">
          {tiles.map((t, i) => {
            const Icon = t.icon
            return (
              <motion.div
                key={t.label}
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.1 * i }}
                className="rounded-xl bg-ink/50 border border-line p-3"
              >
                <Icon size={15} className="text-violet-300" />
                <p className="text-[10px] text-slate-500 mt-1">{t.label}</p>
                <p className="text-sm font-semibold leading-snug">{t.value}</p>
              </motion.div>
            )
          })}
        </div>
      )}
      <div className="px-5 mt-4">
        <p className="text-sm font-semibold">The journey so far</p>
        <p className="text-xs text-slate-400">
          ₹100 invested at the start of this price history would be about{' '}
          <b className="text-emerald-300">{inr(100 * j.growth_multiple)}</b> today ({pct(j.cagr, 1)} a year over{' '}
          {j.years} years), with bumps along the way.
        </p>
        <div className="h-40 mt-2">
          <ResponsiveContainer>
            <AreaChart data={j.series}>
              <defs>
                <linearGradient id="jg" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#22c55e" stopOpacity={0.45} />
                  <stop offset="100%" stopColor="#22c55e" stopOpacity={0} />
                </linearGradient>
              </defs>
              <XAxis
                dataKey="date"
                tick={{ fill: '#6b7a70', fontSize: 10 }}
                minTickGap={60}
                tickFormatter={(d) => d.slice(0, 4)}
              />
              <YAxis hide domain={['auto', 'auto']} />
              <Tooltip
                contentStyle={{ background: '#ffffff', border: '1px solid #e6ebe4', fontSize: 11 }}
                formatter={(v: any) => [inr(Number(v)), 'price']}
              />
              <Area type="monotone" dataKey="close" stroke="#16a34a" fill="url(#jg)" strokeWidth={2} />
              {j.moments.slice(1).map((m: any) => {
                const pt = j.series.find((x: any) => x.date.slice(0, 7) === m.date.slice(0, 7))
                return pt ? (
                  <ReferenceDot
                    key={m.label}
                    x={pt.date}
                    y={pt.close}
                    r={5}
                    fill={m.label.startsWith('Worst') ? '#ef4444' : '#22c55e'}
                    stroke="#ffffff"
                  />
                ) : null
              })}
            </AreaChart>
          </ResponsiveContainer>
        </div>
        <div className="flex flex-wrap gap-3 text-[11px] text-slate-400">
          {j.moments.slice(1).map((m: any) => (
            <span key={m.label}>
              <span style={{ color: m.label.startsWith('Worst') ? '#ef4444' : '#22c55e' }}>â—</span> {m.label} (
              {m.date.slice(0, 7)})
            </span>
          ))}
        </div>
      </div>
      {s.milestones?.length > 0 && (
        <div className="px-5 mt-4">
          <p className="text-sm font-semibold flex items-center gap-1">
            <CalendarClock size={14} className="text-amber-300" /> Latest from the company (official NSE filings)
          </p>
          <div className="relative mt-2 ml-2 border-l border-line pl-4 flex flex-col gap-2">
            {s.milestones.slice(0, 4).map((m: any, i: number) => (
              <motion.a
                key={i}
                href={m.url}
                target="_blank"
                rel="noreferrer"
                initial={{ opacity: 0, x: -6 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: 0.08 * i }}
                className="relative block hover:bg-line/30 rounded-lg px-2 py-1"
              >
                <span className="absolute -left-[22px] top-2.5 w-2.5 h-2.5 rounded-full bg-amber-400 shadow-[0_0_8px_#d97706]" />
                <p className="text-[10px] text-slate-500">
                  {m.date} · {m.title}
                </p>
                <p className="text-xs text-slate-300 line-clamp-2">{m.text}</p>
              </motion.a>
            ))}
          </div>
        </div>
      )}
      <div className="px-5 py-3 mt-3 border-t border-line/60 flex flex-wrap gap-3">
        <SourceLink href={s.sources.profile} label="Company profile (Yahoo Finance)" />
        <SourceLink href={s.sources.listing} label="NSE listing record" />
        <SourceLink href={s.sources.filings} label="NSE filings" />
      </div>
    </motion.div>
  )
}
