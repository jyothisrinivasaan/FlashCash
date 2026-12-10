import type { ReactNode } from 'react'
import { ExternalLink, type LucideIcon } from 'lucide-react'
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

/** Illustrated station icon: glossy gradient tile, white symbol, optional secondary badge, station-number chip. */
export function StationIcon({
  glyph: Glyph,
  badge: Badge,
  color,
}: {
  glyph: LucideIcon
  badge?: LucideIcon
  color: string
  n?: number | string
}) {
  // Same visual language as the stops on the Investing Road: white tile, soft tint, coloured line icon, number badge.
  return (
    <div className="relative w-[60px] h-[60px] shrink-0">
      <div
        className="absolute inset-0 rounded-2xl bg-white ring-1 ring-black/[0.06] flex items-center justify-center"
        style={{ boxShadow: `0 0 0 2px ${color}22, 0 10px 24px -12px ${color}88` }}
      >
        <span
          className="absolute inset-1.5 rounded-xl"
          style={{ background: `linear-gradient(160deg, ${color}10, ${color}22)` }}
        />
        <Glyph size={30} strokeWidth={2} className="relative" style={{ color }} />
      </div>
      {Badge && (
        <span className="absolute -bottom-1.5 -right-1.5 w-6 h-6 rounded-full bg-white ring-1 ring-black/[0.08] shadow-sm flex items-center justify-center">
          <Badge size={13} strokeWidth={2.2} style={{ color }} />
        </span>
      )}
    </div>
  )
}

export function StationHeader({
  n,
  title,
  subtitle,
  color,
  icon,
  glyph,
  badge,
}: {
  n: number | string
  title: string
  subtitle: string
  color: string
  icon?: ReactNode // e.g. the company's logo; replaces the number badge
  glyph?: LucideIcon // illustrated station icon (falls back to the plain number badge)
  badge?: LucideIcon // small secondary symbol on the icon, e.g. a storm cloud
}) {
  return (
    <div className="flex items-start gap-4 mb-6">
      {icon ??
        (glyph ? (
          <StationIcon glyph={glyph} badge={badge} color={color} n={n} />
        ) : (
          <div
            className="w-14 h-14 rounded-2xl flex items-center justify-center text-xl font-extrabold text-white shrink-0"
            style={{ background: color, boxShadow: `0 0 30px ${color}66` }}
          >
            {n}
          </div>
        ))}
      <div>
        <Eyebrow color={color}>Station {n}</Eyebrow>
        <h1 className="text-3xl md:text-4xl font-extrabold tracking-tight">{title}</h1>
        <p className="text-sage-600 mt-1">{subtitle}</p>
      </div>
    </div>
  )
}

export function SourceLink({ href, label }: { href?: string; label?: string }) {
  if (!href) return label ? <span className="text-[11px] text-sage-500">{label}</span> : null
  return (
    <a
      href={href}
      target="_blank"
      rel="noreferrer"
      className="inline-flex items-center gap-1 text-[11px] text-teal-700 hover:text-teal-700 hover:underline max-w-full truncate"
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
            formatter={(v) => [Number(v).toLocaleString('en-IN'), '']}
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
      <span className="text-[10px] text-sage-600 w-14 text-right">{pct}th pct</span>
    </div>
  )
}

export function Skeleton({ className = '' }: { className?: string }) {
  return <div className={`animate-pulse rounded-xl bg-line/60 ${className}`} />
}

export function Disclosure() {
  return (
    <div className="rounded-xl border border-line bg-tint text-sage-700 text-xs px-4 py-2.5">
      Safe by design: research and education, paper trading only. Forecasts are probabilities, not promises, and every
      market carries risk.
    </div>
  )
}
