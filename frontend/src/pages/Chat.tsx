import { useEffect, useRef, useState } from 'react'
import { AnimatePresence, motion } from 'framer-motion'
import { useNavigate } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import {
  ArrowRight,
  Bell,
  Bot,
  GraduationCap,
  Landmark,
  Newspaper,
  Scale,
  SendHorizontal,
  ShieldAlert,
  TrendingUp,
  FlaskConical,
  ListPlus,
} from 'lucide-react'
import {
  PolarAngleAxis,
  PolarGrid,
  PolarRadiusAxis,
  Radar,
  RadarChart,
  ResponsiveContainer,
  Legend,
  Tooltip,
  Pie,
  PieChart,
  Cell,
} from 'recharts'
import { api, inr, pct } from '../api'
import { getProfile, riskLimits } from '../progress'
import { pillarScores } from '../scores'
import LiveAnalysis from '../components/chat/LiveAnalysis'
import UnlistedAnalysis from '../components/chat/UnlistedAnalysis'
import SmartMoney from '../components/SmartMoney'
import Compass from '../components/Compass'
import { SourceLink } from '../components/ui'
import {
  isHistorical,
  type ChatReply,
  type DeskUpdate,
  type Discover,
  type KgImpact,
  type LearnAnswer,
  type Portfolio,
  type StockMetrics,
} from '../types'

type Card = ChatReply | ({ type: 'update' } & DeskUpdate)
type Msg = { id: string; role: 'user' | 'bot'; text?: string | null; card?: Card }
const uid = () => Math.random().toString(36).slice(2)
const COLORS = [
  '#22c55e',
  '#0ea5e9',
  '#16a34a',
  '#d97706',
  '#f472b6',
  '#14b8a6',
  '#f97316',
  '#a3e635',
  '#0d9488',
  '#6b7a70',
]

const STARTERS = [
  { label: 'Is it a good time to buy Zomato?', icon: TrendingUp },
  { label: 'Who are the newest companies on NSE?', icon: ListPlus },
  { label: 'Compare TCS vs Infosys', icon: Scale },
  { label: 'What is a P/E ratio?', icon: GraduationCap },
  { label: 'What if RBI hikes rates?', icon: Landmark },
  { label: 'Breaking: SEBI raids HDFC Bank over fraud, shares to crash (WhatsApp forward)', icon: FlaskConical },
]

