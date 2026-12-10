import { useState } from 'react'
import { motion } from 'framer-motion'
import { ChevronDown, ExternalLink, Fingerprint, Inbox, Newspaper, Scale, ScanSearch, Stamp } from 'lucide-react'
import type { VerdictAudit } from '../../types'

const TIER = { 1: 'official (tier 1)', 2: 'established outlet (tier 2)', 3: 'unverified (tier 3)' } as Record<
  number,
  string
>

/** "How we know this": every step the guard took on one item, with links to retrace it yourself. */
export default function AuditTrail({ a, status }: { a: VerdictAudit; status: string }) {
  const [open, setOpen] = useState(false)
  const when = new Date(a.checked_at)
  const steps = [
    {
      icon: Inbox,
      title: 'Received',
      body: (
        <>
          Logged as record <code className="text-[11.5px] bg-sage-100 px-1 rounded">#{a.item_id}</code> at{' '}
          {when.toLocaleString('en-IN')}. Declared source: {TIER[a.tier] ?? `tier ${a.tier}`}.
        </>
      ),
    },
    {
      icon: Fingerprint,
      title: 'Scanned for hidden instructions',
      body: a.injection.flagged ? (
        <span className="text-red-700">
          Found: {a.injection.reasons.join(', ')} (score {a.injection.score}).
        </span>
      ) : (
        <>
          Clean: no hidden text or instruction patterns (classifier + rules, score {a.injection.score}).
          {a.injection.hidden_removed ? ` ${a.injection.hidden_removed} hidden fragments stripped.` : ''}
        </>
      ),
    },
    ...a.searches.map((s) => ({
      icon: s.source.startsWith('NSE') ? Stamp : Newspaper,
      title: `Searched ${s.source} for ${s.symbol}`,
      body:
        s.count == null ? (
          <>Source {s.note}. The item stays unverified until it can be checked.</>
        ) : (
          <>
            {s.count} item{s.count === 1 ? '' : 's'} checked
            {s.established != null ? `, ${s.established} from official or established sources` : ''}
            {s.latest ? `, newest ${s.latest}` : ''}.{' '}
            <a
              href={s.url}
              target="_blank"
              rel="noreferrer"
              className="text-teal-700 hover:underline inline-flex items-center gap-0.5"
            >
              check it yourself <ExternalLink size={10} />
            </a>
          </>
        ),
    })),
    {
      icon: ScanSearch,
      title: 'Compared with everything found',
      body:
        a.closest.length === 0 ? (
          <>Nothing to compare: no filings or articles were found.</>
        ) : (
          <div className="flex flex-col gap-1 mt-0.5">
            <span>
              {a.closest.some((c) => c.same_story)
                ? 'Matching reports were found:'
                : 'Nothing reports the same story. The closest items were:'}
            </span>
            {a.closest.map((c) => (
              <a
                key={c.url + c.title}
                href={c.url}
                target="_blank"
                rel="noreferrer"
                className="flex items-center gap-2 rounded-lg hover:bg-sage-50 px-1 py-0.5"
              >
                <span
                  className={`text-[10.5px] font-semibold tabular-nums w-10 text-right ${c.same_story ? 'text-green-700' : 'text-sage-500'}`}
                >
                  {Math.round(c.similarity * 100)}%
                </span>
                <span className="truncate text-[12.5px]">{c.title}</span>
                <span className="text-[10.5px] text-sage-500 shrink-0">{c.source}</span>
              </a>
            ))}
            <span className="text-[11px] text-sage-500">% = wording similarity. 55%+ counts as the same story.</span>
          </div>
        ),
    },
    { icon: Scale, title: 'Rule applied', body: <>{a.rule}</> },
  ]
  return (
    <div className="rounded-2xl ring-1 ring-black/5 bg-[#fbfdf9]">
      <button onClick={() => setOpen(!open)} className="w-full flex items-center gap-2 px-4 py-3 text-left">
        <ScanSearch size={16} className="text-green-700" />
        <span className="text-[13.5px] font-semibold">How we know this</span>
        <span className="text-[12px] text-sage-500">{steps.length} steps you can retrace</span>
        <ChevronDown size={16} className={`ml-auto text-sage-500 transition ${open ? 'rotate-180' : ''}`} />
      </button>
      {open && (
        <ol className="px-4 pb-4 flex flex-col gap-3">
          {steps.map((s, i) => (
            <motion.li
              key={s.title}
              initial={{ opacity: 0, x: -6 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: i * 0.05 }}
              className="flex gap-3"
            >
              <div className="flex flex-col items-center">
                <span className="w-7 h-7 rounded-full bg-white ring-1 ring-black/10 flex items-center justify-center">
                  <s.icon size={14} className="text-green-700" />
                </span>
                {i < steps.length - 1 && <span className="w-px flex-1 bg-black/10 mt-1" />}
              </div>
              <div className="pb-1 min-w-0">
                <p className="text-[13px] font-semibold">
                  {i + 1}. {s.title}
                </p>
                <div className="text-[12.5px] text-sage-700 leading-relaxed">{s.body}</div>
              </div>
            </motion.li>
          ))}
          <li className="ml-10 text-[12.5px]">
            <b>Result: {status === 'blocked' ? 'rejected' : 'unverified, kept out of every forecast'}.</b>{' '}
            <span className="text-sage-600">
              The record stays in Judge Mode's feed, so this decision can be audited later.
            </span>
          </li>
        </ol>
      )}
    </div>
  )
}
