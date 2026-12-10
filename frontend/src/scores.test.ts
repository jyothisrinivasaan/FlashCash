import { describe, expect, it } from 'vitest'
import { pillarScores } from './scores'
import { isHistorical, type StressResult } from './types'

describe('pillarScores', () => {
  it('flattens pillar details to their scores, keeping missing ones as null', () => {
    const scores = pillarScores({
      pillars: {
        growth: { label: 'Growth', question: 'Is the business getting bigger?', score: 72, n: 9 },
        news: { label: 'News & Attention', question: 'What is being said?', score: null, n: 0 },
      },
    })
    expect(scores).toEqual({ growth: 72, news: null })
  })
})

describe('isHistorical', () => {
  const crash: StressResult = {
    scenario: 'covid_2020',
    label: 'COVID crash (Feb-Mar 2020)',
    portfolio_return: -0.31,
    nifty_return: -0.38,
    worst_holding: 'TATAMOTORS',
    worst_holding_return: -0.55,
    path: [1, 0.9, 0.7],
  }
  const hike: StressResult = {
    scenario: 'rate_hike_50bp',
    label: 'RBI hikes repo rate',
    portfolio_excess_vs_nifty: -0.004,
    most_hurt: [['DLF', -0.021]],
  }

  it('separates crisis replays from the rate-hike event study', () => {
    expect([crash, hike].filter(isHistorical)).toEqual([crash])
  })
})