export default function Chat() {
  const { i18n } = useTranslation()
  const [msgs, setMsgs] = useState<Msg[]>([])
  const [input, setInput] = useState('')
  const [newsMode, setNewsMode] = useState(false)
  const [busy, setBusy] = useState(false)
  const end = useRef<HTMLDivElement>(null)
  const since = useRef(Date.now() / 1000)

  useEffect(() => {
    end.current?.scrollIntoView({ behavior: 'smooth', block: 'end' })
  }, [msgs])

  // autonomous desk updates
  useEffect(() => {
    const t = setInterval(async () => {
      try {
        const r = await api.updates(since.current)
        if (r.updates.length) {
          since.current = r.now
          setMsgs((m) => [
            ...m,
            ...r.updates.map((u) => ({ id: uid(), role: 'bot' as const, card: { type: 'update' as const, ...u } })),
          ])
        }
      } catch {
        /* backend asleep */
      }
    }, 20_000)
    return () => clearInterval(t)
  }, [])

  const send = async (text: string, provenance?: string) => {
    if (!text.trim() || busy) return
    setInput('')
    if (!provenance) setMsgs((m) => [...m, { id: uid(), role: 'user', text }])
    setBusy(true)
    try {
      const card = await api.chat(text, i18n.language, provenance, newsMode ? 'news' : undefined)
      setMsgs((m) => [...m, { id: uid(), role: 'bot', text: card.text, card }])
    } catch (e) {
      setMsgs((m) => [...m, { id: uid(), role: 'bot', text: `Something went wrong: ${String(e)}` }])
    } finally {
      setBusy(false)
      setNewsMode(false)
    }
  }

  const empty = msgs.length === 0
  return (
    <div className="mx-auto max-w-4xl px-4 flex flex-col min-h-[calc(100vh-7rem)]">
      {empty ? (
        <div className="flex-1 flex flex-col items-center justify-center text-center py-10">
          <span className="inline-flex items-center gap-2 rounded-full border border-brand-700/25 bg-brand-300/10 px-3.5 py-1 text-[11px] font-semibold tracking-[0.18em] uppercase text-brand-700">
            <span className="w-1.5 h-1.5 rounded-full bg-green-600" /> AI research desk · paper trading only
          </span>
          <motion.h1
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.15 }}
            className="text-4xl md:text-6xl font-bold tracking-tight mt-7 leading-[1.08]"
          >
            Your finances, <span className="text-gradient">simplified.</span>
          </motion.h1>
          <motion.p
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 0.3 }}
            className="text-sage-700 mt-4 max-w-xl text-[15px] leading-relaxed"
          >
            Where speed meets smart finance. 12 AI agents read the filings, check the news for rumours,{' '}
            <b className="text-ink">argue it out in front of you</b>, and give you honest odds, with proof for every
            claim.
          </motion.p>
          <div className="grid sm:grid-cols-2 gap-2.5 mt-8 w-full">
            {STARTERS.map((s, i) => (
              <motion.button
                key={s.label}
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.35 + i * 0.06 }}
                whileHover={{ y: -2 }}
                onClick={() => send(s.label)}
                className="text-left text-sm rounded-2xl glass px-4 py-3.5 flex items-center"
              >
                <span className="chip-icon mr-3">
                  <s.icon size={15} />
                </span>
                <span className="align-middle">{s.label}</span>
              </motion.button>
            ))}
          </div>
          <p className="text-[11px] text-sage-500 mt-7">
            All ~2,600 NSE-listed companies · live NSE, RBI & market data · English · हिन्दी · தமிழ் · education, not
            advice
          </p>
        </div>
      ) : (
        <div className="flex-1 flex flex-col gap-4 py-6">
          <AnimatePresence initial={false}>
            {msgs.map((m) => (
              <motion.div
                key={m.id}
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                className={m.role === 'user' ? 'self-end max-w-[85%]' : 'self-stretch'}
              >
                {m.role === 'user' ? (
                  <div className="rounded-2xl rounded-br-md bg-gradient-to-br from-[#0f3d2e] to-[#15803d] text-white px-4 py-2.5 text-[15px] shadow-[0_8px_30px_-8px_#15803d]">
                    {m.text}
                  </div>
                ) : (
                  <div className="flex gap-3">
                    <div className="w-8 h-8 rounded-xl bg-gradient-to-br from-[#a3e66b] to-[#4cc13a] flex items-center justify-center shrink-0">
                      <Bot size={16} />
                    </div>
                    <div className="flex-1 min-w-0 flex flex-col gap-2">
                      {m.text && <p className="text-[15px] text-sage-900 leading-relaxed">{m.text}</p>}
                      {m.card && <BotCard card={m.card} onSend={send} />}
                    </div>
                  </div>
                )}
              </motion.div>
            ))}
          </AnimatePresence>
          {busy && (
            <p role="status" aria-live="polite" className="text-xs text-sage-500 pl-11">
              thinking…
            </p>
          )}
          <div ref={end} />
        </div>
      )}

      <div className="sticky bottom-0 pb-4 pt-2 bg-gradient-to-t from-[#f2f5f0] via-[#f2f5f0cc] to-transparent">
        <form
          onSubmit={(e) => {
            e.preventDefault()
            send(input)
          }}
          className={`flex items-end gap-2 rounded-2xl glass px-3 py-2 shadow-[0_20px_50px_-20px_#15803d] ${newsMode ? 'border-amber-500/70' : 'focus-within:border-brand-500/70'}`}
        >
          <button
            type="button"
            aria-label="News verification mode"
            aria-pressed={newsMode}
            onClick={() => setNewsMode(!newsMode)}
            title="Paste news for the desk to verify (judge test)"
            className={`p-2 rounded-lg ${newsMode ? 'bg-amber-600 text-white' : 'text-sage-600 hover:text-ink'}`}
          >
            <Newspaper size={18} />
          </button>
          <textarea
            aria-label="Ask FlashCash about a stock"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            rows={1}
            onKeyDown={(e) => {
              if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault()
                send(input)
              }
            }}
            placeholder={
              newsMode
                ? 'Paste a news item or rumour. The desk verifies it and re-runs affected stocks…'
                : 'Ask about a stock: "Forecast TCS", "Who owns SBI?", "What if crude rises?"'
            }
            className="flex-1 bg-transparent resize-none outline-none text-sm py-2 max-h-40"
          />
          <button
            type="submit"
            aria-label="Send question"
            disabled={busy || !input.trim()}
            className="p-2 rounded-xl btn-primary disabled:opacity-40"
          >
            <SendHorizontal size={18} />
          </button>
        </form>
      </div>
    </div>
  )
}

