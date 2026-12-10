import type { ReactNode } from 'react'
import { ArrowDownRight, ArrowUpRight, Check, CircleAlert, Minus, ShieldAlert, TrendingUp } from 'lucide-react'
import { inr, pct } from '../../api'
import { formatMemoDate, ordinalPercentile, splitCitations, viewTone } from '../../memoFormat'
import type { Memo } from '../../types'

type Evidence = Memo['evidence']

const PILLAR_LABELS: Record<string, string> = {
  growth: 'Growth',
  quality: 'Quality',
  safety: 'Safety',
  valuation: 'Valuation',
  momentum: 'Momentum & risk',
  smart_money: 'Smart money',
  expectations: 'Expectations',
  news: 'News & attention',
  macro: 'Macro & sector',
  governance: 'Governance',
}

/** Narrative text with its [n] references shown as one clickable superscript group per claim. */
function Cited({ text, evidence }: { text: string; evidence: Evidence }) {
  return (
    <>
      {splitCitations(text).map((part, i) =>
        part.kind === 'text' ? (
          <span key={i}>{part.text}</span>
        ) : (
          <sup key={i} className="memo-cite">
            {part.refs.map((n, j) => {
              const e = evidence[n - 1]
              return (
                <span key={n}>
                  {j > 0 && ', '}
                  {e ? (
                    <a href={e.url} target="_blank" rel="noreferrer" title={`${e.text} (${e.source})`}>
                      {n}
                    </a>
                  ) : (
                    n
                  )}
                </span>
              )
            })}
          </sup>
        ),
      )}
    </>
  )
}

type SectionProps = { id: string; n: number; title: string; children: ReactNode; className?: string }

function Section({ id, n, title, children, className = '' }: SectionProps) {
  return (
    <section className={`memo-section ${className}`} aria-labelledby={`${id}-s${n}`}>
      <h3 id={`${id}-s${n}`} className="memo-h">
        <span className="memo-h-num">{String(n).padStart(2, '0')}</span>
        {title}
      </h3>
      {children}
    </section>
  )
}

function Kpi({ label, value, note }: { label: string; value: ReactNode; note?: ReactNode }) {
  return (
    <div className="memo-kpi">
      <p className="memo-kpi-label">{label}</p>
      <p className="memo-kpi-value">{value}</p>
      {note && <p className="memo-kpi-note">{note}</p>}
    </div>
  )
}

/** Diverging bars: what pushes the model's odds up (right, green) or down (left, red). */
function DriverChart({ drivers }: { drivers: Memo['quant']['drivers'] }) {
  const rows = [...drivers].sort((a, b) => Math.abs(b.push) - Math.abs(a.push))
  const max = Math.max(...rows.map((d) => Math.abs(d.push)), 1e-9)
  return (
    <figure className="memo-figure">
      <figcaption className="memo-fig-title">What drives the model</figcaption>
      <div className="memo-legend" aria-hidden="true">
        <span>
          <i className="memo-swatch memo-swatch-down" /> Lowers the odds
        </span>
        <span>
          <i className="memo-swatch memo-swatch-up" /> Raises the odds
        </span>
      </div>
      <table className="memo-drivers">
        <caption className="sr-only">Signal, direction and strength of each model driver</caption>
        <tbody>
          {rows.map((d) => {
            const w = `${(Math.abs(d.push) / max) * 100}%`
            const up = d.push >= 0
            return (
              <tr key={d.feature}>
                <th scope="row">{d.label.charAt(0).toUpperCase() + d.label.slice(1)}</th>
                <td className="memo-drivers-side memo-drivers-down">
                  {!up && <span className="memo-bar memo-bar-down" style={{ width: w }} />}
                </td>
                <td className="memo-drivers-side">
                  {up && <span className="memo-bar memo-bar-up" style={{ width: w }} />}
                </td>
                <td className="memo-num">
                  <span className="sr-only">{up ? 'raises the odds by' : 'lowers the odds by'} </span>
                  {up ? '+' : '−'}
                  {Math.abs(d.push).toFixed(3)}
                </td>
              </tr>
            )
          })}
        </tbody>
      </table>
      <p className="memo-fig-note">
        Contribution of each signal to the model's log-odds; a longer bar is a stronger effect.
      </p>
    </figure>
  )
}

