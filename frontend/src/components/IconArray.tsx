import { motion } from 'framer-motion'

/** 100 tiny futures: `p` of them lit. Natural frequencies are understood better than % (Gigerenzer & Hoffrage 1995). */
export default function IconArray({
  p,
  color = '#22c55e',
  off = '#d3dacf',
  label,
}: {
  p: number
  color?: string
  off?: string
  label?: string
}) {
  const n = Math.round(p * 100)
  return (
    <div>
      <div className="grid grid-cols-10 gap-1.5 w-fit" role="img" aria-label={`${n} out of 100`}>
        {Array.from({ length: 100 }, (_, i) => (
          <motion.span
            key={i}
            initial={{ scale: 0, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
            transition={{ delay: i * 0.008 }}
            className="w-4 h-4 md:w-5 md:h-5 rounded-full"
            style={{ background: i < n ? color : off, boxShadow: i < n ? `0 0 8px ${color}88` : undefined }}
          />
        ))}
      </div>
      {label && <p className="mt-3 text-sm text-slate-300">{label}</p>}
    </div>
  )
}