function BotCard({ card, onSend }: { card: Card; onSend: (t: string, prov?: string) => void }) {
  switch (card.type) {
    case 'analyze':
      return <LiveAnalysis runId={card.run_id} symbol={card.symbol} />
    case 'unlisted':
      return <UnlistedAnalysis runId={card.run_id} name={card.name} />
    case 'discover':
      return <DiscoverCard data={card.data} onSend={onSend} />
    case 'learn':
      return <LearnCard a={card.data} onSend={onSend} />
    case 'feed':
      return <FeedCard card={card} />
    case 'need_provenance':
      return (
        <div className="flex flex-wrap gap-2">
          {card.options.map((o) => (
            <button
              key={o.id}
              onClick={() => onSend(card.pending, o.id)}
              className="text-xs px-3 py-1.5 rounded-full border border-amber-500/60 text-amber-800 hover:bg-amber-500/10"
            >
              {o.label}
            </button>
          ))}
        </div>
      )
    case 'refuse':
      return (
        <div className="rounded-xl border border-red-500/40 bg-red-500/5 p-3">
          <p className="text-xs text-red-700 font-bold flex items-center gap-1">
            <ShieldAlert size={13} /> Guardrail: no tips or promised returns
          </p>
          <div className="flex flex-wrap gap-2 mt-2">
            {(card.suggestions || []).map((s: string) => (
              <button
                key={s}
                onClick={() => onSend(s)}
                className="text-xs px-3 py-1.5 rounded-full border border-line hover:border-sage-500"
              >
                {s}
              </button>
            ))}
          </div>
        </div>
      )
    case 'ask':
      return (
        <div className="rounded-xl border border-line bg-panel/60 p-3">
          <p className="text-sm leading-relaxed">{card.answer}</p>
          <div className="mt-2 flex flex-col gap-0.5">
            {(card.citations || []).map((c) => (
              <p key={c.n} className="text-[11px] text-sage-600">
                [{c.n}] {c.source} <SourceLink href={c.url} label="open" />
              </p>
            ))}
          </div>
          <div className="flex flex-wrap gap-2 mt-2">
            {(card.suggestions || []).map((s: string) => (
              <button key={s} onClick={() => onSend(s)} className="text-xs px-3 py-1 rounded-full border border-line">
                {s}
              </button>
            ))}
          </div>
        </div>
      )
    case 'owners':
      return (
        <div className="rounded-xl border border-line bg-panel/60 p-3">
          <SmartMoney symbol={card.symbol} />
        </div>
      )
    case 'portfolio':
      return <PortfolioCard />
    case 'compare':
      return <CompareCard symbols={card.symbols} />
    case 'impact':
      return <ImpactCard node={card.node} />
    case 'update':
      return (
        <div className="flex flex-col gap-2">
          <p className="text-xs text-teal-700 flex items-center gap-1">
            <Bell size={13} /> Desk update (autonomous): {card.symbol}: {card.reason}. Re-researching (was{' '}
            {pct(card.prev_prob)}).
          </p>
          <LiveAnalysis runId={card.run_id} symbol={card.symbol} compact />
        </div>
      )
    default:
      return null
  }
}

