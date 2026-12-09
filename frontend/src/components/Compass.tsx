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
  const r = 80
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
          <radialGradient id="cbg">
            <stop offset="0%" stopColor="#1e293b" />
            <stop offset="100%" stopColor="#ffffff" />
          </radialGradient>
        </defs>
        <circle cx="100" cy="100" r="96" fill="url(#cbg)" stroke="#e2e8e0" />
        {entries.map(([k, v], i) => (
          <path
            key={k}
            d={arc(i * seg + 2, (i + 1) * seg - 2, 90)}
            stroke={PILLAR_COLORS[k] || '#6b7a70'}
            strokeWidth={6}
            strokeOpacity={v == null ? 0.12 : 0.15 + 0.85 * (v / 100)}
            fill="none"
            strokeLinecap="round"
          >
            <title>
              {k.replace('_', ' ')}: {v ?? '—'}/100
            </title>
          </path>
        ))}
        {[0, 90, 180, 270].map((a) => (
          <line
            key={a}
            x1="100"
            y1={100 - r + 6}
            x2="100"
            y2={100 - r + 14}
            stroke="#52625a"
            strokeWidth="2"
            transform={`rotate(${a} 100 100)`}
          />
        ))}
        <text x="100" y="32" textAnchor="middle" fontSize="9" fill="#cfd6cc">
          STRONG
        </text>
        <text x="100" y="176" textAnchor="middle" fontSize="9" fill="#6b7a70">
          THIN
        </text>
        <text x="172" y="103" textAnchor="middle" fontSize="9" fill="#22c55e">
          BULL
        </text>
        <text x="28" y="103" textAnchor="middle" fontSize="9" fill="#ef4444">
          BEAR
        </text>
        <motion.g
          initial={{ rotate: -120 }}
          animate={{ rotate: angle }}
          transition={{ type: 'spring', stiffness: 40, damping: 6 }}
          style={{ originX: '100px', originY: '100px' }}
        >
          <polygon
            points={`100,${100 - 18 - 44 * mag} 94,100 106,100`}
            fill={x > 0.15 ? '#22c55e' : x < -0.15 ? '#ef4444' : '#d97706'}
          />
          <polygon points="100,124 94,100 106,100" fill="#d3dacf" />
        </motion.g>
        <circle cx="100" cy="100" r="6" fill="#e2e8e0" />
      </svg>
      <p className="text-xs font-semibold -mt-1">
        {label ? `${label}: ` : ''}
        {dir}
      </p>
      <p className="text-[10px] text-slate-500">{conf}</p>
    </div>
  )
}