/** Horizontal bars for the 10 pillar percentiles, one hue, with the score written beside each bar. */
function PillarChart({ pillars }: { pillars: Memo['quant']['pillars'] }) {
  return (
    <figure className="memo-figure">
      <figcaption className="memo-fig-title">10-pillar evidence scores</figcaption>
      <dl className="memo-pillars">
        {Object.entries(pillars).map(([k, v]) => (
          <div key={k} className="memo-pillar">
            <dt>{PILLAR_LABELS[k] ?? k.replace('_', ' ')}</dt>
            <dd>
              <span className="memo-pillar-track">
                <span className="memo-pillar-fill" style={{ width: `${v ?? 0}%` }} />
              </span>
              <span className="memo-num">{v ?? '–'}</span>
            </dd>
          </div>
        ))}
      </dl>
      <p className="memo-fig-note">Percentile versus India's 20 largest companies, 0 to 100; higher is better.</p>
    </figure>
  )
}

/** Long free-text values (filings, holder names) are cut so they never break the table layout. */
function shorten(text: string, max: number): string {
  return text.length > max ? `${text.slice(0, max - 1).trimEnd()}…` : text
}

function Change({ value }: { value: number }) {
  const up = value >= 0.0005
  const down = value <= -0.0005
  const Icon = up ? ArrowUpRight : down ? ArrowDownRight : Minus
  return (
    <span className={`memo-change ${up ? 'is-up' : down ? 'is-down' : ''}`}>
      <Icon size={12} aria-hidden="true" />
      {up ? '+' : ''}
      {pct(up || down ? value : 0, 1)}
    </span>
  )
}

