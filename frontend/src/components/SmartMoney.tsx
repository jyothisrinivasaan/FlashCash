import { useQuery } from '@tanstack/react-query'
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { api, inr } from '../api'
import { Skeleton, SourceLink } from './ui'

export default function SmartMoney({ symbol }: { symbol: string }) {
  const q = useQuery({ queryKey: ['sm', symbol], queryFn: () => api.smartMoney(symbol) })
  if (q.isLoading) return <Skeleton className="h-64" />
  if (q.isError || !q.data) return <p className="text-sm text-slate-500">Smart-money data unavailable right now.</p>
  const d = q.data
  const shp = Array.isArray(d.shareholding) ? [...d.shareholding].reverse().slice(-24) : []
  const sast = Array.isArray(d.sast) ? d.sast.slice(0, 8) : []
  const pit = Array.isArray(d.insider_trades) ? d.insider_trades.slice(0, 10) : []
  return (
    <div className="grid lg:grid-cols-2 gap-5">
      <div className="rounded-xl border border-line bg-ink/60 p-4">
        <p className="text-sm font-semibold">Who owns it · promoter vs public (%)</p>
        <div className="h-52 mt-2">
          <ResponsiveContainer>
            <AreaChart data={shp} stackOffset="expand">
              <CartesianGrid stroke="#e2e8e0" vertical={false} />
              <XAxis dataKey="date" tick={{ fill: '#6b7a70', fontSize: 10 }} minTickGap={40} />
              <YAxis tickFormatter={(v) => `${Math.round(v * 100)}%`} tick={{ fill: '#6b7a70', fontSize: 10 }} />
              <Tooltip contentStyle={{ background: '#ffffff', border: '1px solid #e6ebe4' }} />
              <Area
                type="monotone"
                dataKey="promoter"
                stackId="1"
                stroke="#16a34a"
                fill="#16a34a"
                fillOpacity={0.6}
                name="Promoter %"
              />
              <Area
                type="monotone"
                dataKey="public"
                stackId="1"
                stroke="#0ea5e9"
                fill="#0ea5e9"
                fillOpacity={0.3}
                name="Public %"
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
        <SourceLink href={d.links?.shareholding} label="NSE shareholding pattern (official)" />
      </div>
      <div className="rounded-xl border border-line bg-ink/60 p-4">
        <p className="text-sm font-semibold">Big holders crossing 5% (SAST disclosures)</p>
        <div className="mt-2 flex flex-col gap-1.5 max-h-52 overflow-auto">
          {sast.length === 0 && <p className="text-xs text-slate-500">No recent disclosures.</p>}
          {sast.map((s: any, i: number) => (
            <a
              key={i}
              href={s.attachment || d.links?.sast}
              target="_blank"
              rel="noreferrer"
              className="flex items-center gap-3 text-xs hover:bg-line/40 rounded px-1.5 py-1"
            >
              <span
                className={`px-1.5 py-0.5 rounded text-[10px] font-bold ${(s.type || '').startsWith('Acq') ? 'bg-emerald-500/20 text-emerald-300' : 'bg-red-500/20 text-red-300'}`}
              >
                {(s.type || '').slice(0, 4).toUpperCase()}
              </span>
              <span className="flex-1 text-slate-200 truncate">{s.acquirer}</span>
              <span className="text-slate-400">{s.stake_after_pct}%</span>
              <span className="text-slate-500 w-20 text-right">{(s.date || '').slice(0, 11)}</span>
            </a>
          ))}
        </div>
        <SourceLink href={d.links?.sast} label="NSE SAST Reg 29 (official)" />
      </div>
      <div className="rounded-xl border border-line bg-ink/60 p-4 lg:col-span-2">
        <p className="text-sm font-semibold">Insider trades (directors, employees, promoters: SEBI PIT)</p>
        <div className="mt-2 grid md:grid-cols-2 gap-x-6 gap-y-1">
          {pit.length === 0 && <p className="text-xs text-slate-500">No recent insider trades.</p>}
          {pit.map((t: any, i: number) => (
            <div key={i} className="flex items-center gap-2 text-xs py-1 border-b border-line/50">
              <span
                className={`w-10 text-center rounded text-[10px] font-bold ${(t.type || '').toLowerCase().includes('buy') ? 'bg-emerald-500/20 text-emerald-300' : 'bg-red-500/20 text-red-300'}`}
              >
                {(t.type || '?').toUpperCase().slice(0, 4)}
              </span>
              <span className="flex-1 truncate text-slate-200">{t.name}</span>
              <span className="text-slate-400 truncate max-w-[140px]">{t.category}</span>
              <span className="w-24 text-right">{t.value_inr ? inr(t.value_inr) : '—'}</span>
            </div>
          ))}
        </div>
        <div className="mt-2 flex gap-4">
          <SourceLink href={d.links?.pit} label="NSE insider trading (official)" />
          <SourceLink href={d.links?.deals} label="NSE bulk & block deals" />
        </div>
      </div>
    </div>
  )
}
