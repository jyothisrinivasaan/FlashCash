import { useEffect, useState } from 'react'
import { createPortal } from 'react-dom'
import { FileDown, Loader2 } from 'lucide-react'
import { api } from '../../api'
import { formatMemoDate, memoFileName } from '../../memoFormat'
import type { Memo as MemoData } from '../../types'
import MemoDocument from './MemoDocument'
import './memo.css'

/** Running page footer for the printed memo (CSS page-margin boxes, so it repeats on every page). */
function PrintPageStyle({ m }: { m: MemoData }) {
  const left = JSON.stringify(`FlashCash Research · ${m.symbol} · ${formatMemoDate(m.date)}`)
  const css = `@page { @bottom-left { content: ${left}; } }`
  return <style>{css}</style>
}

/**
 * Investment-committee style research memo: narrative by the AI analyst (cited), numbers and quant by code.
 * "Save as PDF" renders a clean copy at the top of the page for printing, so the memo prints at full A4 width
 * whether it is opened inside the chat or on its own page.
 */
export default function Memo({ runId }: { runId: string }) {
  const [m, setM] = useState<MemoData | null>(null)
  const [err, setErr] = useState<string | null>(null)
  const [printing, setPrinting] = useState(false)

  useEffect(() => {
    api
      .memo(runId)
      .then(setM)
      .catch((e) => setErr(String(e)))
  }, [runId])

  useEffect(() => {
    if (!printing || !m) return
    const previousTitle = document.title
    document.title = memoFileName(m.symbol, m.date)
    const done = () => {
      document.title = previousTitle
      setPrinting(false)
    }
    window.addEventListener('afterprint', done, { once: true })
    window.print()
    return () => window.removeEventListener('afterprint', done)
  }, [printing, m])

  if (err) return <p className="p-5 text-sm text-red-700">{err}</p>
  if (!m)
    return (
      <div className="p-8 flex flex-col items-center gap-3 text-center" role="status">
        <Loader2 className="animate-spin text-brand-700" aria-hidden="true" />
        <p className="text-sm text-muted">The senior analyst is writing the memo…</p>
        <p className="text-xs text-muted">
          Assembling ~70 verified numbers, the quant model, scenarios and the debate into an investment-committee memo
          (≈20s).
        </p>
      </div>
    )

  return (
    <div className="memo-screen">
      <div className="memo-toolbar no-print">
        <button
          onClick={() => setPrinting(true)}
          className="rounded-full bg-forest text-white text-xs font-semibold px-4 py-2 flex items-center gap-1.5"
        >
          <FileDown size={14} aria-hidden="true" /> Save as PDF
        </button>
      </div>
      <PrintPageStyle m={m} />
      <MemoDocument m={m} />
      {printing &&
        createPortal(
          <div className="memo-print-root">
            <MemoDocument m={m} id="memo-print" />
          </div>,
          document.body,
        )}
    </div>
  )
}
