import { useState } from 'react'
import { BookOpen } from 'lucide-react'
import { FlagDot, FLAG_COLOR, PercentileBar, SourceLink, Sparkline } from './ui'

import type { Metric } from '../types'

export default function EvidenceCard({ m }: { m: Metric }) {
  const [open, setOpen] = useState(false)
  const color = m.flag ? FLAG_COLOR[m.flag] : '#0ea5e9'
  const isChecklist = m.id === 'piotroski'
  const isNews = m.id === 'news_sentiment'
  return (
    <div className="rounded-xl border border-line bg-canvas/60 p-4 hover:border-sage-400 transition flex flex-col gap-2">
      <div className="flex items-start gap-2">
        <FlagDot flag={m.flag} />
        <p className="text-xs text-sage-600 leading-snug flex-1">{m.name}</p>
      </div>
      <p className="text-xl font-bold tracking-tight" style={{ color: m.flag ? color : '#0f2e22' }}>
        {m.display}
      </p>
      {isChecklist && m.series && (
        <div className="grid grid-cols-1 gap-0.5">
          {m.series.map((c) => (
            <span key={c.x} className="text-[11px] flex items-center gap-1.5">
              <span style={{ color: c.y ? '#22c55e' : '#ef4444' }}>{c.y ? '✔' : '✘'}</span>{' '}
              <span className="text-sage-600">{c.x}</span>
            </span>
          ))}
        </div>
      )}
      {isNews && m.series && (
        <div className="flex flex-col gap-1 max-h-40 overflow-auto pr-1">
          {m.series.slice(0, 8).map((h, i) => (
            <a
              key={i}
              href={h.url}
              target="_blank"
              rel="noreferrer"
              className="text-[11px] flex gap-2 items-start hover:bg-line/40 rounded px-1"
            >
              <span
                className="font-mono w-10 shrink-0 text-right"
                style={{ color: h.y > 0.15 ? '#22c55e' : h.y < -0.15 ? '#ef4444' : '#6b7a70' }}
              >
                {h.y > 0 ? '+' : ''}
                {h.y.toFixed(2)}
              </span>
              <span className="text-sage-700 line-clamp-2">
                {h.x} <span className="text-sage-500">· {h.source}</span>
              </span>
            </a>
          ))}
        </div>
      )}
      {!isChecklist && !isNews && m.series && m.series.length > 2 && <Sparkline data={m.series} color={color} />}
      <PercentileBar value={m.percentile} />
      <p className="text-[12px] text-sage-600 leading-snug">{m.why}</p>
      <button
        onClick={() => setOpen(!open)}
        className="text-[11px] text-brand-700 flex items-center gap-1 w-fit hover:underline"
      >
        <BookOpen size={11} /> {open ? 'Hide research' : 'Why this matters (research)'}
      </button>
      {open && <p className="text-[11px] text-brand-700/80 bg-brand-500/10 rounded-lg px-2 py-1.5">{m.research}</p>}
      <div className="mt-auto pt-1 flex items-center justify-between gap-2">
        <SourceLink href={m.source_url} label={m.source} />
        {m.as_of && <span className="text-[10px] text-sage-500 shrink-0">as of {m.as_of.slice(0, 11)}</span>}
      </div>
    </div>
  )
}
