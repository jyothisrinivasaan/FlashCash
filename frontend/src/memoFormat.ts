/** Pure helpers for the research memo: citation grouping, dates, file names and the desk-view tone. */

export type CitedPart = { kind: 'text'; text: string } | { kind: 'refs'; refs: number[] }

const REF_RUN = /((?:\s*\[\d+\])+)/g

/**
 * Split narrative text into plain text and citation groups.
 * Adjacent references such as "[56][58] [59]" become one group, and the space before a group is dropped,
 * so the memo shows a single superscript "56, 58, 59" instead of a run of brackets.
 */
export function splitCitations(text: string): CitedPart[] {
  const parts: CitedPart[] = []
  for (const chunk of text.split(REF_RUN)) {
    if (!chunk) continue
    const refs = [...chunk.matchAll(/\[(\d+)\]/g)].map((r) => Number(r[1]))
    if (refs.length > 0 && chunk.replace(/\s*\[\d+\]/g, '') === '') {
      parts.push({ kind: 'refs', refs: [...new Set(refs)] })
      continue
    }
    const prev = parts.at(-1)
    if (prev?.kind === 'text') prev.text += chunk
    else parts.push({ kind: 'text', text: chunk })
  }
  // a reference group followed by " ." or " ," reads better as "group." / "group,"
  for (let i = 1; i < parts.length; i++) {
    const p = parts[i]
    if (p.kind === 'text' && parts[i - 1].kind === 'refs') p.text = p.text.replace(/^\s+([.,;:])/, '$1')
  }
  return parts
}

const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']

/** "2026-12-09" -> "9 Dec 2026"; anything that is not an ISO date is returned unchanged. */
export function formatMemoDate(iso: string): string {
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso)
  if (!m) return iso
  const month = MONTHS[Number(m[2]) - 1]
  return month ? `${Number(m[3])} ${month} ${m[1]}` : iso
}

/** File name the browser suggests when the memo is saved as PDF. */
export function memoFileName(symbol: string, date: string): string {
  const safe = symbol.replace(/[^A-Za-z0-9&-]/g, '')
  return `FlashCash-memo-${safe}-${date}`
}

export type ViewTone = 'positive' | 'negative' | 'neutral'

/** The desk view ("Positive", "Mildly negative", "Neutral", ...) mapped to a colour tone. */
export function viewTone(deskView: string): ViewTone {
  const v = deskView.toLowerCase()
  if (v.includes('negative') || v.includes('bearish')) return 'negative'
  if (v.includes('positive') || v.includes('bullish')) return 'positive'
  return 'neutral'
}

/** Percentile (0-1) as an ordinal rank: 0.95 -> "95th", 0.01 -> "1st", 0.22 -> "22nd". */
export function ordinalPercentile(p: number): string {
  const n = Math.round(p * 100)
  const tens = n % 100
  const suffix = tens >= 11 && tens <= 13 ? 'th' : (['th', 'st', 'nd', 'rd'][n % 10] ?? 'th')
  return `${n}${suffix}`
}
