import { motion } from 'framer-motion'
import { Bar, BarChart, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import IconArray from './IconArray'
import { pct } from '../api'

export default function ForecastPanel({ result }: { result: any }) {
  const p = result.final_prob as number
  const ml = result.ml.prob_beat_index as number
  const shift = result.verdict.logit_shift as number
  const prev = result.previous
  const drivers = (result.ml.drivers || []).map((d: any) => ({ name: d.label, push: d.push }))
  const m = result.ml.model_metrics || {}
  const color = p >= 0.55 ? '#22c55e' : p <= 0.45 ? '#ef4444' : '#d97706'
  return (
    <div className="grid lg:grid-cols-[auto_1fr] gap-8 items-start">
      <div>
        <IconArray
          p={p}
          color={color}
          label={`In ${Math.round(p * 100)} out of 100 similar situations, ${result.name} beat the NIFTY 50 over the next 4 weeks. In ${100 - Math.round(p * 100)}, it didn't.`}
        />
      </div>
      <div className="flex flex-col gap-5">
        <div className="flex flex-wrap items-end gap-6">
          <div>
            <p className="text-xs text-slate-400">Desk forecast · beat NIFTY 50 in 4 weeks</p>
            <motion.p
              initial={{ scale: 0.8, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              className="text-6xl font-extrabold tracking-tight"
              style={{ color }}
            >
              {pct(p)}
            </motion.p>
          </div>
          {prev && (
            <div className="rounded-xl border border-amber-500/50 bg-amber-500/10 px-4 py-2">
              <p className="text-[11px] text-amber-300">Changed since last run</p>
              <p className="text-lg font-bold">
                {pct(prev.final_prob)} → {pct(p)}{' '}
                <span
                  className={
                    p > prev.final_prob ? 'text-emerald-400' : p < prev.final_prob ? 'text-red-400' : 'text-slate-400'
                  }
                >
                  ({((p - prev.final_prob) * 100).toFixed(1)} pts)
                </span>
              </p>
            </div>
          )}
        </div>
        {/* how the number is built */}
        <div className="flex items-center gap-2 flex-wrap text-sm">
          <span className="rounded-lg bg-emerald-500/15 border border-emerald-600/40 px-3 py-1.5">
            ML model <b>{pct(ml, 1)}</b>
          </span>
          <span className="text-slate-500">+</span>
          <span className="rounded-lg bg-sky-500/15 border border-sky-600/40 px-3 py-1.5">
            Judge shift{' '}
            <b>
              {shift >= 0 ? '+' : ''}
              {shift.toFixed(2)}
            </b>{' '}
            log-odds
          </span>
          <span className="text-slate-500">=</span>
          <span className="rounded-lg px-3 py-1.5 border font-bold" style={{ borderColor: color, color }}>
            {pct(p, 1)}
          </span>
        </div>
        <p className="text-xs text-slate-400 -mt-2">{result.verdict.shift_reason}</p>
        <div>
          <p className="text-xs text-slate-400 mb-1">What pushes the model (feature contributions)</p>
          <div className="h-44">
            <ResponsiveContainer>
              <BarChart data={drivers} layout="vertical" margin={{ left: 10 }}>
                <XAxis type="number" hide />
                <YAxis type="category" dataKey="name" width={190} tick={{ fill: '#cfd6cc', fontSize: 11 }} />
                <Tooltip
                  contentStyle={{ background: '#ffffff', border: '1px solid #e6ebe4' }}
                  formatter={(v: any) => [Number(v).toFixed(3), 'push']}
                />
                <Bar dataKey="push" radius={4}>
                  {drivers.map((d: any, i: number) => (
                    <Cell key={i} fill={d.push >= 0 ? '#22c55e' : '#ef4444'} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-2 text-center">
          {[
            ['Brier score', m.brier?.toFixed(4), `coin flip ${m.brier_baseline?.toFixed(4)}`],
            ['AUC', m.auc?.toFixed(3), '0.5 = no skill'],
            ['Tested on', m.n_oof?.toLocaleString(), `predictions · ${m.n_train_stocks ?? ''} stocks`],
            [
              'Shrink to 50%',
              m.shrink != null ? `${Math.round((1 - m.shrink) * 100)}%` : '—',
              'honesty when the edge is small',
            ],
          ].map(([a, b, c]) => (
            <div key={a} className="rounded-lg border border-line p-2">
              <p className="text-[10px] text-slate-500">{a}</p>
              <p className="font-bold">{b ?? '—'}</p>
              <p className="text-[10px] text-slate-500">{c}</p>
            </div>
          ))}
        </div>
        <p className="text-[11px] text-slate-500">
          The model's edge over a coin flip is small, and we tell you so. That is why the desk shows evidence, not just
          a number.
        </p>
      </div>
    </div>
  )
}
