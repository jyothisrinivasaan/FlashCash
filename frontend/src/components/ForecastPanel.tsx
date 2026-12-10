import { motion } from 'framer-motion'
import { Bar, BarChart, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import IconArray from './IconArray'
import PeerRankBar from './PeerRankBar'
import { pct } from '../api'
import type { ModelMetrics, RunResult } from '../types'

export default function ForecastPanel({ result }: { result: RunResult }) {
  const p = result.final_prob
  const ml = result.ml.prob_beat_index
  const shift = result.verdict.logit_shift
  const prev = result.previous
  const drivers = (result.ml.drivers || []).map((d) => ({ name: d.label, push: d.push }))
  const m: Partial<ModelMetrics> = result.ml.model_metrics || {}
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
            <p className="text-xs text-sage-600">Desk forecast · beat NIFTY 50 in 4 weeks</p>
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
              <p className="text-[11px] text-amber-700">Changed since last run</p>
              <p className="text-lg font-bold">
                {pct(prev.final_prob)} → {pct(p)}{' '}
                <span
                  className={
                    p > prev.final_prob ? 'text-green-700' : p < prev.final_prob ? 'text-red-600' : 'text-sage-600'
                  }
                >
                  ({((p - prev.final_prob) * 100).toFixed(1)} pts)
                </span>
              </p>
            </div>
          )}
        </div>
        {result.ml.peer_rank && <PeerRankBar rank={result.ml.peer_rank} />}
        {/* how the number is built */}
        <div className="flex items-center gap-2 flex-wrap text-sm">
          <span className="rounded-lg bg-emerald-500/15 border border-emerald-600/40 px-3 py-1.5">
            ML model <b>{pct(ml, 1)}</b>
          </span>
          <span className="text-sage-500">+</span>
          <span className="rounded-lg bg-teal-700/15 border border-teal-700/40 px-3 py-1.5">
            Judge shift{' '}
            <b>
              {shift >= 0 ? '+' : ''}
              {shift.toFixed(2)}
            </b>{' '}
            log-odds
          </span>
          <span className="text-sage-500">=</span>
          <span className="rounded-lg px-3 py-1.5 border font-bold" style={{ borderColor: color, color }}>
            {pct(p, 1)}
          </span>
        </div>
        <p className="text-xs text-sage-600 -mt-2">{result.verdict.shift_reason}</p>
        <div>
          <p className="text-xs text-sage-600 mb-1">What pushes the model (feature contributions)</p>
          <div className="h-44">
            <ResponsiveContainer>
              <BarChart data={drivers} layout="vertical" margin={{ left: 10 }}>
                <XAxis type="number" hide />
                <YAxis type="category" dataKey="name" width={190} tick={{ fill: '#cfd6cc', fontSize: 11 }} />
                <Tooltip
                  contentStyle={{ background: '#ffffff', border: '1px solid #e6ebe4' }}
                  formatter={(v) => [Number(v).toFixed(3), 'push']}
                />
                <Bar dataKey="push" radius={4}>
                  {drivers.map((d, i) => (
                    <Cell key={i} fill={d.push >= 0 ? '#22c55e' : '#ef4444'} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
        <div className="grid grid-cols-2 md:grid-cols-5 gap-2 text-center">
          {[
            [
              'Ranking skill',
              m.rank_ic != null ? `${m.rank_ic >= 0 ? '+' : ''}${m.rank_ic.toFixed(3)}` : '—',
              m.rank_ic_positive_days != null
                ? `right order on ${Math.round(m.rank_ic_positive_days * 100)}% of days`
                : 'same-day rank correlation',
            ],
            [
              'Top vs bottom fifth',
              (() => {
                const q = m.quintiles
                if (!q || q.length < 5) return '—'
                const d = (q[4].avg_excess_20d - q[0].avg_excess_20d) * 100
                return `${d >= 0 ? '+' : ''}${d.toFixed(2)}%`
              })(),
              'extra return over 20 days',
            ],
            ['Brier score', m.brier?.toFixed(4), `coin flip ${m.brier_baseline?.toFixed(4)}`],
            ['AUC', m.auc?.toFixed(3), '0.5 = no skill'],
            ['Tested on', m.n_oof?.toLocaleString(), `predictions · ${m.n_train_stocks ?? ''} stocks`],
          ].map(([a, b, c]) => (
            <div key={a} className="rounded-lg border border-line p-2">
              <p className="text-[10px] text-sage-500">{a}</p>
              <p className="font-bold">{b ?? '—'}</p>
              <p className="text-[10px] text-sage-500">{c}</p>
            </div>
          ))}
        </div>
        <p className="text-[11px] text-sage-500">
          Over 20 days no honest model can say "70%" for a large company's stock. This model's real skill is ordering
          stocks against each other, so it tells you the rank, keeps the odds close to 50%, and the desk shows the
          evidence.
        </p>
      </div>
    </div>
  )
}
