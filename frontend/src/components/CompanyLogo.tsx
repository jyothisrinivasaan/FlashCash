import { useEffect, useState } from 'react'

const BASE = import.meta.env.VITE_API_BASE ?? ''
const blobs = new Map<string, string | null>() // symbol -> object URL (or null = no logo), shared across the page
const inflight = new Map<string, Promise<string | null>>()

// Poll quickly at first, then patiently: a freshly started server fetches logos one at a time.
const RETRY_DELAYS_MS = [...Array(9).fill(3000), ...Array(12).fill(10_000)]

/**
 * Resolve a company's real logo to an object URL (null = none). The backend answers instantly:
 * 200 = logo, 202 = still fetching (we keep polling, about 2.5 minutes in all), 404 = no logo.
 * Only a definite answer is remembered; a timeout or network error is retried on the next request.
 * Shared by <CompanyLogo/> and the knowledge-graph canvas, so each logo is downloaded once.
 */
export function fetchLogoUrl(symbol: string): Promise<string | null> {
  if (blobs.has(symbol)) return Promise.resolve(blobs.get(symbol) ?? null)
  const existing = inflight.get(symbol)
  if (existing) return existing
  const p = (async () => {
    for (const delay of RETRY_DELAYS_MS) {
      let r: Response
      try {
        r = await fetch(`${BASE}/api/logo/${encodeURIComponent(symbol)}`)
      } catch {
        return null // network error: not remembered, so the next request tries again
      }
      if (r.status === 200) {
        const u = URL.createObjectURL(await r.blob())
        blobs.set(symbol, u)
        return u
      }
      if (r.status !== 202) {
        blobs.set(symbol, null) // the backend says there is no logo: remember it
        return null
      }
      await new Promise((res) => setTimeout(res, delay))
    }
    return null // still fetching after the polling window: not remembered
  })().finally(() => inflight.delete(symbol))
  inflight.set(symbol, p)
  return p
}

/** The company's real logo, or an initials badge when none exists. Wide wordmarks get a wider tile. */
export default function CompanyLogo({
  symbol,
  name,
  size = 40,
  rounded = 'rounded-xl',
}: {
  symbol: string
  name?: string
  size?: number
  rounded?: string
}) {
  const [url, setUrl] = useState<string | null | undefined>(blobs.get(symbol))
  const [wide, setWide] = useState(1)

  useEffect(() => {
    let alive = true
    if (!blobs.has(symbol)) setUrl(undefined)
    fetchLogoUrl(symbol).then((u) => {
      if (alive) setUrl(u)
    })
    return () => {
      alive = false
    }
  }, [symbol])

  const initial = (name || symbol).replace(/^the /i, '').trim()[0]?.toUpperCase() ?? '?'
  if (url === null) {
    return (
      <div
        style={{ width: size, height: size }}
        aria-label={`${name || symbol} logo`}
        className={`${rounded} shrink-0 bg-gradient-to-br from-brand-500 to-teal-500 flex items-center justify-center font-black text-white`}
      >
        <span style={{ fontSize: size * 0.45 }}>{initial}</span>
      </div>
    )
  }
  return (
    <div
      style={{ width: size * wide, height: size }}
      className={`${rounded} shrink-0 bg-white ring-1 ring-black/5 flex items-center justify-center overflow-hidden shadow-sm transition-[width] duration-300`}
    >
      {url === undefined ? (
        <span className="w-1/2 h-1/2 rounded-full shimmer" />
      ) : (
        <img
          src={url}
          alt={`${name || symbol} logo`}
          className="object-contain"
          style={{ width: '86%', height: '80%' }}
          onLoad={(e) => {
            const im = e.currentTarget
            const ratio = im.naturalWidth / Math.max(1, im.naturalHeight)
            if (ratio > 1.6) setWide(Math.min(2.2, 1 + (ratio - 1) * 0.35)) // wordmark: widen the tile
          }}
          onError={() => setUrl(null)}
        />
      )}
    </div>
  )
}