function DiscoverCard({ data, onSend }: { data: Discover; onSend: (t: string) => void }) {
  return (
    <div className="rounded-3xl bg-tint ring-1 ring-white/[0.07] p-5">
      <div className="flex flex-col divide-y divide-line">
        {data.items.map((it, i) => {
          const isNew = !('score' in it)
          const v = isNew ? it.since_listing : it.score / 100
          const pos = isNew ? (v ?? 0) >= 0 : true
          return (
            <motion.button
              key={it.symbol}
              initial={{ opacity: 0, x: -8 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: i * 0.05 }}
              onClick={() => onSend(`Forecast ${isNew ? it.name.replace(/ Limited$/i, '') : it.symbol}`)}
              className="flex items-center gap-4 py-3 text-left group"
            >
              <span className="w-6 text-muted text-sm tabular-nums">{i + 1}</span>
              <div className="flex-1 min-w-0">
                <p className="font-medium truncate group-hover:text-brand-700">{it.name}</p>
                <p className="text-[11px] text-muted truncate">
                  {it.symbol} ·{' '}
                  {isNew
                    ? `listed ${it.listed}${it.worst_fall != null ? ` · worst fall ${pct(it.worst_fall, 0)}` : ''}`
                    : `${it.sector} · ${it.why
                        .map((w) => `${w.name.split(' (')[0]} ${w.display}`)
                        .slice(0, 2)
                        .join(' · ')}`}
                </p>
              </div>
              <div className="w-36 hidden sm:block">
                <div className="h-1.5 rounded-full bg-tint overflow-hidden">
                  <motion.div
                    initial={{ width: 0 }}
                    animate={{ width: `${Math.min(100, Math.abs(v ?? 0) * 100)}%` }}
                    transition={{ duration: 0.8, delay: i * 0.05 }}
                    className="h-full rounded-full"
                    style={{ background: pos ? 'linear-gradient(90deg,#22c55e,#14b8a6)' : '#dc2626' }}
                  />
                </div>
              </div>
              <span
                className={`w-16 text-right text-sm font-semibold tabular-nums ${isNew ? (pos ? 'text-green-700' : 'text-red-700') : 'text-ink'}`}
              >
                {isNew ? (v == null ? '—' : `${v >= 0 ? '+' : ''}${pct(v, 0)}`) : `${it.score}`}
              </span>
              <ArrowRight size={14} className="text-muted group-hover:text-ink" />
            </motion.button>
          )
        })}
      </div>
      <p className="text-[12px] text-muted mt-3 leading-relaxed">
        {data.kind === 'new_listings'
          ? 'Return since listing on the right. '
          : 'Pillar score out of 100 on the right. '}
        {data.note}
      </p>
      {data.kind === 'new_listings' && (
        <SourceLink href={data.source} label="Listing dates: NSE official equity list" />
      )}
    </div>
  )
}

