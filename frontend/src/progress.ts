// Journey progress (which stations the user has visited), kept in localStorage.
const KEY = 'road-progress'

export function visited(): Set<string> {
  try {
    return new Set(JSON.parse(localStorage.getItem(KEY) || '[]'))
  } catch {
    return new Set()
  }
}

export function markVisited(id: string) {
  const v = visited()
  v.add(id)
  localStorage.setItem(KEY, JSON.stringify([...v]))
}

export type Profile = {
  max_position: number
  max_sector: number
  max_drawdown: number
  cash_floor: number
  label: string
}

export function getProfile(): Profile | null {
  try {
    return JSON.parse(localStorage.getItem('risk-profile') || 'null')
  } catch {
    return null
  }
}

/** The numeric limits of a saved profile, as the portfolio builder expects them. */
export function riskLimits(p: Profile | null): Omit<Profile, 'label'> | Record<string, never> {
  if (!p) return {}
  const { max_position, max_sector, max_drawdown, cash_floor } = p
  return { max_position, max_sector, max_drawdown, cash_floor }
}

export function setProfile(p: Profile) {
  localStorage.setItem('risk-profile', JSON.stringify(p))
}
