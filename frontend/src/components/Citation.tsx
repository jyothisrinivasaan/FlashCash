import { useState } from 'react'
import { ExternalLink, ShieldCheck } from 'lucide-react'

export type Cite = {
  text: string
  quote: string
  doc_id: string
  source: string
  tier: number
  url: string
  title: string
  published?: string
  passage: string
}

const TIER = { 1: ['Official', '#22c55e'], 2: ['Established', '#0ea5e9'], 3: ['Unverified', '#d97706'] } as Record<
  number,
  [string, string]
>

function highlight(passage: string, quote: string) {
  const i = passage.toLowerCase().indexOf(quote.toLowerCase().slice(0, 40))
  if (i < 0) return <>{passage}</>
  return (
    <>
      {passage.slice(0, i)}
      <mark className="bg-brand-500/40 text-ink rounded px-0.5">{passage.slice(i, i + quote.length)}</mark>
      {passage.slice(i + quote.length)}
    </>
  )
}

/** A numbered citation chip. Hover/focus shows the exact passage with the quote highlighted. */
export default function Citation({ n, c }: { n: number; c: Cite }) {
  const [open, setOpen] = useState(false)
  const [label, color] = TIER[c.tier] || TIER[3]
  return (
    <span className="relative inline-block" onMouseEnter={() => setOpen(true)} onMouseLeave={() => setOpen(false)}>
      <button
        onFocus={() => setOpen(true)}
        onBlur={() => setOpen(false)}
        className="mx-0.5 align-super text-[10px] font-bold px-1.5 rounded-md border"
        style={{ borderColor: color, color }}
      >
        {n}
      </button>
      {open && (
        <span className="absolute z-50 left-0 top-6 w-[360px] max-w-[80vw] rounded-xl border border-line bg-canvas p-3 shadow-2xl text-left">
          <span className="flex items-center gap-2 text-[11px] mb-1.5">
            <ShieldCheck size={12} color={color} /> <span style={{ color }}>{label} source</span>
            <span className="text-sage-500 truncate">· {c.source}</span>
          </span>
          <span className="block text-xs font-semibold text-sage-800 mb-1">{c.title}</span>
          <span className="block text-[11px] text-sage-600 leading-relaxed max-h-40 overflow-auto">
            {highlight(c.passage, c.quote)}
          </span>
          {c.url && (
            <a
              href={c.url}
              target="_blank"
              rel="noreferrer"
              className="mt-2 inline-flex items-center gap-1 text-[11px] text-teal-700 hover:underline"
            >
              <ExternalLink size={11} /> open source
            </a>
          )}
        </span>
      )}
    </span>
  )
}
