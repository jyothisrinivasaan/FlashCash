import { useEffect, useState } from 'react'
import { motion } from 'framer-motion'
import { Bar, BarChart, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { FileDown, Loader2 } from 'lucide-react'
import { api, inr, pct } from '../../api'

function Cited({ text, evidence }: { text: string; evidence: any[] }) {
  const parts = text.split(/(\[\d+\])/g)
  return (
    <>
      {parts.map((p, i) => {
        const m = p.match(/\[(\d+)\]/)
        if (!m) return <span key={i}>{p}</span>
        const e = evidence[Number(m[1]) - 1]
        return e ? (
          <a
            key={i}
            href={e.url}
            target="_blank"
            rel="noreferrer"
            title={`${e.text} · ${e.source}`}
            className="align-super text-[9px] font-bold text-violet-300 hover:text-violet-100 mx-0.5"
          >
            [{m[1]}]
          </a>
        ) : (
          <span key={i}>{p}</span>
        )
      })}
    </>
  )
}

function Section({ n, title, children }: { n: number; title: string; children: any }) {
  return (
    <section className="break-inside-avoid">
      <h4 className="text-[11px] uppercase tracking-[0.22em] text-violet-300/80 mb-2">
        <span className="text-white/30 mr-2">{String(n).padStart(2, '0')}</span>
        {title}
      </h4>
      <div className="text-[14px] text-white/80 leading-relaxed">{children}</div>
    </section>
  )
}

/** Investment-committee style research memo: narrative by Claude (cited), numbers and quant by code. */
export default function Memo({ runId }: { runId: string }) {
  const [m, setM] = useState<any>(null)
  const [err, setErr] = useState<string | null>(null)
  useEffect(() => {
    api
      .memo(runId)
      .then(setM)
      .catch((e) => setErr(String(e)))
  }, [runId])
  if (err) return <p className="p-5 text-sm text-red-400">{err}</p>
  if (!m)
    return (
      <div className="p-8 flex flex-col items-center gap-3 text-center">
        <Loader2 className="animate-spin text-violet-300" />
        <p className="text-sm text-white/70">The senior analyst is writing the memo…</p>
        <p className="text-xs text-white/40">
          Assembling ~70 verified numbers, the quant model, scenarios and the debate into an investment-committee memo
          (≈20s).
        </p>
      </div>
    )
  const N = m.narrative,
    Q = m.quant,
    ev = m.evidence
  const viewColor = N.desk_view.startsWith('Positive')
    ? '#22c55e'
    : N.desk_view.startsWith('Negative')
      ? '#dc2626'
      : '#d97706'
  const drivers = Q.drivers.map((d: any) => ({ name: d.label, push: d.push }))
  return (
    <div className="print-area p-6 md:p-8 flex flex-col gap-7 bg-gradient-to-b from-white/[0.02] to-transparent">
      {/* masthead */}
      <div className="flex flex-wrap items-start gap-4 border-b border-white/10 pb-5">
        <div className="flex-1 min-w-[240px]">
          <p className="text-[10px] uppercase tracking-[0.3em] text-white/40">
            FlashCash Research · Equity memo · {m.date}
          </p>
          <h3 className="text-2xl md:text-[28px] font-semibold tracking-tight leading-tight mt-2">{N.title}</h3>
          <p className="text-sm text-white/50 mt-1">
            {m.name} · NSE: {m.symbol} · {m.sector}
          </p>
        </div>
        <div className="flex gap-3">
          <div
            className="rounded-2xl px-4 py-3 text-center"
            style={{ background: viewColor + '14', boxShadow: `inset 0 0 0 1px ${viewColor}44` }}
          >
            <p className="text-[10px] text-white/50">Desk view</p>
            <p className="font-semibold" style={{ color: viewColor }}>
              {N.desk_view}
            </p>
          </div>
          <div className="rounded-2xl px-4 py-3 text-center bg-white/[0.04]">
            <p className="text-[10px] text-white/50">P(beat NIFTY, 4 wks)</p>
            <p className="font-semibold text-lg tabular-nums">{pct(Q.final_prob)}</p>
          </div>
          <button
            onClick={() => window.print()}
            className="no-print self-center rounded-full bg-white text-black text-xs font-semibold px-4 py-2 flex items-center gap-1.5"
          >
            <FileDown size={14} /> PDF
          </button>
        </div>
      </div>

      <Section n={1} title="Executive summary">
        <p className="text-[15px] text-white/90">
          <Cited text={N.executive_summary} evidence={ev} />
        </p>
      </Section>

      <div className="grid md:grid-cols-2 gap-6">
        <Section n={2} title="Investment thesis">
          {N.thesis_points.map((t: string, i: number) => (
            <p key={i} className="mb-1.5">
              + <Cited text={t} evidence={ev} />
            </p>
          ))}
        </Section>
        <Section n={3} title="Key risks">
          {N.risk_points.map((t: string, i: number) => (
            <p key={i} className="mb-1.5 text-amber-50/80">
              − <Cited text={t} evidence={ev} />
            </p>
          ))}
        </Section>
      </div>

      <Section n={4} title="Business overview">
        <p>
          <Cited text={N.business_overview} evidence={ev} />
        </p>
        <div className="flex flex-wrap gap-x-6 gap-y-1 mt-2 text-[12px] text-white/50">
          {m.company.facts?.founded && <span>Founded {m.company.facts.founded}</span>}
          {m.company.facts?.listed_on_nse && <span>Listed on NSE {m.company.facts.listed_on_nse}</span>}
          {m.company.facts?.headquarters && <span>HQ {m.company.facts.headquarters}</span>}
          {m.company.facts?.employees && (
            <span>{Number(m.company.facts.employees).toLocaleString('en-IN')} employees</span>
          )}
          {m.company.facts?.market_cap_relatable && <span>Market cap {m.company.facts.market_cap_relatable}</span>}
        </div>
      </Section>

      <Section n={5} title="Financial analysis">
        <p>
          <Cited text={N.financial_analysis} evidence={ev} />
        </p>
      </Section>
      <Section n={6} title="Valuation">
        <p>
          <Cited text={N.valuation_analysis} evidence={ev} />
        </p>
      </Section>

      {/* quant */}
      <Section n={7} title="Quantitative analysis">
        <p className="mb-4">
          <Cited text={N.quant_analysis} evidence={ev} />
        </p>
        <div className="grid md:grid-cols-3 gap-3">
          {[
            ['Quant model', pct(Q.ml_prob, 1), 'LightGBM, calibrated'],
            [
              'After debate',
              pct(Q.final_prob, 1),
              `Judge shift ${Q.judge_shift >= 0 ? '+' : ''}${Number(Q.judge_shift).toFixed(2)} log-odds`,
            ],
            ['90% price range (4 wks)', `${inr(Q.range_90[0])}–${inr(Q.range_90[1])}`, `from ${inr(Q.last_price)}`],
            [
              'Chance it ends higher',
              pct(Q.road_odds.up),
              `up 5%+: ${pct(Q.road_odds.up_5)} · down 5%+: ${pct(Q.road_odds.down_5)}`,
            ],
            [
              'Model skill (out-of-sample)',
              `Brier ${Q.model.brier?.toFixed(4)}`,
              `coin flip ${Q.model.brier_baseline?.toFixed(4)} · AUC ${Q.model.auc?.toFixed(3)}`,
            ],
            ['Evidence checked', `${Q.citations_verified} citations`, `${Q.claims_removed} unsupported claims removed`],
          ].map(([a, b, c]) => (
            <div key={a} className="rounded-xl bg-white/[0.035] p-3">
              <p className="text-[10px] text-white/45">{a}</p>
              <p className="font-semibold tabular-nums">{b}</p>
              <p className="text-[10px] text-white/40">{c}</p>
            </div>
          ))}
        </div>
        <div className="grid md:grid-cols-2 gap-5 mt-4">
          <div>
            <p className="text-[11px] text-white/45 mb-1">What drives the model (feature contributions)</p>
            <div className="h-44">
              <ResponsiveContainer>
                <BarChart data={drivers} layout="vertical" margin={{ left: 4 }}>
                  <XAxis type="number" hide />
                  <YAxis type="category" dataKey="name" width={170} tick={{ fill: '#cfd6cc', fontSize: 10.5 }} />
                  <Tooltip
                    contentStyle={{ background: '#ffffff', border: '1px solid #e6ebe4', fontSize: 11 }}
                    formatter={(v: any) => Number(v).toFixed(3)}
                  />
                  <Bar dataKey="push" radius={4}>
                    {drivers.map((d: any, i: number) => (
                      <Cell key={i} fill={d.push >= 0 ? '#22c55e' : '#dc2626'} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
          <div>
            <p className="text-[11px] text-white/45 mb-1">Scenario analysis (4 weeks, 5,000 simulated paths)</p>
            <table className="w-full text-[12.5px]">
              <tbody>
                {Q.scenarios.map((s: any) => (
                  <tr key={s.name} className="border-b border-white/[0.06]">
                    <td className="py-2 text-white/70">{s.name}</td>
                    <td className="text-right tabular-nums">{inr(s.price)}</td>
                    <td
                      className={`text-right tabular-nums w-16 ${s.change >= 0 ? 'text-emerald-300' : 'text-red-300'}`}
                    >
                      {s.change >= 0 ? '+' : ''}
                      {pct(s.change, 1)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            <p className="text-[11px] text-white/45 mt-3 mb-1">10-pillar evidence scores (vs 20 large caps)</p>
            <div className="grid grid-cols-5 gap-1">
              {Object.entries(Q.pillars).map(([k, v]: any) => (
                <div key={k} className="text-center">
                  <div className="h-12 rounded bg-white/[0.04] flex items-end overflow-hidden">
                    <div
                      className="w-full bg-gradient-to-t from-violet-500 to-cyan-400"
                      style={{ height: `${v ?? 0}%` }}
                    />
                  </div>
                  <p className="text-[9px] text-white/45 mt-0.5 truncate">{k.replace('_', ' ')}</p>
                  <p className="text-[10px] tabular-nums">{v ?? '—'}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      </Section>

      <Section n={8} title="Ownership, sentiment & catalysts">
        <p>
          <Cited text={N.ownership_and_sentiment} evidence={ev} />
        </p>
        {N.catalysts?.length > 0 && (
          <ul className="mt-2 list-disc pl-5">
            {N.catalysts.map((c: string, i: number) => (
              <li key={i}>
                <Cited text={c} evidence={ev} />
              </li>
            ))}
          </ul>
        )}
        {m.events?.length > 0 && (
          <p className="text-[12px] text-white/45 mt-2">
            Calendar: {m.events.map((e: any) => `${e.date} ${e.label}`).join(' · ')}
          </p>
        )}
      </Section>

      {/* data appendix */}
      <Section n={9} title="Financial data appendix">
        <div className="grid md:grid-cols-2 gap-x-6 gap-y-5">
          {m.tables.map((t: any) => (
            <div key={t.section} className="break-inside-avoid">
              <p className="text-[12px] font-semibold text-white/80 mb-1">{t.section}</p>
              <table className="w-full text-[12px]">
                <tbody>
                  {t.rows.map((r: any) => (
                    <tr key={r.metric} className="border-b border-white/[0.05]">
                      <td className="py-1.5 text-white/60 pr-2">{r.metric}</td>
                      <td
                        className="text-right tabular-nums text-white/90 whitespace-nowrap"
                        style={{ color: r.flag === 'good' ? '#86efac' : r.flag === 'bad' ? '#fca5a5' : undefined }}
                      >
                        {r.value.split(' · ')[0].slice(0, 26)}
                      </td>
                      <td className="text-right w-10 text-white/35 tabular-nums">
                        {r.percentile != null ? `${Math.round(r.percentile * 100)}p` : ''}
                      </td>
                      <td className="text-right w-8">
                        {r.ref && (
                          <a href={r.url} target="_blank" rel="noreferrer" className="text-[9px] text-violet-300">
                            [{r.ref}]
                          </a>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ))}
        </div>
        <p className="text-[10px] text-white/35 mt-2">
          "p" = percentile vs India's 20 largest companies (higher = better on that metric).
        </p>
      </Section>

      <div className="grid md:grid-cols-2 gap-6">
        <Section n={10} title="What would change our view">
          {N.what_would_change_our_view.map((t: string, i: number) => (
            <p key={i} className="mb-1">
              → <Cited text={t} evidence={ev} />
            </p>
          ))}
        </Section>
        <Section n={11} title="Conclusion">
          <p>
            <Cited text={N.conclusion} evidence={ev} />
          </p>
        </Section>
      </div>

      <Section n={12} title="Sources">
        <ol className="text-[11px] text-white/50 columns-1 md:columns-2 gap-6">
          {ev.map(
            (e: any, i: number) =>
              m.cited.includes(i + 1) && (
                <li key={i} className="mb-1 break-inside-avoid">
                  <span className="text-violet-300">[{i + 1}]</span> {e.text.slice(0, 120)} ·{' '}
                  <a href={e.url} target="_blank" rel="noreferrer" className="underline decoration-dotted">
                    {e.source}
                  </a>{' '}
                  (tier {e.tier})
                </li>
              ),
          )}
        </ol>
      </Section>
      <motion.p
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        className="text-[10px] text-white/35 border-t border-white/10 pt-3"
      >
        {m.disclosure} Narrative written by Claude from verified evidence only; all numbers computed by code from the
        cited sources.
      </motion.p>
    </div>
  )
}
