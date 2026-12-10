import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import ForceGraph2D, { type ForceGraphMethods, type LinkObject, type NodeObject } from 'react-force-graph-2d'
import { forceCollide, forceX, forceY } from 'd3-force'
import { Maximize2 } from 'lucide-react'
import { fetchLogoUrl } from './CompanyLogo'
import type { KgLink, KgNode } from '../types'

/** Relationship layers: label, colour, and whether they are shown by default. */
export const RELATIONS: Record<string, { label: string; color: string; on: boolean }> = {
  OWNS: { label: 'Ownership (5%+ holders)', color: '#16a34a', on: true },
  BELONGS_TO: { label: 'Sector', color: '#0d9488', on: true },
  MEMBER_OF: { label: 'Business group', color: '#db2777', on: true },
  CORRELATED: { label: 'Move together (ρ ≥ 0.55)', color: '#7c3aed', on: true },
  AFFECTS: { label: 'Live feed events', color: '#dc2626', on: true },
  SENSITIVE_TO: { label: 'Macro sensitivity', color: '#d97706', on: false },
  TRADED: { label: 'Insider trades', color: '#64748b', on: false },
}
const INSTITUTION =
  /(insurance|mutual|fund|government|gic|vanguard|blackrock|norges|trust|capital|bank|life|investment|securities)/i
const R = 420 // radius of the company ring (graph units)
const CARD_W = 52
const CARD_H = 30

type N = KgNode & {
  x?: number
  y?: number
  fx?: number
  fy?: number
  tx?: number
  ty?: number
  nCo?: number
  hidden?: number
}
type L = Omit<KgLink, 'source' | 'target'> & { source: string | N; target: string | N }
const id = (v: string | N) => (typeof v === 'string' ? v : v.id)
const polar = (r: number, a: number) => ({ x: r * Math.cos(a), y: r * Math.sin(a) })

function roundRect(ctx: CanvasRenderingContext2D, x: number, y: number, w: number, h: number, r: number) {
  ctx.beginPath()
  ctx.moveTo(x + r, y)
  ctx.arcTo(x + w, y, x + w, y + h, r)
  ctx.arcTo(x + w, y + h, x, y + h, r)
  ctx.arcTo(x, y + h, x, y, r)
  ctx.arcTo(x, y, x + w, y, r)
  ctx.closePath()
}

function text(
  ctx: CanvasRenderingContext2D,
  s: string,
  x: number,
  y: number,
  size: number,
  color: string,
  weight = 600,
) {
  ctx.font = `${weight} ${size}px Inter, system-ui, sans-serif`
  ctx.textAlign = 'center'
  ctx.textBaseline = 'middle'
  ctx.lineWidth = size * 0.5
  ctx.strokeStyle = 'rgba(248,251,246,0.95)' // halo keeps labels legible over edges
  ctx.strokeText(s, x, y)
  ctx.fillStyle = color
  ctx.fillText(s, x, y)
}

