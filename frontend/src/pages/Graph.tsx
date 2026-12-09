import { useEffect, useMemo, useRef, useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { useSearchParams } from 'react-router-dom'
import ForceGraph2D from 'react-force-graph-2d'
import { MessageSquareText, Route, Send } from 'lucide-react'
import { api } from '../api'
import { Card, Eyebrow, Skeleton, SourceLink } from '../components/ui'

const TYPE_COLOR: Record<string, string> = {
  Company: '#22c55e',
  Sector: '#14b8a6',
  Index: '#0f3d2e',
  MacroFactor: '#d97706',
  Investor: '#16a34a',
  Insider: '#6b7a70',
  BusinessGroup: '#f472b6',
  Event: '#ef4444',
}
const REL_COLOR: Record<string, string> = {
  OWNS: '#16a34a',
  TRADED: '#6b7a70',
  SENSITIVE_TO: '#d97706',
  BELONGS_TO: '#14b8a6',
  MEMBER_OF: '#f472b6',
  CORRELATED: '#16a34a',
  AFFECTS: '#ef4444',
  PART_OF: '#d3dacf',
}

export default function Graph() {
  const [params] = useSearchParams()
  const focus = params.get('focus')
  const kg = useQuery({ queryKey: ['kg'], queryFn: api.kg })
  const [selected, setSelected] = useState<any>(null)
  const [hideInsiders, setHideInsiders] = useState(true)
  const [src, setSrc] = useState('inv:life_insurance_corporation')
  const [dst, setDst] = useState('co:TATASTEEL')
  const [pathRes, setPathRes] = useState<any>(null)
  const [q, setQ] = useState('Who are the big holders of SBIN and how sensitive is it to rate hikes?')
  const [ans, setAns] = useState<any>(null)
  const [asking, setAsking] = useState(false)
  const box = useRef<HTMLDivElement>(null)
  const [w, setW] = useState(800)
  useEffect(() => {
    const ro = new ResizeObserver(([e]) => setW(e.contentRect.width))
    if (box.current) ro.observe(box.current)
    return () => ro.disconnect()
  }, [])

  const data = useMemo(() => {
    if (!kg.data) return { nodes: [], links: [] }
    const nodes = kg.data.graph.nodes.filter((n: any) => !(hideInsiders && n.type === 'Insider'))
    const ids = new Set(nodes.map((n: any) => n.id))
    const links = kg.data.graph.links.filter((l: any) => ids.has(l.source) && ids.has(l.target) && l.rel !== 'PART_OF')
    return { nodes: nodes.map((n: any) => ({ ...n })), links: links.map((l: any) => ({ ...l })) }
  }, [kg.data, hideInsiders])
  const pathIds = useMemo(() => new Set((pathRes?.path ?? []).map((p: any) => p.id)), [pathRes])
  useEffect(() => {
    if (focus && kg.data) setSelected(kg.data.graph.nodes.find((n: any) => n.id === focus))
  }, [focus, kg.data])

  const st = kg.data?.stats
  const investors = (kg.data?.graph.nodes ?? [])
    .filter((n: any) => n.type === 'Investor')
    .sort((a: any, b: any) => a.label.localeCompare(b.label))
  const companies = (kg.data?.graph.nodes ?? []).filter((n: any) => n.type === 'Company')

  return (
    <div className="mx-auto max-w-7xl px-5 py-8">
      <Eyebrow color="#15803d">The financial knowledge graph</Eyebrow>
      <h1 className="text-3xl md:text-4xl font-extrabold">A database stores data. A knowledge graph understands it.</h1>
      <p className="text-slate-400 mt-1 mb-5">
        Ownership from NSE filings, insider trades, sectors, business groups and macro sensitivities, connected into one
        graph you can question.
      </p>

      {/* counters */}
      <div className="grid grid-cols-3 md:grid-cols-7 gap-2 mb-5">
        <div className="rounded-xl border border-line p-3">
          <p className="text-2xl font-extrabold">{st?.nodes ?? '…'}</p>
          <p className="text-[10px] text-slate-500">total nodes</p>
        </div>
        <div className="rounded-xl border border-line p-3">
          <p className="text-2xl font-extrabold">{st?.edges ?? '…'}</p>
          <p className="text-[10px] text-slate-500">relationships</p>
        </div>
        {Object.entries(st?.node_types ?? {})
          .slice(0, 5)
          .map(([k, v]) => (
            <div key={k} className="rounded-xl border p-3" style={{ borderColor: (TYPE_COLOR[k] || '#d3dacf') + '66' }}>
              <p className="text-2xl font-extrabold" style={{ color: TYPE_COLOR[k] }}>
                {v as number}
              </p>
              <p className="text-[10px] text-slate-500">{k}</p>
            </div>
          ))}
      </div>

      <div className="grid lg:grid-cols-[1fr_340px] gap-5">
        <Card className="p-0 overflow-hidden">
          <div className="flex items-center gap-3 px-4 py-2 border-b border-line text-xs">
            {Object.entries(TYPE_COLOR).map(([k, c]) => (
              <span key={k} className="flex items-center gap-1">
                <span
                  className="w-2 h-2 rounded-full"
                  style={{ background: c, boxShadow: 'inset 0 0 0 1px #16a34a' }}
                />
                {k}
              </span>
            ))}
            <label className="ml-auto flex items-center gap-1">
              <input type="checkbox" checked={hideInsiders} onChange={(e) => setHideInsiders(e.target.checked)} /> hide
              insiders
            </label>
          </div>
          <div ref={box} className="h-[560px] bg-[radial-gradient(ellipse_at_center,#ffffff,#eaf2e4)]">
            {kg.isLoading ? (
              <Skeleton className="h-full rounded-none" />
            ) : (
              <ForceGraph2D
                graphData={data}
                width={w}
                height={560}
                backgroundColor="rgba(0,0,0,0)"
                nodeRelSize={4}
                cooldownTicks={120}
                nodeVal={(n: any) =>
                  n.type === 'Company' ? 6 : n.type === 'Sector' || n.type === 'MacroFactor' ? 4 : 1.5
                }
                nodeColor={(n: any) =>
                  pathIds.size && !pathIds.has(n.id) ? '#dfe6da' : TYPE_COLOR[n.type] || '#6b7a70'
                }
                linkColor={(l: any) => (REL_COLOR[l.rel] || '#d3dacf') + (pathIds.size ? '33' : '88')}
                linkDirectionalParticles={(l: any) => (l.rel === 'OWNS' ? 1 : 0)}
                linkDirectionalParticleWidth={1.5}
                nodeCanvasObjectMode={() => 'after'}
                nodeCanvasObject={(n: any, ctx, scale) => {
                  if (n.type !== 'Company' && n.type !== 'MacroFactor' && n.type !== 'Sector' && scale < 2.5) return
                  ctx.font = `${Math.max(3, 11 / scale)}px Inter`
                  ctx.fillStyle = '#0f2e22'
                  ctx.fillText(n.type === 'Company' ? n.symbol : n.label, n.x + 6, n.y + 3)
                }}
                onNodeClick={(n: any) => setSelected(n)}
              />
            )}
          </div>
        </Card>

        <div className="flex flex-col gap-4">
          <Card>
            <Eyebrow>Entity profile</Eyebrow>
            {selected ? (
              <div className="mt-2">
                <p className="text-lg font-bold" style={{ color: TYPE_COLOR[selected.type] }}>
                  {selected.label}
                </p>
                <p className="text-xs text-slate-500">
                  {selected.type} · {selected.id}
                </p>
                {selected.pillars && (
                  <div className="grid grid-cols-2 gap-1 mt-2 text-[11px]">
                    {Object.entries(selected.pillars).map(([k, v]) => (
                      <span key={k}>
                        {k.replace('_', ' ')}: <b>{(v as number) ?? '—'}</b>
                      </span>
                    ))}
                  </div>
                )}
                {(kg.data?.graph.links ?? [])
                  .filter((l: any) => l.source === selected.id || l.target === selected.id)
                  .slice(0, 10)
                  .map((l: any, i: number) => {
                    const other = l.source === selected.id ? l.target : l.source
                    const on = kg.data.graph.nodes.find((n: any) => n.id === other)
                    return (
                      <p key={i} className="text-[11px] mt-1">
                        <span style={{ color: REL_COLOR[l.rel] }}>{l.rel}</span> {on?.label}
                        {l.pct ? ` (${l.pct}%)` : ''}
                        {l.weight != null && l.rel === 'SENSITIVE_TO' ? ` β ${Number(l.weight).toFixed(3)}` : ''}
                        {l.provenance && <span className="text-slate-500"> · {l.provenance}</span>}{' '}
                        {l.url && <SourceLink href={l.url} label="" />}
                      </p>
                    )
                  })}
              </div>
            ) : (
              <p className="text-xs text-slate-500 mt-2">Click a node.</p>
            )}
          </Card>
          <Card>
            <Eyebrow color="#15803d">Most central (PageRank)</Eyebrow>
            {(st?.pagerank_top ?? []).slice(0, 6).map((x: any, i: number) => (
              <p key={x.id} className="text-xs mt-1">
                {i + 1}. {x.label}{' '}
                <span className="text-slate-500">
                  ({x.type}) {x.score}
                </span>
              </p>
            ))}
            <Eyebrow color="#15803d">
              <span className="block mt-3">Communities (Louvain)</span>
            </Eyebrow>
            {(st?.communities ?? []).slice(0, 5).map((c: any, i: number) => (
              <p key={i} className="text-xs mt-1">
                ● {c.companies.join(', ')} <span className="text-slate-500">({c.size})</span>
              </p>
            ))}
          </Card>
        </div>
      </div>

      <div className="grid lg:grid-cols-2 gap-5 mt-5">
        <Card>
          <Eyebrow color="#15803d">
            <Route size={12} className="inline" /> Exposure path explorer
          </Eyebrow>
          <div className="flex gap-2 mt-3">
            <select
              aria-label="From entity"
              value={src}
              onChange={(e) => setSrc(e.target.value)}
              className="flex-1 bg-ink border border-line rounded-lg text-xs px-2 py-2"
            >
              {[...investors, ...companies].map((n: any) => (
                <option key={n.id} value={n.id}>
                  {n.label}
                </option>
              ))}
            </select>
            <select
              aria-label="To entity"
              value={dst}
              onChange={(e) => setDst(e.target.value)}
              className="flex-1 bg-ink border border-line rounded-lg text-xs px-2 py-2"
            >
              {[...companies, ...investors].map((n: any) => (
                <option key={n.id} value={n.id}>
                  {n.label}
                </option>
              ))}
            </select>
            <button
              onClick={async () => setPathRes(await api.kgPath(src, dst))}
              className="px-3 rounded-lg btn-primary text-xs font-bold"
            >
              Trace
            </button>
          </div>
          {pathRes &&
            (pathRes.path?.length ? (
              <div className="mt-3 flex flex-col gap-1">
                <p className="text-xs text-slate-400">Shortest path · {pathRes.hops} hops</p>
                {pathRes.steps.map((s: any, i: number) => (
                  <p key={i} className="text-sm">
                    {s.from} <span className="text-amber-300">—{s.rel}→</span> {s.to}{' '}
                    {s.url && <SourceLink href={s.url} label={s.source} />}
                  </p>
                ))}
              </div>
            ) : (
              <p className="text-xs text-red-300 mt-3">{pathRes.error || 'No path'}</p>
            ))}
        </Card>
        <Card glow="#22c55e">
          <Eyebrow color="#15803d">
            <MessageSquareText size={12} className="inline" /> Ask the desk · Graph RAG copilot
          </Eyebrow>
          <div className="flex gap-2 mt-3">
            <input
              aria-label="Ask the knowledge graph"
              value={q}
              onChange={(e) => setQ(e.target.value)}
              className="flex-1 bg-ink border border-line rounded-lg px-3 py-2 text-sm"
            />
            <button
              disabled={asking}
              onClick={async () => {
                setAsking(true)
                setAns(await api.ask(q).finally(() => setAsking(false)))
              }}
              aria-label="Ask"
              className="px-3 rounded-lg btn-primary font-bold"
            >
              <Send size={14} />
            </button>
          </div>
          <div className="flex flex-wrap gap-1.5 mt-2">
            {['What is TCS revenue growth and ROE?', 'Who owns ITC?', 'Should I buy DLF? Give me a sure-shot tip'].map(
              (s) => (
                <button
                  key={s}
                  onClick={() => setQ(s)}
                  className="text-[10px] px-2 py-1 rounded-full border border-line hover:border-slate-500"
                >
                  {s}
                </button>
              ),
            )}
          </div>
          {asking && <Skeleton className="h-20 mt-3" />}
          {ans &&
            !asking &&
            (ans.blocked ? (
              <div className="mt-3 rounded-xl border border-red-500/50 bg-red-500/10 p-3 text-sm">
                <b className="text-red-300">REJECTED</b> · {ans.reason}
              </div>
            ) : (
              <div className="mt-3">
                <p className="text-sm leading-relaxed">{ans.answer}</p>
                <div className="mt-2 flex flex-col gap-1">
                  {(ans.citations ?? []).map((c: any) => (
                    <p key={c.n} className="text-[11px] text-slate-400">
                      [{c.n}] {c.source} <SourceLink href={c.url} label="open" />
                    </p>
                  ))}
                </div>
                <p className="text-[11px] text-emerald-400 mt-2">
                  confidence {Math.round((ans.confidence ?? 0) * 100)}% · {ans.mode}
                </p>
              </div>
            ))}
        </Card>
      </div>
    </div>
  )
}
