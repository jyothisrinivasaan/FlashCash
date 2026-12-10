import { beforeEach, describe, expect, it } from 'vitest'
import { getProfile, markVisited, riskLimits, setProfile, visited, type Profile } from './progress'

beforeEach(() => localStorage.clear())

describe('journey progress', () => {
  it('starts empty', () => {
    expect(visited().size).toBe(0)
  })

  it('records each station once', () => {
    markVisited('s1')
    markVisited('s1')
    markVisited('s4')
    expect([...visited()].sort()).toEqual(['s1', 's4'])
  })

  it('survives corrupted storage', () => {
    localStorage.setItem('road-progress', '{not json')
    expect(visited().size).toBe(0)
  })
})

describe('risk profile', () => {
  const cautious: Profile = {
    max_position: 0.1,
    max_sector: 0.25,
    max_drawdown: 0.1,
    cash_floor: 0.25,
    label: 'Cautious',
  }

  it('is absent until the quiz is taken', () => {
    expect(getProfile()).toBeNull()
  })

  it('round-trips through storage', () => {
    setProfile(cautious)
    expect(getProfile()).toEqual(cautious)
  })

  it('returns null for corrupted storage', () => {
    localStorage.setItem('risk-profile', '{oops')
    expect(getProfile()).toBeNull()
  })

  it('sends only the numeric limits to the portfolio builder', () => {
    expect(riskLimits(cautious)).toEqual({ max_position: 0.1, max_sector: 0.25, max_drawdown: 0.1, cash_floor: 0.25 })
  })

  it('sends no limits before the quiz, so the server defaults apply', () => {
    expect(riskLimits(null)).toEqual({})
  })
})
