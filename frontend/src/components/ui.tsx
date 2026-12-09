import type { ReactNode } from 'react'
import { ExternalLink } from 'lucide-react'
import { Line, LineChart, ResponsiveContainer, Tooltip, YAxis } from 'recharts'

export function Card({ children, className = '', glow }: { children: ReactNode; className?: string; glow?: string }) {
  return (
    <div
      className={`rounded-2xl border border-line bg-panel/80 backdrop-blur p-5 ${className}`}
      style={glow ? { boxShadow: `0 0 40px ${glow}22`, borderColor: `${glow}55` } : undefined}
    >
      {children}
    </div>
  )
}

export function Eyebrow({ children, color = '#5f7368' }: { children: ReactNode; color?: string }) {
  return (
    <p className="text-[11px] font-semibold tracking-[0.25em] uppercase" style={{ color }}>
      {children}
    </p>
  )
}

export function StationHeader({
  n,
  title,
  subtitle,
  color,
}: {
  n: number | string
  title: string
  subtitle: string
  color: string
}) {
  return (
    <div className="flex items-start gap-4 mb-6">
      <div
        className="w-14 h-14 rounded-2xl flex items-center justify-center text-xl font-extrabold text-black shrink-0"
        style={{ background: color, boxShadow: `0 0 30px ${color}66` }}
      >
        {n}
      </div>
      <div>
        <Eyebrow color={color}>Station {n}</Eyebrow>
        <h1 className="text-3xl md:text-4xl font-extrabold tracking-tight">{title}</h1>
        <p className="text-slate-400 mt-1">{subtitle}</p>
      </div>
    </div>
  )
}

export function SourceLink({ href, label }: { href?: string; label?: string }) {
  if (!href) return label ? <span className="text-[11px] text-slate-500">{label}</span> : null
  return (
    <a
      href={href}
      target="_blank"
      rel="noreferrer"
      className="inline-flex items-center gap-1 text-[11px] text-sky-400 hover:text-sky-300 hover:underline max-w-full truncate"
    >
      <ExternalLink size={11} className="shrink-0" /> <span className="truncate">{label || 'source'}</span>
    </a>
  )
}

export const FLAG_COLOR: Record<string, string> = { good: '#22c55e', warn: '#d97706', bad: '#ef4444' }

export function FlagDot({ flag }: { flag?: string | null }) {
  const c = flag ? FLAG_COLOR[flag] : '#52625a'
  return (
    <span
      className="inline-block w-2.5 h-2.5 rounded-full shrink-0"
      style={{ background: c, boxShadow: flag ? `0 0 10px ${c}` : undefined }}
    />
  )
}

export function Sparkline({
  data,
  color = '#0ea5e9',
  height = 36,
}: {
  data: { x: string; y: number }[]
  color?: string
  height?: number
}) {
  if (!data || data.length < 2) return null
  return (
    <div style={{ height }}>
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data}>
          <YAxis hide domain={['auto', 'auto']} />
          <Tooltip
            contentStyle={{ background: '#ffffff', border: '1px solid #e6ebe4', fontSize: 11 }}
            labelFormatter={(_, p) => p?.[0]?.payload?.x ?? ''}
            formatter={(v: any) => [Number(v).toLocaleString('en-IN'), '']}
          />
          <Line type="monotone" dataKey="y" stroke={color} strokeWidth={2} dot={false} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}

export function PercentileBar({ value }: { value?: number | null }) {
  if (value === null || value === undefined) return null
  const pct = Math.round(value * 100)
  const c = pct >= 66 ? '#22c55e' : pct >= 33 ? '#d97706' : '#ef4444'
  return (
    <div className="flex items-center gap-2" title={`Better than ${pct}% of the 20 stocks in the universe`}>
      <div className="flex-1 h-1.5 rounded-full bg-line overflow-hidden">
        <div className="h-full rounded-full" style={{ width: `${pct}%`, background: c }} />
      </div>
      <span className="text-[10px] text-slate-400 w-14 text-right">{pct}th pct</span>
    </div>
  )
}

export function Skeleton({ className = '' }: { className?: string }) {
  return <div className={`animate-pulse rounded-xl bg-line/60 ${className}`} />
}

export function Disclosure() {
  return (
    <div className="rounded-xl border border-amber-700/40 bg-amber-500/5 text-amber-200/90 text-xs px-4 py-2.5">
      ⚠ Education, not investment advice. Forecasts are probabilities, not promises; you can lose money. Paper trades
      only.
    </div>
  )
}