function LearnCard({ a, onSend }: { a: LearnAnswer; onSend: (t: string) => void }) {
  return (
    <div className="rounded-3xl bg-tint ring-1 ring-white/[0.07] p-5 flex flex-col gap-4">
      <div>
        <p className="text-[11px] uppercase tracking-[0.2em] text-brand-700/70">Learn</p>
        <h3 className="text-2xl font-semibold tracking-tight mt-1">{a.title}</h3>
        <p className="text-[15px] text-muted mt-2 leading-relaxed">{a.simple}</p>
      </div>
      <div className="grid md:grid-cols-2 gap-3">
        <div className="rounded-2xl bg-brand-500/[0.08] p-4">
          <p className="text-[11px] text-brand-700/70 mb-1">Think of it like</p>
          <p className="text-[14px] text-muted">{a.analogy}</p>
        </div>
        <div className="rounded-2xl bg-teal-600/[0.07] p-4">
          <p className="text-[11px] text-teal-700/70 mb-1">Quick example (made-up numbers)</p>
          <p className="text-[14px] text-muted">{a.example}</p>
        </div>
        <div className="rounded-2xl bg-emerald-500/[0.07] p-4">
          <p className="text-[11px] text-green-800/70 mb-1">Rule of thumb</p>
          <p className="text-[14px] text-muted">{a.rule_of_thumb}</p>
        </div>
        <div className="rounded-2xl bg-amber-500/[0.07] p-4">
          <p className="text-[11px] text-amber-800/70 mb-1">Beginners often get this wrong</p>
          <p className="text-[14px] text-muted">{a.watch_out}</p>
        </div>
      </div>
      {a.try_next?.length > 0 && (
        <div className="flex flex-wrap gap-2">
          {a.try_next.map((s: string) => (
            <button
              key={s}
              onClick={() => onSend(s)}
              className="text-xs px-3.5 py-2 rounded-full bg-tint hover:bg-tint-strong"
            >
              {s}
            </button>
          ))}
        </div>
      )}
    </div>
  )
}

function FeedCard({ card }: { card: Extract<ChatReply, { type: 'feed' }> }) {
  const tierLabel = card.tier === 1 ? 'official source' : card.tier === 2 ? 'news outlet' : 'unverified source'
  return (
    <div className="flex flex-col gap-2">
      <div className="rounded-xl border border-amber-500/40 bg-amber-500/5 px-3 py-2 text-xs">
        <b className="text-amber-700">Feed item</b> · "{card.title}" · {tierLabel} (tier {card.tier}) · passes the
        5-layer guard before any agent sees it
      </div>
      {Object.entries(card.runs).map(([sym, rid]) => (
        <LiveAnalysis key={rid} runId={rid} symbol={sym} compact feedDocId={card.doc_id} />
      ))}
    </div>
  )
}

function PortfolioCard() {
  const nav = useNavigate()
  const [p, setP] = useState<Portfolio | null>(null)
  useEffect(() => {
    api.portfolio(riskLimits(getProfile())).then(setP)
  }, [])
  if (!p) return <p className="text-xs text-sage-500">Risk Manager is optimising (Black-Litterman + CVaR)…</p>
  const w = Object.entries(p.weights)
  const worst = p.stress.filter(isHistorical).sort((a, b) => a.portfolio_return - b.portfolio_return)[0]
  return (
    <div className="rounded-xl border border-line bg-panel/60 p-3 grid sm:grid-cols-[180px_1fr] gap-4 items-center">
      <div className="h-44">
        <ResponsiveContainer>
          <PieChart>
            <Pie
              data={w.map(([n, v]) => ({ n, v }))}
              dataKey="v"
              nameKey="n"
              innerRadius={45}
              outerRadius={75}
              paddingAngle={2}
            >
              {w.map(([k], i) => (
                <Cell key={k} fill={k === 'CASH' ? '#d3dacf' : COLORS[i % COLORS.length]} />
              ))}
            </Pie>
            <Tooltip
              formatter={(v) => pct(Number(v), 1)}
              contentStyle={{ background: '#ffffff', border: '1px solid #e6ebe4' }}
            />
          </PieChart>
        </ResponsiveContainer>
      </div>
      <div className="text-xs flex flex-col gap-1">
        <p className="text-sm font-semibold">
          {inr(1_000_000)} paper portfolio · {p.method}
        </p>
        <p className="text-sage-600">
          {w
            .slice(0, 6)
            .map(([k, v]) => `${k} ${pct(v, 0)}`)
            .join(' · ')}
        </p>
        <p className={p.limit_breaches.length ? 'text-red-600' : 'text-green-700'}>
          {p.limit_breaches.length
            ? p.limit_breaches.join(', ')
            : `✓ within limits: ≤${pct(p.limits.max_position, 0)} per stock, ≤${pct(p.limits.max_sector, 0)} per sector`}
        </p>
        <p>
          Bad day (VaR 95%): <b>{pct(p.metrics.var95_daily, 2)}</b> · worst 2y fall:{' '}
          <b>{pct(p.metrics.max_drawdown_2y, 1)}</b>
        </p>
        {worst && (
          <p>
            Stress test: {worst.label}: portfolio <b className="text-red-600">{pct(worst.portfolio_return, 1)}</b> vs
            NIFTY {pct(worst.nifty_return, 1)}
          </p>
        )}
        <button
          onClick={() => nav('/portfolio')}
          className="self-start mt-1 text-xs px-3 py-1.5 rounded-lg bg-forest text-white font-semibold"
        >
          Open & adjust →
        </button>
      </div>
    </div>
  )
}