/** The institutional research memo as a document: readable on screen and laid out for A4 when printed. */
export default function MemoDocument({ m, id = 'memo' }: { m: Memo; id?: string }) {
  const N = m.narrative,
    Q = m.quant,
    ev = m.evidence
  const tone = viewTone(N.desk_view)
  const facts = m.company.facts ?? {}
  const factRows: [string, string][] = [
    ['Founded', facts.founded ? String(facts.founded) : ''],
    ['Listed on NSE', facts.listed_on_nse ? String(facts.listed_on_nse) : ''],
    ['Headquarters', facts.headquarters ? String(facts.headquarters) : ''],
    ['Employees', facts.employees ? Number(facts.employees).toLocaleString('en-IN') : ''],
    ['Market cap', facts.market_cap_relatable ? String(facts.market_cap_relatable) : ''],
  ]
  const shift = Number(Q.judge_shift)
  const sources = ev.map((e, i) => ({ ...e, n: i + 1 })).filter((e) => m.cited.includes(e.n))

  return (
    <article className="memo" aria-label={`Research memo: ${m.name}`}>
      {/* masthead */}
      <header className="memo-mast">
        <div className="memo-mast-top">
          <span>FlashCash Research · Equity research memo</span>
          <span>{formatMemoDate(m.date)}</span>
        </div>
        <div className="memo-mast-main">
          <div>
            <h2 className="memo-title">{N.title}</h2>
            <p className="memo-sub">
              {m.name} · NSE: {m.symbol} · {m.sector}
            </p>
          </div>
          <div className={`memo-view is-${tone}`}>
            <span className="memo-view-label">Desk view</span>
            <span className="memo-view-value">{N.desk_view}</span>
          </div>
        </div>
      </header>

      <div className="memo-kpis">
        <Kpi
          label="Chance of beating NIFTY (4 weeks)"
          value={pct(Q.final_prob, 1)}
          note={`quant model ${pct(Q.ml_prob, 1)}`}
        />
        <Kpi
          label="90% price range (4 weeks)"
          value={`${inr(Q.range_90[0])} – ${inr(Q.range_90[1])}`}
          note={`last price ${inr(Q.last_price)}`}
        />
        <Kpi
          label="Chance it ends higher"
          value={pct(Q.road_odds.up)}
          note={`up 5%+ ${pct(Q.road_odds.up_5)} · down 5%+ ${pct(Q.road_odds.down_5)}`}
        />
        <Kpi
          label="Evidence checked"
          value={`${Q.citations_verified} citations`}
          note={`${Q.claims_removed} unsupported claims removed`}
        />
      </div>

      <Section id={id} n={1} title="Executive summary">
        <p className="memo-lead">
          <Cited text={N.executive_summary} evidence={ev} />
        </p>
      </Section>

      <div className="memo-two">
        <Section id={id} n={2} title="Investment thesis" className="memo-panel memo-panel-up">
          <ul className="memo-list">
            {N.thesis_points.map((t, i) => (
              <li key={i}>
                <Check size={14} className="memo-list-icon is-up" aria-hidden="true" />
                <span>
                  <Cited text={t} evidence={ev} />
                </span>
              </li>
            ))}
          </ul>
        </Section>
        <Section id={id} n={3} title="Key risks" className="memo-panel memo-panel-down">
          <ul className="memo-list">
            {N.risk_points.map((t, i) => (
              <li key={i}>
                <ShieldAlert size={14} className="memo-list-icon is-down" aria-hidden="true" />
                <span>
                  <Cited text={t} evidence={ev} />
                </span>
              </li>
            ))}
          </ul>
        </Section>
      </div>

      <Section id={id} n={4} title="Business overview">
        <p className="memo-p">
          <Cited text={N.business_overview} evidence={ev} />
        </p>
        <dl className="memo-facts">
          {factRows
            .filter(([, v]) => v)
            .map(([k, v]) => (
              <div key={k}>
                <dt>{k}</dt>
                <dd>{v}</dd>
              </div>
            ))}
        </dl>
      </Section>

      <Section id={id} n={5} title="Financial analysis">
        <p className="memo-p">
          <Cited text={N.financial_analysis} evidence={ev} />
        </p>
      </Section>

      <Section id={id} n={6} title="Valuation">
        <p className="memo-p">
          <Cited text={N.valuation_analysis} evidence={ev} />
        </p>
      </Section>

      <Section id={id} n={7} title="Quantitative analysis" className="memo-quant">
        <p className="memo-p">
          <Cited text={N.quant_analysis} evidence={ev} />
        </p>
        <div className="memo-kpis memo-kpis-quiet">
          <Kpi label="Quant model (LightGBM, calibrated)" value={pct(Q.ml_prob, 1)} />
          <Kpi
            label="After the bull / bear debate"
            value={pct(Q.final_prob, 1)}
            note={`judge shift ${shift >= 0 ? '+' : '−'}${Math.abs(shift).toFixed(2)} log-odds`}
          />
          <Kpi
            label="Model skill (out of sample)"
            value={`Brier ${Q.model.brier?.toFixed(4) ?? '–'}`}
            note={`coin flip ${Q.model.brier_baseline?.toFixed(4) ?? '–'} · AUC ${Q.model.auc?.toFixed(3) ?? '–'}`}
          />
        </div>
        <div className="memo-two memo-charts">
          <DriverChart drivers={Q.drivers} />
          <div className="memo-stack">
            <figure className="memo-figure">
              <figcaption className="memo-fig-title">Scenarios at 4 weeks (5,000 simulated paths)</figcaption>
              <table className="memo-table">
                <thead>
                  <tr>
                    <th scope="col">Scenario</th>
                    <th scope="col" className="memo-num">
                      Price
                    </th>
                    <th scope="col" className="memo-num">
                      Change
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {Q.scenarios.map((s) => (
                    <tr key={s.name}>
                      <td>{s.name}</td>
                      <td className="memo-num">{inr(s.price)}</td>
                      <td className="memo-num">
                        <Change value={s.change} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </figure>
            <PillarChart pillars={Q.pillars} />
          </div>
        </div>
      </Section>

      <Section id={id} n={8} title="Ownership, sentiment and catalysts">
        <p className="memo-p">
          <Cited text={N.ownership_and_sentiment} evidence={ev} />
        </p>
        {N.catalysts?.length > 0 && (
          <>
            <p className="memo-subhead">Catalysts to watch</p>
            <ul className="memo-list">
              {N.catalysts.map((c, i) => (
                <li key={i}>
                  <TrendingUp size={14} className="memo-list-icon is-brand" aria-hidden="true" />
                  <span>
                    <Cited text={c} evidence={ev} />
                  </span>
                </li>
              ))}
            </ul>
          </>
        )}
        {m.events?.length > 0 && (
          <dl className="memo-facts">
            {m.events.map((e) => (
              <div key={`${e.date}-${e.label}`}>
                <dt>{formatMemoDate(e.date)}</dt>
                <dd>{e.label}</dd>
              </div>
            ))}
          </dl>
        )}
      </Section>

      <div className="memo-two">
        <Section id={id} n={9} title="What would change our view">
          <ul className="memo-list">
            {N.what_would_change_our_view.map((t, i) => (
              <li key={i}>
                <CircleAlert size={14} className="memo-list-icon is-muted" aria-hidden="true" />
                <span>
                  <Cited text={t} evidence={ev} />
                </span>
              </li>
            ))}
          </ul>
        </Section>
        <Section id={id} n={10} title="Conclusion">
          <div className="memo-bottomline">
            <p className="memo-bottomline-label">Bottom line · {N.desk_view}</p>
            <p>
              <Cited text={N.conclusion} evidence={ev} />
            </p>
          </div>
        </Section>
      </div>

      <Section id={id} n={11} title="Financial data appendix" className="memo-appendix">
        <div className="memo-appendix-grid">
          {m.tables.map((t) => (
            <table key={t.section} className="memo-table memo-table-zebra">
              <caption>{t.section}</caption>
              <colgroup>
                <col className="memo-col-metric" />
                <col className="memo-col-value" />
                <col className="memo-col-pctl" />
                <col className="memo-col-ref" />
              </colgroup>
              <thead>
                <tr>
                  <th scope="col">Metric</th>
                  <th scope="col" className="memo-num">
                    Value
                  </th>
                  <th scope="col" className="memo-num">
                    Pctl
                  </th>
                  <th scope="col" className="memo-num">
                    Ref
                  </th>
                </tr>
              </thead>
              <tbody>
                {t.rows.map((r) => (
                  <tr key={r.metric}>
                    <td>{r.metric}</td>
                    <td
                      className={`memo-num memo-val ${r.flag === 'good' ? 'is-up' : r.flag === 'bad' ? 'is-down' : ''}`}
                      title={r.value}
                    >
                      {r.flag === 'good' && <ArrowUpRight size={11} aria-label="strong" className="memo-flag" />}
                      {r.flag === 'bad' && <ArrowDownRight size={11} aria-label="weak" className="memo-flag" />}
                      {shorten(r.value.split(' · ')[0], 64)}
                    </td>
                    <td className="memo-num memo-dim">{r.percentile != null ? ordinalPercentile(r.percentile) : ''}</td>
                    <td className="memo-num">
                      {r.ref ? (
                        <a href={r.url} target="_blank" rel="noreferrer" className="memo-ref">
                          {r.ref}
                        </a>
                      ) : null}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          ))}
        </div>
        <p className="memo-fig-note">
          Pctl = percentile versus India's 20 largest companies (higher is better on that metric). Arrows mark values
          the engine flags as strong or weak. Ref = source number below.
        </p>
      </Section>

      <Section id={id} n={12} title="Sources" className="memo-sources">
        <ol className="memo-source-list">
          {sources.map((e) => (
            <li key={e.n}>
              <span className="memo-source-n">{e.n}</span>
              <span>
                {shorten(e.text, 160)}{' '}
                <a href={e.url} target="_blank" rel="noreferrer">
                  {e.source}
                </a>
                <span className="memo-dim"> · tier {e.tier}</span>
              </span>
            </li>
          ))}
        </ol>
      </Section>

      <footer className="memo-disclosure">
        <p>
          <strong>Important.</strong> {m.disclosure}
        </p>
        <p>
          The narrative was written by an AI analyst from verified evidence only, and every number was computed by code
          from the cited sources. Source tiers: 1 = official (NSE, BSE, RBI, SEBI); 2 = major financial outlets and
          established data providers; 3 = other, unverified sources.
        </p>
      </footer>
    </article>
  )
}
