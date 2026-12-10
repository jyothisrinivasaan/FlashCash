import { useState } from 'react'
import { motion } from 'framer-motion'
import { Info } from 'lucide-react'
import { SourceLink } from '../ui'
import type { Metric } from '../../types'

// Real investor terms, explained the way you'd explain them to a friend.
const GLOSSARY: Record<string, { term: string; plain: string; rule: string; group: string }> = {
  rev_cagr: {
    term: 'Revenue CAGR',
    group: 'Growth',
    plain: 'How fast sales grew each year, on average.',
    rule: 'Above 12% a year is strong; below 5% is slow.',
  },
  pat_cagr: {
    term: 'Profit (PAT) CAGR',
    group: 'Growth',
    plain: 'How fast profit after tax grew each year, on average.',
    rule: 'Profit should grow at least as fast as sales.',
  },
  roe: {
    term: 'ROE (Return on Equity)',
    group: 'Quality',
    plain: 'Profit made on every ₹100 the owners have put in.',
    rule: 'Above 15% is good; above 20% is excellent.',
  },
  roce: {
    term: 'ROCE',
    group: 'Quality',
    plain: 'Profit on all the money used in the business, including loans.',
    rule: 'Above 15–18% means capital is used well.',
  },
  op_margin: {
    term: 'Operating margin',
    group: 'Quality',
    plain: 'Out of every ₹100 of sales, how much is left after running costs.',
    rule: 'Higher means pricing power; compare within the same sector.',
  },
  piotroski: {
    term: 'Piotroski F-score',
    group: 'Quality',
    plain: '9 yes/no health checks on profit, cash and debt, in one score.',
    rule: '7–9 healthy, 4–6 average, 0–3 weak.',
  },
  cash_conversion: {
    term: 'Cash conversion',
    group: 'Quality',
    plain: 'Does reported profit turn into real cash in the bank?',
    rule: 'Around 1 or more is good; below 0.8 is a warning.',
  },
  debt_equity: {
    term: 'Debt-to-Equity',
    group: 'Safety',
    plain: 'How much it has borrowed for every ₹1 the owners own.',
    rule: 'Below 0.5 is comfortable; above 1.5 is risky (banks differ).',
  },
  promoter_pledge: {
    term: 'Promoter pledge',
    group: 'Safety',
    plain: 'Owners using their shares as loan collateral.',
    rule: '0% is ideal; rising pledges are a red flag.',
  },
  pe: {
    term: 'P/E ratio',
    group: 'Valuation',
    plain: '₹ you pay today for every ₹1 of yearly profit.',
    rule: 'Lower is cheaper, but compare with the sector and with growth.',
  },
  pe_band: {
    term: 'P/E vs its own history',
    group: 'Valuation',
    plain: 'Is it pricier than usual for this company?',
    rule: 'High percentile = more expensive than its past.',
  },
  pb: {
    term: 'P/B ratio',
    group: 'Valuation',
    plain: 'Price compared with the net assets on the books.',
    rule: 'Common for banks; below 1 can mean cheap or troubled.',
  },
  div_yield: {
    term: 'Dividend yield',
    group: 'Valuation',
    plain: 'Yearly cash paid to you as a % of the share price.',
    rule: '1–3% is typical; very high can be a warning.',
  },
  mom_12_1: {
    term: '12-month momentum',
    group: 'Price',
    plain: 'How the price moved over the past year (skipping the last month).',
    rule: 'Past winners often keep winning for a while, but not forever.',
  },
  vol_1y: {
    term: 'Volatility',
    group: 'Risk',
    plain: 'How bumpy the price ride is.',
    rule: 'Below 22% calm, 22–32% normal, above 32% very bumpy.',
  },
  beta: {
    term: 'Beta',
    group: 'Risk',
    plain: 'If the market moves 1%, this stock tends to move about this much.',
    rule: 'Above 1 swings more than the market; below 1 swings less.',
  },
  mdd_1y: {
    term: 'Max drawdown (1 yr)',
    group: 'Risk',
    plain: 'The worst fall from a peak in the last year.',
    rule: 'This is how bad holding it felt at its worst.',
  },
  promoter_holding: {
    term: 'Promoter holding',
    group: 'Ownership',
    plain: 'How much the founders/owners still own.',
    rule: 'High and steady means owners have skin in the game.',
  },
  analyst_consensus: {
    term: 'Analyst consensus',
    group: 'Expectations',
    plain: 'Average professional rating: 1 = strong buy … 5 = sell.',
    rule: 'Useful but often optimistic.',
  },
  target_upside: {
    term: 'Target upside',
    group: 'Expectations',
    plain: 'Gap between today’s price and analysts’ average target.',
    rule: 'Targets are often too optimistic; treat as a mood, not a promise.',
  },
}
const ORDER = Object.keys(GLOSSARY)

