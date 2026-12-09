import { describe, expect, it } from 'vitest'
import { LANGUAGES, resources } from './locales'

const keys = (lang: (typeof LANGUAGES)[number]) => Object.keys(resources[lang].t).sort()

describe('UI translations', () => {
  it('ships English, Hindi and Tamil', () => {
    expect(Object.keys(resources).sort()).toEqual([...LANGUAGES].sort())
  })

  it.each(LANGUAGES)('%s defines exactly the same keys as English', (lang) => {
    expect(keys(lang)).toEqual(keys('en'))
  })

  it.each(LANGUAGES)('%s has no empty strings', (lang) => {
    for (const value of Object.values(resources[lang].t)) expect(value.trim().length).toBeGreaterThan(0)
  })

  it.each(['hi', 'ta'] as const)('%s is actually translated, not copied from English', (lang) => {
    const en = resources.en.t as Record<string, string>
    const other = resources[lang].t as Record<string, string>
    const translated = Object.keys(en).filter((k) => other[k] !== en[k]).length
    expect(translated / Object.keys(en).length).toBeGreaterThan(0.9)
  })

  it.each(LANGUAGES)('%s carries the not-investment-advice disclosure', (lang) => {
    expect(resources[lang].t.disclosure.length).toBeGreaterThan(20)
  })
})
