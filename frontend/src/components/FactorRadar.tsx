import {
  PolarAngleAxis,
  PolarGrid,
  PolarRadiusAxis,
  Radar,
  RadarChart,
  ResponsiveContainer,
  Tooltip,
  Legend,
} from 'recharts'

type Pillar = { id: string; label: string }

export default function FactorRadar({
  pillars,
  scores,
  ghost,
  ghostLabel = 'Sector average',
  name,
}: {
  pillars: Pillar[]
  scores: Record<string, number | null>
  ghost?: Partial<Record<string, number | null>>
  ghostLabel?: string
  name: string
}) {
  const data = pillars.map((p) => ({
    pillar: p.label,
    stock: scores[p.id] ?? 0,
    ghost: ghost?.[p.id] ?? 0,
    has: scores[p.id] != null,
  }))
  const summary = data.map((d) => `${d.pillar} ${d.has ? `${d.stock} of 100` : 'no data'}`).join(', ')
  return (
    <div className="h-[360px]" role="img" aria-label={`${name} pillar scores: ${summary}`}>
      <ResponsiveContainer width="100%" height="100%">
        <RadarChart data={data} outerRadius="72%">
          <PolarGrid stroke="#e2e8e0" />
          <PolarAngleAxis dataKey="pillar" tick={{ fill: '#166534', fontSize: 11 }} />
          <PolarRadiusAxis domain={[0, 100]} tick={false} axisLine={false} />
          {ghost && (
            <Radar
              name={ghostLabel}
              dataKey="ghost"
              stroke="#6b7a70"
              fill="#6b7a70"
              fillOpacity={0.12}
              strokeDasharray="4 4"
            />
          )}
          <Radar name={name} dataKey="stock" stroke="#22c55e" fill="#22c55e" fillOpacity={0.35} strokeWidth={2} />
          <Tooltip
            contentStyle={{ background: '#ffffff', border: '1px solid #e6ebe4', fontSize: 12 }}
            formatter={(v) => [`${v}/100`, '']}
          />
          <Legend wrapperStyle={{ fontSize: 11, color: '#6b7a70' }} />
        </RadarChart>
      </ResponsiveContainer>
    </div>
  )
}