export default function KnowledgeGraphView({
  nodes,
  links,
  selectedId,
  pathIds,
  onSelect,
  height = 600,
}: {
  nodes: KgNode[]
  links: KgLink[]
  selectedId?: string | null
  pathIds?: Set<string>
  onSelect: (n: KgNode) => void
  height?: number
}) {
  const fg = useRef<ForceGraphMethods<NodeObject<N>, LinkObject<N, L>> | undefined>(undefined)
  const box = useRef<HTMLDivElement>(null)
  const [w, setW] = useState(800)
  const [layers, setLayers] = useState(() => Object.fromEntries(Object.entries(RELATIONS).map(([k, v]) => [k, v.on])))
  const [hover, setHover] = useState<string | null>(null)
  const [, repaint] = useState(0)
  const logos = useRef(new Map<string, HTMLImageElement | null>())

  useEffect(() => {
    const ro = new ResizeObserver(([e]) => setW(e.contentRect.width))
    if (box.current) ro.observe(box.current)
    return () => ro.disconnect()
  }, [])

  const byId = useMemo(() => new Map(nodes.map((n) => [n.id, n])), [nodes])
  const expanded = selectedId && byId.get(selectedId)?.type === 'Company' ? selectedId : null

  /** Deterministic sector-wheel layout + aggregation of single-company holders. */
  const data = useMemo(() => {
    const companies = nodes.filter((n) => n.type === 'Company')
    const sectorOf = new Map<string, string>() // company -> sector node id
    links.forEach((l) => {
      if (l.rel === 'BELONGS_TO') sectorOf.set(l.source, l.target)
    })
    const sectors = [...new Set(companies.map((c) => sectorOf.get(c.id) ?? 'sector:Other'))].sort(
      (a, b) =>
        companies.filter((c) => sectorOf.get(c.id) === b).length -
        companies.filter((c) => sectorOf.get(c.id) === a).length,
    )
    // angular slots: one per company, plus a gap between sectors
    const GAP = 1.1
    const slots = companies.length + GAP * sectors.length
    const step = (2 * Math.PI) / slots
    const pos = new Map<string, { x: number; y: number; a: number }>()
    let cursor = -Math.PI / 2
    const out: N[] = []
    for (const s of sectors) {
      const members = companies.filter((c) => (sectorOf.get(c.id) ?? 'sector:Other') === s)
      const start = cursor
      members.forEach((c, i) => {
        const a = start + step * (i + 0.5)
        const p = polar(R, a)
        pos.set(c.id, { ...p, a })
      })
      const mid = start + (step * members.length) / 2
      const sn = byId.get(s)
      if (sn) {
        const p = polar(R - 92, mid)
        out.push({ ...sn, fx: p.x, fy: p.y })
        pos.set(s, { ...p, a: mid })
      }
      cursor += step * (members.length + GAP)
    }

    // ownership: shared holders inside the ring, single holders folded into the company badge
    const ownedBy = new Map<string, Set<string>>() // investor -> companies
    links.forEach((l) => {
      if (l.rel === 'OWNS') {
        if (!ownedBy.has(l.source)) ownedBy.set(l.source, new Set())
        ownedBy.get(l.source)!.add(l.target)
      }
    })
    const traders = new Map<string, string>() // insider -> company
    links.forEach((l) => {
      if (l.rel === 'TRADED') traders.set(l.source, l.target)
    })
    const hiddenCount = new Map<string, number>()
    const visible = new Set<string>()

    for (const c of companies) out.push({ ...c, fx: pos.get(c.id)!.x, fy: pos.get(c.id)!.y })

    if (layers.OWNS) {
      for (const [inv, cos] of ownedBy) {
        const n = byId.get(inv)
        if (!n) continue
        const angles = [...cos].map((c) => pos.get(c)?.a).filter((a): a is number => a !== undefined)
        if (!angles.length) continue
        if (cos.size >= 2) {
          const vx = angles.reduce((s, a) => s + Math.cos(a), 0) / angles.length
          const vy = angles.reduce((s, a) => s + Math.sin(a), 0) / angles.length
          const len = Math.hypot(vx, vy)
          const t = polar(R * (0.25 + 0.45 * len), Math.atan2(vy, vx))
          out.push({ ...n, tx: t.x, ty: t.y, x: t.x, y: t.y, nCo: cos.size })
          visible.add(inv)
        } else {
          const c = [...cos][0]
          if (c === expanded) visible.add(inv)
          else hiddenCount.set(c, (hiddenCount.get(c) ?? 0) + 1)
        }
      }
    }
    if (layers.TRADED) {
      for (const [ins, c] of traders) {
        if (c === expanded) visible.add(ins)
        else hiddenCount.set(c, (hiddenCount.get(c) ?? 0) + 1)
      }
    }
    // fan out the expanded company's own holders/insiders around it, outside the ring
    if (expanded) {
      const own = [...visible].filter((v) => !out.some((o) => o.id === v))
      const a0 = pos.get(expanded)!.a
      own.forEach((v, i) => {
        const n = byId.get(v)
        if (!n) return
        const spread = Math.min(0.9, 0.09 * own.length)
        const a = a0 - spread / 2 + (spread * (i + 0.5)) / Math.max(1, own.length)
        const t = polar(R + 70 + (i % 2) * 34, a)
        out.push({ ...n, tx: t.x, ty: t.y, x: t.x, y: t.y })
      })
    }
    // business groups just outside their members; macro factors at the hub; events by their company
    if (layers.MEMBER_OF) {
      const groups = new Map<string, string[]>()
      links.forEach((l) => {
        if (l.rel === 'MEMBER_OF') {
          if (!groups.has(l.target)) groups.set(l.target, [])
          groups.get(l.target)!.push(l.source)
        }
      })
      for (const [g, members] of groups) {
        const n = byId.get(g)
        if (!n) continue
        const as = members.map((m) => pos.get(m)?.a).filter((a): a is number => a !== undefined)
        if (!as.length) continue
        const a = Math.atan2(
          as.reduce((s, x) => s + Math.sin(x), 0),
          as.reduce((s, x) => s + Math.cos(x), 0),
        )
        const p = polar(R + 95, a)
        out.push({ ...n, fx: p.x, fy: p.y })
      }
    }
    const macros = nodes.filter((n) => n.type === 'MacroFactor')
    if (layers.SENSITIVE_TO)
      macros.forEach((m, i) => {
        const p = polar(70, (i / macros.length) * 2 * Math.PI - Math.PI / 4)
        out.push({ ...m, fx: p.x, fy: p.y })
      })
    if (layers.AFFECTS) {
      let k = 0
      links.forEach((l) => {
        if (l.rel !== 'AFFECTS' || out.some((o) => o.id === l.source)) return
        const n = byId.get(l.source)
        const p = pos.get(l.target)
        if (!n || !p) return
        const q = polar(R + 60 + (k++ % 2) * 26, p.a + 0.05)
        out.push({ ...n, fx: q.x, fy: q.y })
      })
    }

    const ids = new Set(out.map((n) => n.id))
    const ls = links.filter((l) => layers[l.rel] && l.rel !== 'PART_OF' && ids.has(l.source) && ids.has(l.target))
    for (const n of out) if (n.type === 'Company') n.hidden = hiddenCount.get(n.id) ?? 0
    return { nodes: out, links: ls.map((l) => ({ ...l })) as L[] }
  }, [nodes, links, layers, byId, expanded])

  const neighbours = useMemo(() => {
    const m = new Map<string, Set<string>>()
    data.links.forEach((l) => {
      const a = id(l.source),
        b = id(l.target)
      if (!m.has(a)) m.set(a, new Set())
      if (!m.has(b)) m.set(b, new Set())
      m.get(a)!.add(b)
      m.get(b)!.add(a)
    })
    return m
  }, [data])

  // company logos (shared loader), repaint when they arrive
  useEffect(() => {
    data.nodes
      .filter((n) => n.type === 'Company' && n.symbol && !logos.current.has(n.symbol))
      .forEach((n) => {
        logos.current.set(n.symbol!, null)
        fetchLogoUrl(n.symbol!).then((u) => {
          if (!u) return
          const img = new Image()
          img.onload = () => {
            logos.current.set(n.symbol!, img)
            repaint((x) => x + 1)
          }
          img.src = u
        })
      })
  }, [data])

  // only free nodes (investors) move: pulled to their target, never overlapping
  useEffect(() => {
    const g = fg.current
    if (!g) return
    g.d3Force('charge')?.strength(-18)
    g.d3Force('link')?.strength(0)
    g.d3Force(
      'x',
      forceX((n: N) => n.tx ?? n.fx ?? 0).strength((n: N) => (n.tx !== undefined ? 0.35 : 0)),
    )
    g.d3Force(
      'y',
      forceY((n: N) => n.ty ?? n.fy ?? 0).strength((n: N) => (n.tx !== undefined ? 0.35 : 0)),
    )
    g.d3Force(
      'collide',
      forceCollide((n: N) =>
        n.type === 'Company' ? 34 : n.type === 'Investor' ? 9 + Math.min(10, (n.nCo ?? 1) * 1.5) : 14,
      ).strength(1),
    )
    g.d3ReheatSimulation()
    const t = setTimeout(() => g.zoomToFit(700, 40), 450)
    return () => clearTimeout(t)
  }, [data])

  const focus = hover ?? selectedId ?? null
  const lit = useCallback(
    (nid: string) => {
      if (pathIds && pathIds.size) return pathIds.has(nid)
      if (!focus) return true
      return nid === focus || (neighbours.get(focus)?.has(nid) ?? false)
    },
    [focus, neighbours, pathIds],
  )

  const draw = useCallback(
    (n: N, ctx: CanvasRenderingContext2D, scale: number) => {
      const x = n.x ?? 0,
        y = n.y ?? 0
      ctx.globalAlpha = lit(n.id) ? 1 : 0.1
      if (n.type === 'Company') {
        const sel = n.id === selectedId
        ctx.shadowColor = 'rgba(15,46,34,0.18)'
        ctx.shadowBlur = 12
        ctx.shadowOffsetY = 3
        roundRect(ctx, x - CARD_W / 2, y - CARD_H / 2, CARD_W, CARD_H, 8)
        ctx.fillStyle = '#fff'
        ctx.fill()
        ctx.shadowBlur = 0
        ctx.shadowOffsetY = 0
        ctx.lineWidth = sel ? 2.5 : 1
        ctx.strokeStyle = sel ? '#f59e0b' : '#cfe0c8'
        ctx.stroke()
        const img = n.symbol ? logos.current.get(n.symbol) : null
        if (img) {
          const ratio = img.naturalWidth / Math.max(1, img.naturalHeight)
          const bw = CARD_W - 10,
            bh = CARD_H - 8
          const [dw, dh] = ratio >= bw / bh ? [bw, bw / ratio] : [bh * ratio, bh]
          ctx.drawImage(img, x - dw / 2, y - dh / 2, dw, dh)
        } else {
          text(ctx, n.symbol || n.label, x, y, 9, '#15803d', 800)
        }
        text(ctx, n.symbol || n.label, x, y + CARD_H / 2 + 8, 8.5, '#0f2e22', 750)
        if (n.hidden) {
          const bx = x + CARD_W / 2 - 2,
            by = y - CARD_H / 2 + 1
          ctx.beginPath()
          ctx.arc(bx, by, 7, 0, 2 * Math.PI)
          ctx.fillStyle = '#0f5c32'
          ctx.fill()
          ctx.font = '700 6.5px Inter, sans-serif'
          ctx.fillStyle = '#fff'
          ctx.textAlign = 'center'
          ctx.textBaseline = 'middle'
          ctx.fillText(`+${n.hidden}`, bx, by + 0.3)
        }
      } else if (n.type === 'Sector') {
        ctx.font = '700 8.5px Inter, system-ui, sans-serif'
        const tw = ctx.measureText(n.label).width + 16
        roundRect(ctx, x - tw / 2, y - 8, tw, 16, 8)
        ctx.fillStyle = '#0d9488'
        ctx.fill()
        ctx.fillStyle = '#fff'
        ctx.textAlign = 'center'
        ctx.textBaseline = 'middle'
        ctx.fillText(n.label.toUpperCase(), x, y + 0.5)
      } else if (n.type === 'MacroFactor') {
        const r = 10
        ctx.beginPath()
        ctx.moveTo(x, y - r)
        ctx.lineTo(x + r, y)
        ctx.lineTo(x, y + r)
        ctx.lineTo(x - r, y)
        ctx.closePath()
        ctx.fillStyle = '#f59e0b'
        ctx.fill()
        ctx.strokeStyle = '#fff'
        ctx.lineWidth = 1.5
        ctx.stroke()
        text(ctx, n.label, x, y + 17, 8, '#92400e', 700)
      } else if (n.type === 'BusinessGroup') {
        ctx.font = '700 8px Inter, system-ui, sans-serif'
        const tw = ctx.measureText(n.label).width + 14
        roundRect(ctx, x - tw / 2, y - 8, tw, 16, 4)
        ctx.fillStyle = '#fdf2f8'
        ctx.fill()
        ctx.strokeStyle = '#db2777'
        ctx.lineWidth = 1.2
        ctx.stroke()
        ctx.fillStyle = '#9d174d'
        ctx.textAlign = 'center'
        ctx.textBaseline = 'middle'
        ctx.fillText(n.label, x, y + 0.5)
      } else if (n.type === 'Event') {
        const r = 8
        ctx.beginPath()
        ctx.moveTo(x, y - r)
        ctx.lineTo(x + r, y + r * 0.8)
        ctx.lineTo(x - r, y + r * 0.8)
        ctx.closePath()
        ctx.fillStyle = '#dc2626'
        ctx.fill()
      } else {
        const shared = (n.nCo ?? 1) >= 2
        const r = n.type === 'Insider' ? 3.5 : shared ? 5 + Math.min(7, (n.nCo ?? 2) * 0.9) : 4.5
        ctx.beginPath()
        ctx.arc(x, y, r, 0, 2 * Math.PI)
        ctx.fillStyle =
          n.type === 'Insider' ? '#94a3b8' : n.promoter ? '#065f46' : INSTITUTION.test(n.label) ? '#16a34a' : '#64748b'
        ctx.fill()
        ctx.strokeStyle = '#fff'
        ctx.lineWidth = 1.5
        ctx.stroke()
        if (shared) text(ctx, String(n.nCo), x, y + 0.3, Math.max(6, r * 0.9), '#fff', 800)
        const near = focus && (n.id === focus || neighbours.get(focus)?.has(n.id))
        if ((shared && (n.nCo ?? 0) >= 3) || near || scale > 2.2) {
          const s = n.label.length > 28 ? n.label.slice(0, 26) + '…' : n.label
          text(ctx, s, x, y + r + 7, 7, '#1f3b2c', 650)
        }
      }
      ctx.globalAlpha = 1
    },
    [lit, selectedId, focus, neighbours],
  )

  const linkLit = (l: L) => {
    const a = id(l.source),
      b = id(l.target)
    if (pathIds && pathIds.size) return pathIds.has(a) && pathIds.has(b)
    if (!focus) return null
    return a === focus || b === focus
  }

  return (
    <div className="relative">
      <div className="flex flex-wrap items-center gap-1.5 px-4 py-2.5 border-b border-line bg-white/70">
        {Object.entries(RELATIONS).map(([k, v]) => (
          <button
            key={k}
            onClick={() => setLayers((s) => ({ ...s, [k]: !s[k] }))}
            className={`flex items-center gap-1.5 text-[11px] px-2.5 py-1 rounded-full border transition ${layers[k] ? 'bg-white border-line shadow-sm text-sage-900' : 'border-transparent text-sage-400'}`}
          >
            <span className="w-3 h-[3px] rounded-full" style={{ background: v.color, opacity: layers[k] ? 1 : 0.3 }} />
            {v.label}
          </button>
        ))}
        <button
          onClick={() => fg.current?.zoomToFit(500, 40)}
          className="ml-auto flex items-center gap-1 text-[11px] px-2.5 py-1 rounded-full border border-line bg-white hover:shadow-sm"
          aria-label="Fit graph to view"
        >
          <Maximize2 size={12} /> Fit
        </button>
      </div>

      <div
        ref={box}
        style={{ height }}
        className="bg-[radial-gradient(circle,#dde7d8_1px,transparent_1px)] [background-size:20px_20px] bg-[#f8fbf6]"
      >
        <ForceGraph2D
          ref={fg}
          graphData={data}
          width={w}
          height={height}
          backgroundColor="rgba(0,0,0,0)"
          nodeRelSize={1}
          nodeLabel={(n: N) =>
            `${n.label}${n.sector ? ` · ${n.sector}` : ''}${n.nCo && n.nCo >= 2 ? ` · holds stakes in ${n.nCo} of these companies` : ''}${n.hidden ? ` · +${n.hidden} more holders (click to show)` : ''}`
          }
          nodeCanvasObjectMode={() => 'replace'}
          nodeCanvasObject={draw}
          nodePointerAreaPaint={(n: N, color: string, ctx: CanvasRenderingContext2D) => {
            ctx.fillStyle = color
            if (n.type === 'Company') {
              roundRect(ctx, (n.x ?? 0) - CARD_W / 2, (n.y ?? 0) - CARD_H / 2, CARD_W, CARD_H, 8)
              ctx.fill()
            } else {
              ctx.beginPath()
              ctx.arc(n.x ?? 0, n.y ?? 0, 10, 0, 2 * Math.PI)
              ctx.fill()
            }
          }}
          linkColor={(l: L) => {
            const c = RELATIONS[l.rel]?.color ?? '#cbd5e1'
            const s = linkLit(l)
            return c + (s === null ? (l.rel === 'OWNS' ? '40' : '66') : s ? 'ee' : '08')
          }}
          linkWidth={(l: L) => (linkLit(l) ? 2.2 : l.rel === 'OWNS' ? 0.7 : 1)}
          linkCurvature={(l: L) => (l.rel === 'CORRELATED' ? 0.35 : l.rel === 'SENSITIVE_TO' ? 0.12 : 0)}
          linkLineDash={(l: L) => (l.rel === 'CORRELATED' ? [4, 3] : null)}
          linkDirectionalParticles={(l: L) => (linkLit(l) && l.rel === 'OWNS' ? 2 : 0)}
          linkDirectionalParticleWidth={2.2}
          linkDirectionalParticleColor={() => '#16a34a'}
          cooldownTicks={120}
          d3VelocityDecay={0.35}
          enableNodeDrag={false}
          onNodeHover={(n: N | null) => {
            setHover(n?.id ?? null)
            if (box.current) box.current.style.cursor = n ? 'pointer' : 'grab'
          }}
          onNodeClick={(n: N) => {
            onSelect(n)
            fg.current?.centerAt(n.x, n.y, 600)
            fg.current?.zoom(Math.max(1.8, fg.current?.zoom() ?? 1), 600)
          }}
          onBackgroundClick={() => setHover(null)}
        />
      </div>

      <div className="absolute bottom-3 left-3 rounded-xl bg-white/90 backdrop-blur ring-1 ring-black/5 shadow-sm px-3 py-2 text-[10.5px] text-sage-700 flex flex-col gap-1 pointer-events-none max-w-[290px]">
        <span className="flex items-center gap-2">
          <span className="w-5 h-3 rounded bg-white ring-1 ring-[#cfe0c8]" />
          Company (real logo) · <b className="text-green-800">+N</b> hidden holders
        </span>
        <span className="flex items-center gap-2">
          <span className="w-5 h-2.5 rounded-full bg-teal-600" />
          Sector · <span className="w-4 h-2.5 rounded-sm ring-1 ring-pink-600 bg-pink-50" />
          Business group
        </span>
        <span className="flex items-center gap-2">
          <span className="w-3 h-3 rounded-full bg-green-600 text-white text-[7px] font-bold flex items-center justify-center">
            3
          </span>
          Shared holder (number = companies held)
        </span>
        <span className="flex items-center gap-2">
          <span className="w-4 border-t-2 border-dashed border-violet-600" />
          Prices move together
        </span>
        <span className="text-sage-500">Hover to focus · click a company to fan out its holders</span>
      </div>
    </div>
  )
}
