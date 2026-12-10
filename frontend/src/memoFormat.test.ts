import { describe, expect, it } from 'vitest'
import { formatMemoDate, memoFileName, ordinalPercentile, splitCitations, viewTone } from './memoFormat'

describe('splitCitations', () => {
  it('merges adjacent references into one group and drops the space before it', () => {
    expect(splitCitations('Margins are healthy [40][41] [43].')).toEqual([
      { kind: 'text', text: 'Margins are healthy' },
      { kind: 'refs', refs: [40, 41, 43] },
      { kind: 'text', text: '.' },
    ])
  })

  it('keeps separate groups apart and removes duplicate numbers', () => {
    const parts = splitCitations('A [1][1], then B [2].')
    expect(parts.filter((p) => p.kind === 'refs')).toEqual([
      { kind: 'refs', refs: [1] },
      { kind: 'refs', refs: [2] },
    ])
    expect(parts[2]).toEqual({ kind: 'text', text: ', then B' })
  })

  it('pulls stray punctuation onto the reference group', () => {
    expect(splitCitations('cheap [9] .').at(-1)).toEqual({ kind: 'text', text: '.' })
  })

  it('returns plain text untouched when there are no references', () => {
    expect(splitCitations('No sources here.')).toEqual([{ kind: 'text', text: 'No sources here.' }])
  })
})

describe('memo formatting', () => {
  it('formats ISO dates for print', () => {
    expect(formatMemoDate('2026-12-09')).toBe('9 Dec 2026')
    expect(formatMemoDate('not a date')).toBe('not a date')
  })

  it('builds a safe PDF file name', () => {
    expect(memoFileName('M&M', '2026-12-09')).toBe('FlashCash-memo-M&M-2026-12-09')
    expect(memoFileName('BAD/../X', '2026-12-09')).toBe('FlashCash-memo-BADX-2026-12-09')
  })

  it('maps the desk view to a tone', () => {
    expect(viewTone('Positive')).toBe('positive')
    expect(viewTone('Mildly negative')).toBe('negative')
    expect(viewTone('Neutral')).toBe('neutral')
  })

  it('writes percentiles as ordinals', () => {
    expect(ordinalPercentile(0.95)).toBe('95th')
    expect(ordinalPercentile(0.01)).toBe('1st')
    expect(ordinalPercentile(0.22)).toBe('22nd')
    expect(ordinalPercentile(0.13)).toBe('13th')
    expect(ordinalPercentile(0.03)).toBe('3rd')
  })
})
