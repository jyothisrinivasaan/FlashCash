import type { PeerRank } from '../types'

const FIFTH = ['bottom fifth', 'fourth fifth', 'middle fifth', 'second fifth', 'top fifth']
const ordinal = (n: number) =>
  `${n}${n % 100 >= 11 && n % 100 <= 13 ? 'th' : (({ 1: 'st', 2: 'nd', 3: 'rd' } as Record<number, string>)[n % 10] ?? 'th')}`

export const rankWords = (r: PeerRank) => `${ordinal(r.position)} of ${r.of} · ${FIFTH[r.fifth - 1]}`

/** Five segments (bottom → top fifth) with the stock's fifth highlighted, plus how that fifth has done out of sample. */
export default function PeerRankBar({ rank, compact = false }: { rank: PeerRank; compact?: boolean }) {
  const rec = rank.track_record.find((q) => q.fifth === rank.fifth)
  const tone = rank.fifth >= 4 ? '#15803d' : rank.fifth <= 2 ? '#b91c1c' : '#a16207'
  return (
    <div className={compact ? '' : 'rounded-2xl bg-[#f8fbf6] ring-1 ring-black/5 p-4'}>
      {!compact && (
        <p className="text-[11px] font-semibold uppercase tracking-[0.12em] text-sage-500">Rank against peers today</p>
      )}
      <p className={`${compact ? 'text-[13px]' : 'text-[20px] mt-1'} font-bold`} style={{ color: tone }}>
        {rankWords(rank)}
      </p>
      <div className="flex gap-1 mt-2" aria-hidden>
        {[1, 2, 3, 4, 5].map((f) => (
          <span
            key={f}
            className="h-2 flex-1 rounded-full"
            style={{ background: f === rank.fifth ? tone : '#e3e9e0' }}
          />
        ))}
      </div>
      <div className="flex justify-between text-[10px] text-sage-500 mt-1">
        <span>weakest</span>
        <span>strongest</span>
      </div>
      {rank.in_training_set === false && (
        <p className="text-[11.5px] text-amber-700 mt-2 leading-snug">
          The model was trained and tested only on large NIFTY companies. For this stock the rank is a rough guide, not
          a tested one.
        </p>
      )}
      {rec && !compact && rank.in_training_set !== false && (
        <p className="text-[12px] text-sage-700 mt-2 leading-snug">
          Tested on unseen years, stocks in this fifth beat NIFTY <b>{Math.round(rec.hit_rate * 100)}%</b> of the time,
          averaging{' '}
          <b>
            {rec.avg_excess_20d >= 0 ? '+' : '−'}
            {Math.abs(rec.avg_excess_20d * 100).toFixed(2)}%
          </b>{' '}
          over 20 days ({rec.n.toLocaleString()} cases).
        </p>
      )}
    </div>
  )
}