const KEY_METRICS = [
  ['rev_cagr', 'Revenue growth / yr'],
  ['pat_cagr', 'Profit growth / yr'],
  ['roe', 'Return on equity'],
  ['op_margin', 'Operating margin'],
  ['piotroski', 'Health score (F-score)'],
  ['debt_equity', 'Debt to equity'],
  ['pe', 'P/E'],
  ['pe_band', 'P/E vs own history'],
  ['mom_12_1', '12-month momentum'],
  ['vol_1y', 'Volatility'],
  ['mdd_1y', 'Worst fall (1y)'],
  ['promoter_holding', 'Promoter holding'],
  ['insider_net', 'Insider net buying'],
  ['analyst_consensus', 'Analyst consensus'],
  ['target_upside', 'Analyst target upside'],
  ['news_sentiment', 'News sentiment'],
  ['rate_sensitivity', 'Reaction to RBI hikes'],
] as const

function CompareCard({ symbols }: { symbols: string[] }) {
  const nav = useNavigate()
  const [rows, setRows] = useState<StockMetrics[] | null>(null)
  const [probs, setProbs] = useState<Record<string, number>>({})
  useEffect(() => {
    Promise.all(symbols.map((s) => api.metrics(s))).then(setRows)
    api
      .forecastAll()
      .then((f) => setProbs(Object.fromEntries(f.forecasts.map((x) => [x.symbol, x.prob_final ?? x.prob_ml ?? 0.5]))))
  }, [symbols])
  if (!rows) return <p className="text-xs text-sage-500">gathering ~80 metrics for each…</p>
  const data = rows[0].pillar_meta.map((p) => ({
    pillar: p.label,
    ...Object.fromEntries(rows.map((r) => [r.symbol, r.pillars[p.id]?.score ?? 0])),
  }))
  const byId = rows.map((r) => Object.fromEntries(r.metrics.map((m) => [m.id, m])))
  const wins = rows.map(() => 0)
  const table = KEY_METRICS.map(([id, label]) => {
    const cells = byId.map((b) => b[id])
    const vals = cells.map((c) => (c && c.value != null ? Number(c.value) : null))
    const better = cells.find((c) => c)?.better
    let best = -1
    if (better && vals.filter((v) => v != null).length >= 2) {
      const cand = vals.map((v, i) => [v, i] as const).filter(([v]) => v != null) as [number, number][]
      best = (better === 'higher' ? cand.sort((a, b) => b[0] - a[0]) : cand.sort((a, b) => a[0] - b[0]))[0][1]
      wins[best]++
    }
    return { id, label, cells, best }
  })
  return (
    <div className="rounded-xl border border-line bg-panel/60 p-3 flex flex-col gap-3">
      <div className="flex flex-wrap justify-around gap-4">
        {rows.map((r, i) => (
          <div key={r.symbol} className="flex flex-col items-center">
            <Compass
              prob={probs[r.symbol] ?? 0.5}
              strength={Object.values(r.pillars).filter((p) => p.score != null).length / 10}
              pillars={pillarScores(r)}
              size={150}
              label={r.symbol}
            />
            <p className="text-[11px] mt-1" style={{ color: COLORS[i] }}>
              {probs[r.symbol] != null ? `${pct(probs[r.symbol])} to beat NIFTY` : ''} · wins {wins[i]} rows
            </p>
          </div>
        ))}
      </div>
      <div className="h-64">
        <ResponsiveContainer>
          <RadarChart data={data} outerRadius="70%">
            <PolarGrid stroke="#e2e8e0" />
            <PolarAngleAxis dataKey="pillar" tick={{ fill: '#166534', fontSize: 10 }} />
            <PolarRadiusAxis domain={[0, 100]} tick={false} axisLine={false} />
            {rows.map((r, i) => (
              <Radar
                key={r.symbol}
                name={r.symbol}
                dataKey={r.symbol}
                stroke={COLORS[i]}
                fill={COLORS[i]}
                fillOpacity={0.18}
                strokeWidth={2}
              />
            ))}
            <Legend />
            <Tooltip contentStyle={{ background: '#ffffff', border: '1px solid #e6ebe4' }} />
          </RadarChart>
        </ResponsiveContainer>
      </div>
      <div className="overflow-x-auto">
        <table className="w-full text-[12px]">
          <thead>
            <tr className="text-sage-500">
              <th className="text-left font-normal py-1">Key number</th>
              {rows.map((r, i) => (
                <th key={r.symbol} className="text-right font-semibold" style={{ color: COLORS[i] }}>
                  {r.symbol}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {table.map((t) => (
              <tr key={t.id} className="border-t border-line/60">
                <td className="py-1 text-sage-700" title={t.cells.find(Boolean)?.why}>
                  {t.label}
                </td>
                {t.cells.map((c, i) => (
                  <td
                    key={i}
                    className={`text-right py-1 ${t.best === i ? 'font-bold text-green-700' : 'text-sage-600'}`}
                  >
                    {t.best === i && '★ '}
                    {c ? (
                      c.source_url ? (
                        <a href={c.source_url} target="_blank" rel="noreferrer" className="hover:underline">
                          {c.display.split(' · ')[0].slice(0, 22)}
                        </a>
                      ) : (
                        c.display.slice(0, 22)
                      )
                    ) : (
                      '—'
                    )}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="flex flex-wrap gap-2">
        {symbols.map((s) => (
          <button
            key={s}
            onClick={() => nav(`/desk/${encodeURIComponent(s)}`)}
            className="text-xs px-3 py-1.5 rounded-lg border border-line hover:border-sage-500"
          >
            {s} full report →
          </button>
        ))}
      </div>
      <p className="text-[10px] text-sage-500">
        ★ = better on that number (direction from research, e.g. lower debt is better). Each value links to its source.
        Stars count evidence, not a recommendation.
      </p>
    </div>
  )
}

function ImpactCard({ node }: { node: string }) {
  const [d, setD] = useState<KgImpact | null>(null)
  useEffect(() => {
    api.kgImpact(node).then(setD)
  }, [node])
  if (!d) return <p className="text-xs text-sage-500">propagating through the knowledge graph…</p>
  return (
    <div className="rounded-xl border border-line bg-panel/60 p-3 flex flex-col gap-1.5">
      {d.impacted.slice(0, 10).map((x) => (
        <div key={x.id} className="flex items-center gap-2 text-xs">
          <span className="w-24 font-semibold">{x.symbol}</span>
          <span className="w-16 text-sage-500">{x.sector}</span>
          <div className="flex-1 h-2 rounded bg-line overflow-hidden">
            <motion.div
              initial={{ width: 0 }}
              animate={{ width: `${Math.min(100, x.reach * 900)}%` }}
              className="h-full"
              style={{ background: (x.direct_sensitivity ?? 0) < 0 ? '#ef4444' : '#22c55e' }}
            />
          </div>
          <span className="w-20 text-right">
            {x.direct_sensitivity != null
              ? `${x.direct_sensitivity > 0 ? '+' : ''}${(x.direct_sensitivity * 100).toFixed(2)}%`
              : '—'}
          </span>
        </div>
      ))}
      <p className="text-[10px] text-sage-500 mt-1">
        Red = historically hurt, green = helped. Measured from real past events (e.g. the 6 RBI hikes of 2022–23),
        spread via personalized PageRank.
      </p>
    </div>
  )
}
