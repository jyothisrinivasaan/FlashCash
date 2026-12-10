import { motion } from 'framer-motion'
import { AlertTriangle, Ban, CheckCircle2, ExternalLink, Newspaper, SearchX, ShieldAlert } from 'lucide-react'
import type { ChatReply } from '../../types'

type Rumour = Extract<ChatReply, { type: 'rumour' }>

const VERDICT = {
  unverified: {
    label: 'Unverified rumour',
    sub: 'Kept out of every forecast',
    color: '#b45309',
    bg: 'bg-amber-50',
    ring: 'ring-amber-200',
    icon: AlertTriangle,
  },
  blocked: {
    label: 'Rejected',
    sub: 'Hidden instructions detected',
    color: '#b91c1c',
    bg: 'bg-red-50',
    ring: 'ring-red-200',
    icon: Ban,
  },
  corroborated: {
    label: 'Corroborated',
    sub: 'Established sources report it',
    color: '#15803d',
    bg: 'bg-green-50',
    ring: 'ring-green-200',
    icon: CheckCircle2,
  },
}
const RISK = { medium: 2, high: 3, very_high: 4 }

/** A pasted rumour about an unlisted company: verdict, red flags in its own words, listing proof, corroboration. */
export default function RumourCheck({ r }: { r: Rumour }) {
  const v = VERDICT[r.verdict]
  const Icon = v.icon
  return (
    <div className="rounded-3xl bg-white ring-1 ring-black/5 shadow-[0_10px_40px_-20px_#0f2e2240] overflow-hidden">
      {/* verdict banner */}
      <div className={`${v.bg} ring-1 ${v.ring} px-5 py-4 flex flex-wrap items-center gap-4`}>
        <span className="w-11 h-11 rounded-2xl bg-white flex items-center justify-center shadow-sm">
          <Icon size={22} style={{ color: v.color }} />
        </span>
        <div className="flex-1 min-w-[220px]">
          <p className="text-[18px] font-bold" style={{ color: v.color }}>
            {v.label}
          </p>
          <p className="text-[12.5px] text-sage-700">
            {v.sub} · source: {r.provenance.replace('_', ' ')} (tier {r.tier})
          </p>
        </div>
        <div className="text-right">
          <p className="text-[11px] text-sage-600">Risk if you act on it</p>
          <div className="flex gap-1 mt-1 justify-end">
            {[1, 2, 3, 4].map((k) => (
              <span
                key={k}
                className="w-5 h-2.5 rounded-sm"
                style={{ background: k <= RISK[r.risk] ? (RISK[r.risk] >= 4 ? '#dc2626' : '#f59e0b') : '#e5e7eb' }}
              />
            ))}
          </div>
          <p className="text-[11px] font-semibold mt-0.5" style={{ color: RISK[r.risk] >= 4 ? '#b91c1c' : '#b45309' }}>
            {r.risk.replace('_', ' ')}
          </p>
        </div>
      </div>

      <div className="p-5 flex flex-col gap-5">
        {/* the solid answer first */}
        <div>
          <p className="text-[11px] uppercase tracking-wider font-semibold" style={{ color: v.color }}>
            Bottom line
          </p>
          <p className="text-[21px] font-bold leading-snug tracking-tight text-sage-900 mt-1">{r.bottom_line}</p>
        </div>
        <div className="grid grid-cols-2 sm:grid-cols-5 gap-2">
          {r.facts.map((f) => {
            const bad = f.value === '0' || f.value === 'No' || (f.label.startsWith('red flags') && Number(f.value) > 0)
            return (
              <div key={f.label} className="rounded-2xl bg-[#f8fbf6] ring-1 ring-black/5 px-3 py-3 text-center">
                <p
                  className={`text-[26px] font-extrabold tabular-nums leading-none ${bad ? 'text-red-600' : 'text-green-700'}`}
                >
                  {f.value}
                </p>
                <p className="text-[11px] text-sage-600 mt-1.5 leading-tight">{f.label}</p>
              </div>
            )
          })}
        </div>
        <p className="text-[14px] text-sage-700 leading-relaxed">{r.summary}</p>

        {r.red_flags.length > 0 && (
          <div>
            <p className="text-[12px] font-semibold text-sage-700 mb-2 flex items-center gap-1.5">
              <ShieldAlert size={14} className="text-red-600" />
              {r.red_flags.length} red flag{r.red_flags.length === 1 ? '' : 's'} in the message itself
            </p>
            <div className="grid sm:grid-cols-2 gap-2">
              {r.red_flags.map((f, i) => (
                <motion.div
                  key={f.label}
                  initial={{ opacity: 0, y: 6 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: i * 0.05 }}
                  className="rounded-2xl bg-[#fdf8f6] ring-1 ring-red-100 p-3"
                >
                  <div className="flex items-center gap-2">
                    <span className="text-[12.5px] font-semibold text-red-800">{f.label}</span>
                    <mark className="ml-auto text-[11px] bg-red-100 text-red-800 rounded px-1.5 py-0.5 truncate max-w-[55%]">
                      "{f.quote}"
                    </mark>
                  </div>
                  <p className="text-[12px] text-sage-700 mt-1 leading-relaxed">{f.why}</p>
                </motion.div>
              ))}
            </div>
          </div>
        )}

        {r.checks.map((c) => (
          <div key={c.company} className="grid md:grid-cols-2 gap-3">
            <div className="rounded-2xl bg-[#f8fbf6] ring-1 ring-black/5 p-4">
              <p className="text-[12px] font-semibold text-sage-700 flex items-center gap-1.5">
                <SearchX size={14} className="text-teal-700" /> Is {c.company} listed?
              </p>
              <p className="text-[13.5px] mt-1.5">
                <b className="text-red-700">No.</b> It is not among the {c.checked.toLocaleString('en-IN')} companies on
                NSE's official list, so its shares can't be bought on the exchange.
              </p>
              <a
                href={c.list_url}
                target="_blank"
                rel="noreferrer"
                className="text-[11.5px] text-teal-700 hover:underline inline-flex items-center gap-1 mt-1"
              >
                <ExternalLink size={11} /> NSE official equity list
              </a>
            </div>
            <div className="rounded-2xl bg-[#f8fbf6] ring-1 ring-black/5 p-4">
              <p className="text-[12px] font-semibold text-sage-700 flex items-center gap-1.5">
                <Newspaper size={14} className="text-teal-700" /> Does anyone credible report it?
              </p>
              {c.corroboration.found === 0 ? (
                <p className="text-[13.5px] mt-1.5">
                  <b className="text-red-700">No.</b> A live news search found no article about "{c.corroboration.query}
                  " in the last 90 days, from any outlet.
                </p>
              ) : (
                <>
                  <p className="text-[13.5px] mt-1.5">
                    {c.corroboration.found} article{c.corroboration.found === 1 ? '' : 's'} found,{' '}
                    {c.corroboration.established} from established outlets.
                  </p>
                  {c.corroboration.items.map((n) => (
                    <a
                      key={n.url}
                      href={n.url}
                      target="_blank"
                      rel="noreferrer"
                      className="block text-[12px] text-sage-700 hover:underline mt-1 truncate"
                    >
                      • {n.title} <span className="text-sage-500">· {n.source}</span>
                    </a>
                  ))}
                </>
              )}
            </div>
          </div>
        ))}

        <div className="rounded-2xl bg-green-50/60 ring-1 ring-green-100 p-4">
          <p className="text-[12px] font-semibold text-green-800 mb-1">How to protect yourself</p>
          {r.advice.map((a) => (
            <p key={a} className="text-[13px] text-sage-800">
              ✓ {a}
            </p>
          ))}
        </div>
      </div>
    </div>
  )
}
