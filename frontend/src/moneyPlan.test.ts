import { describe, expect, it } from 'vitest'
import { computePlan, DEFAULT_PLAN } from './components/portfolio/MoneyPlan'

describe('computePlan', () => {
  it('builds the emergency fund before investing it all (default inputs)', () => {
    const p = computePlan(DEFAULT_PLAN, 'Balanced') // ₹60k salary, ₹35k expenses, ₹1.5L saved, 6 months
    expect(p.surplus).toBe(25_000)
    expect(p.emergencyTarget).toBe(210_000)
    expect(p.emergencyGap).toBe(60_000)
    expect(p.toEmergency).toBe(12_500) // half the surplus until the fund is full
    expect(p.monthsToEmergency).toBe(5)
    expect(p.monthlyStocks).toBe(6_000) // (25k - 12.5k) × 80% × 60% equity
    expect(p.monthlySafer).toBe(4_000)
    expect(p.oneTimeStocks).toBe(0) // no savings beyond the emergency fund yet
    expect(p.overspending).toBe(false)
  })

  it('invests spare savings once the emergency fund is ready', () => {
    const p = computePlan({ ...DEFAULT_PLAN, savings: 300_000 }, 'Balanced')
    expect(p.emergencyGap).toBe(0)
    expect(p.toEmergency).toBe(0)
    expect(p.monthlyStocks).toBe(12_000)
    expect(p.oneTimeStocks).toBe(54_000) // (3L − 2.1L) × 60%
  })

  it('puts more in stocks for a Growth profile and less for Careful', () => {
    const ready = { ...DEFAULT_PLAN, savings: 300_000 }
    expect(computePlan(ready, 'Growth').monthlyStocks).toBeGreaterThan(computePlan(ready, 'Careful').monthlyStocks)
  })

  it('suggests nothing when expenses eat the whole salary', () => {
    const p = computePlan({ ...DEFAULT_PLAN, expenses: 70_000 }, 'Growth')
    expect(p.overspending).toBe(true)
    expect(p.monthlyStocks).toBe(0)
    expect(p.oneTimeStocks).toBe(0)
  })
})
