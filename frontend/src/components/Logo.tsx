/** FlashCash mark: the ₹ sign whose leg is a lightning bolt (fast, evidence-backed money insight). */
export default function Logo({ size = 30 }: { size?: number }) {
  return (
    <svg
      viewBox="0 0 64 64"
      width={size}
      height={size}
      aria-label="FlashCash logo"
      className="drop-shadow-[0_0_14px_#22c55e66]"
    >
      <defs>
        <linearGradient id="fc-bg" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#3fae3a" />
          <stop offset="100%" stopColor="#0f5c32" />
        </linearGradient>
        <linearGradient id="fc-gold" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#fde68a" />
          <stop offset="100%" stopColor="#f59e0b" />
        </linearGradient>
      </defs>
      <rect x="2" y="2" width="60" height="60" rx="16" fill="url(#fc-bg)" />
      <g fill="none" stroke="#fff" strokeWidth="5" strokeLinecap="round" strokeLinejoin="round">
        <path d="M19 16 H45" />
        <path d="M19 26 H45" />
        <path d="M24 16 C35 16 38 20 38 26 C38 32 33 36 23 36" />
      </g>
      <path
        d="M23 34 L38 34 L31 42 L41 42 L26 56 L29 45 L21 45 Z"
        fill="url(#fc-gold)"
        stroke="#fff"
        strokeWidth="1.5"
        strokeLinejoin="round"
      />
    </svg>
  )
}
