/** FlashCash mark: noise on the left, a clean signal rising on the right. */
export default function Logo({ size = 30 }: { size?: number }) {
  return (
    <svg
      viewBox="0 0 64 64"
      width={size}
      height={size}
      aria-label="FlashCash logo"
      className="drop-shadow-[0_0_14px_#22c55e99]"
    >
      <defs>
        <linearGradient id="lg-bg" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#15803d" />
          <stop offset="100%" stopColor="#06b6d4" />
        </linearGradient>
        <linearGradient id="lg-line" x1="0" y1="0" x2="1" y2="0">
          <stop offset="0%" stopColor="#ffffff" stopOpacity="0.35" />
          <stop offset="55%" stopColor="#ffffff" />
          <stop offset="100%" stopColor="#a7f3d0" />
        </linearGradient>
      </defs>
      <rect x="2" y="2" width="60" height="60" rx="16" fill="url(#lg-bg)" />
      <path
        d="M10 38 l3 -4 l2.5 6 l2.5 -8 l2.5 9 l2.5 -5 l2.5 3 L30 38 L36 38 L41 20 L46 46 L50 30 L54 30"
        fill="none"
        stroke="url(#lg-line)"
        strokeWidth="4"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <circle cx="54" cy="30" r="3.5" fill="#a7f3d0" />
    </svg>
  )
}
