import { describe, expect, it } from 'vitest'
import { inr, pct } from './api'
import { speechLang } from './i18n'

describe('number formatting', () => {
  it('formats rupees with Indian digit grouping', () => {
    expect(inr(1234567)).toBe('₹12,34,567')
    expect(inr(1000000)).toBe('₹10,00,000')
  })

  it('rounds rupees to whole numbers', () => {
    expect(inr(999.6)).toBe('₹1,000')
  })

  it('formats probabilities as percentages', () => {
    expect(pct(0.62)).toBe('62%')
    expect(pct(0.6234, 1)).toBe('62.3%')
    expect(pct(0)).toBe('0%')
  })
})

describe('read-aloud voice', () => {
  it.each([
    ['en', 'en-IN'],
    ['hi', 'hi-IN'],
    ['ta', 'ta-IN'],
    ['fr', 'en-IN'],
  ])('%s speaks with %s', (lang, voice) => {
    expect(speechLang(lang)).toBe(voice)
  })
})
