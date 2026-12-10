import type { PillarDetail, PillarId } from './types'

/** Flatten per-pillar details to their 0-100 scores (null where a pillar has no scored metric). */
export function pillarScores(m: { pillars: Partial<Record<PillarId, PillarDetail>> }): Record<string, number | null> {
  return Object.fromEntries(Object.entries(m.pillars).map(([k, v]) => [k, v?.score ?? null]))
}
