import { motion } from 'framer-motion'

const PILLAR_COLORS: Record<string, string> = {
  growth: '#16a34a',
  quality: '#0ea5e9',
  safety: '#14b8a6',
  valuation: '#d97706',
  momentum: '#f472b6',
  smart_money: '#16a34a',
  expectations: '#f97316',
  news: '#facc15',
  macro: '#2dd4bf',
  governance: '#6b7a70',
}

/**
 * Evidence compass.
 *  East = bullish, West = bearish (from the desk's probability)
 *  North = strong evidence, South = thin evidence (from analysts' rubric strength + verified citations)
 *  Rim = the 10 evidence pillars, lit by score (0–100).
 */
export default function Compass({
  prob,
  strength,
  pillars,
  size = 200,
  label,
}: {
  prob: number
  strength: number
  pillars?: Record<string, number | null>
  size?: number
  label?: string
}) {
  const x = Math.max(-1, Math.min(1, (prob - 0.5) * 8)) // ±12.5 pts saturates
  const y = Math.max(-1, Math.min(1, strength * 2 - 1)) // 0..1 -> -1..1
  const angle = (Math.atan2(x, y) * 180) / Math.PI // 0 = north, 90 = east
  const mag = Math.min(1, Math.hypot(x, y))
  const entries = Object.entries(pillars ?? {})
  const seg = 360 / Math.max(entries.length, 1)
  const arc = (a0: number, a1: number, rad: number) => {
    const p = (a: number) => [100 + rad * Math.sin((a * Math.PI) / 180), 100 - rad * Math.cos((a * Math.PI) / 180)]
    const [x0, y0] = p(a0),
      [x1, y1] = p(a1)
    return `M ${x0} ${y0} A ${rad} ${rad} 0 0 1 ${x1} ${y1}`
  }
  const dir = x > 0.15 ? 'leans bullish' : x < -0.15 ? 'leans bearish' : 'no clear direction'
  const conf = y > 0.2 ? 'strong evidence' : y < -0.2 ? 'thin evidence' : 'moderate evidence'
  return (
    <div className="flex flex-col items-center">
      <svg
        viewBox="0 0 200 200"
        width={size}
        height={size}
        role="img"
        aria-label={`Evidence compass: ${dir}, ${conf}, ${Math.round(prob * 100)}% probability of beating the index`}
      >
        <defs>
          <radialGradient id="cbg" cx="50%" cy="40%" r="65%">
            <stop offset="0%" stopColor="#ffffff" />
            <stop offset="100%" stopColor="#eef3ec" />
          </radialGradient>
          <filter id="cshadow" x="-50%" y="-50%" width="200%" height="200%">
            <feDropShadow dx="0" dy="1.5" stdDeviation="1.5" floodColor="#0f172a" floodOpacity="0.25" />
          </filter>
        </defs>
        {/* face */}
        <circle cx="100" cy="100" r="97" fill="#ffffff" stroke="#e2e8e0" />
        <circle cx="100" cy="100" r="82" fill="url(#cbg)" stroke="#e5ebe3" />
        {/* pillar rim */}
        {entries.map(([k, v], i) => (
          <path
            key={k}
            d={arc(i * seg + 2.5, (i + 1) * seg - 2.5, 90)}
            stroke={PILLAR_COLORS[k] || '#6b7a70'}
            strokeWidth={6}
            strokeOpacity={v == null ? 0.12 : 0.2 + 0.8 * (v / 100)}
            fill="none"
            strokeLinecap="round"
          >
            <title>
              {k.replace('_', ' ')}: {v ?? '—'}/100
            </title>
          </path>
        ))}
        {/* guides */}
        <circle cx="100" cy="100" r="54" fill="none" stroke="#dfe6dc" strokeDasharray="2 4" />
        <line x1="40" y1="100" x2="160" y2="100" stroke="#e3e9e1" />
        <line x1="100" y1="40" x2="100" y2="160" stroke="#e3e9e1" />
        {Array.from({ length: 24 }, (_, i) => i * 15).map((a) => (
          <line
            key={a}
            x1="100"
            y1={19}
            x2="100"
            y2={a % 90 === 0 ? 27 : 23}
            stroke={a % 90 === 0 ? '#52625a' : '#c5cfc2'}
            strokeWidth={a % 90 === 0 ? 2 : 1}
            strokeLinecap="round"
            transform={`rotate(${a} 100 100)`}
          />
        ))}
        {[
          { t: 'STRONG', x: 100, y: 40, c: '#334155' },
          { t: 'THIN', x: 100, y: 167, c: '#94a3b8' },
          { t: 'BULL', x: 163, y: 103, c: '#16a34a' },
          { t: 'BEAR', x: 37, y: 103, c: '#dc2626' },
        ].map((l) => (
          <text
            key={l.t}
            x={l.x}
            y={l.y}
            textAnchor="middle"
            fontSize="8"
            fontWeight="700"
            letterSpacing="1"
            fill={l.c}
          >
            {l.t}
          </text>
        ))}
        {/* needle */}
        <motion.g
          initial={{ rotate: -120 }}
          animate={{ rotate: angle }}
          transition={{ type: 'spring', stiffness: 40, damping: 9 }}
          style={{ originX: '100px', originY: '100px' }}
          filter="url(#cshadow)"
        >
          <polygon
            points={`100,${100 - 22 - 38 * mag} 95,100 105,100`}
            fill={x > 0.15 ? '#16a34a' : x < -0.15 ? '#dc2626' : '#d97706'}
          />
          <polygon points="100,120 95,100 105,100" fill="#cbd5cf" />
        </motion.g>
        <circle cx="100" cy="100" r="7" fill="#ffffff" stroke="#cbd5cf" strokeWidth="1.5" />
        <circle cx="100" cy="100" r="2.5" fill="#334155" />
      </svg>
      <p className="text-xs font-semibold mt-1.5 capitalize">
        {label ? `${label}: ` : ''}
        {dir}
      </p>
      <p className="text-[10px] text-sage-500">{conf}</p>
    </div>
  )
}