export default function KeyMetricsExplained({ metrics }: { metrics: Metric[] }) {
  const [open, setOpen] = useState<string | null>(null)
  const [all, setAll] = useState(false)
  const byId = Object.fromEntries((metrics || []).map((m) => [m.id, m]))
  const items = ORDER.filter((id) => byId[id] && byId[id].display && !byId[id].display.startsWith('—'))
  const shown = all ? items : items.slice(0, 8)
  if (!items.length) return null
  return (
    <div className="p-5">
      <p className="text-[11px] uppercase tracking-[0.25em] text-sage-500">Key numbers, explained</p>
      <p className="text-sm text-sage-600 mt-1">
        The terms real investors use, in plain words. Bars show where it ranks among India's 20 largest companies.
      </p>
      <div className="grid md:grid-cols-2 gap-2.5 mt-4">
        {shown.map((id, i) => {
          const m = byId[id],
            g = GLOSSARY[id]
          const p = m.percentile
          const c =
            m.flag === 'good'
              ? '#22c55e'
              : m.flag === 'bad'
                ? '#ef4444'
                : m.flag === 'warn'
                  ? '#d97706'
                  : p == null
                    ? '#0ea5e9'
                    : p >= 0.66
                      ? '#22c55e'
                      : p >= 0.33
                        ? '#d97706'
                        : '#ef4444'
          const verdict =
            m.flag === 'good'
              ? 'Strong'
              : m.flag === 'bad'
                ? 'Weak'
                : m.flag === 'warn'
                  ? 'Watch'
                  : p == null
                    ? ''
                    : p >= 0.66
                      ? 'Better than most'
                      : p >= 0.33
                        ? 'Middle of the pack'
                        : 'Weaker than most'
          return (
            <motion.div
              key={id}
              initial={{ opacity: 0, y: 6 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.03 * i }}
              className="rounded-xl border border-line bg-canvas/50 p-3 cursor-pointer hover:border-sage-400"
              onClick={() => setOpen(open === id ? null : id)}
            >
              <div className="flex items-start justify-between gap-2">
                <div className="min-w-0">
                  <p className="text-[10px] text-sage-500">{g.group}</p>
                  <p className="text-sm font-semibold flex items-center gap-1">
                    {g.term} <Info size={11} className="text-sage-500" />
                  </p>
                </div>
                <div className="text-right shrink-0">
                  <p className="text-lg font-extrabold" style={{ color: c }}>
                    {m.display.split(' · ')[0].split(' (')[0]}
                  </p>
                  {verdict && (
                    <p className="text-[10px]" style={{ color: c }}>
                      {verdict}
                    </p>
                  )}
                </div>
              </div>
              <p className="text-[12px] text-sage-700 mt-1">{g.plain}</p>
              {p != null && (
                <div className="mt-2">
                  <div className="relative h-2 rounded-full bg-gradient-to-r from-red-500/40 via-amber-500/40 to-emerald-500/40">
                    <motion.span
                      initial={{ left: 0 }}
                      animate={{ left: `calc(${p * 100}% - 6px)` }}
                      transition={{ type: 'spring', stiffness: 60 }}
                      className="absolute -top-1 w-3 h-4 rounded-sm bg-forest text-white shadow-[0_0_8px_#fff]"
                    />
                  </div>
                  <div className="flex justify-between text-[9px] text-sage-400 mt-0.5">
                    <span>weaker</span>
                    <span>stronger</span>
                  </div>
                </div>
              )}
              {open === id && (
                <div className="mt-2 text-[11px] rounded-lg bg-brand-500/10 px-2 py-1.5 text-brand-800">
                  <p>
                    <b>Rule of thumb:</b> {g.rule}
                  </p>
                  <p className="mt-1 text-brand-700/70">Research: {m.research}</p>
                  <div className="mt-1">
                    <SourceLink href={m.source_url} label={m.source} />
                  </div>
                </div>
              )}
            </motion.div>
          )
        })}
      </div>
      {items.length > 8 && (
        <button onClick={() => setAll(!all)} className="mt-3 text-xs text-teal-700 hover:underline">
          {all ? 'Show fewer' : `Show all ${items.length} key numbers`}
        </button>
      )}
    </div>
  )
}
