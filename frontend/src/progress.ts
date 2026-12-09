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

export function setProfile(p: Profile) {
  localStorage.setItem('risk-profile', JSON.stringify(p))
}
