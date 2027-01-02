import type { ResearchSource } from '../../types';

/** Merge canonical source metadata into a per-turn map, keyed by citation ref. */
export function upsertResearchSources(
  target: Map<number, ResearchSource>,
  incoming?: ResearchSource[],
): void {
  for (const source of incoming ?? []) {
    if (source && Number.isInteger(source.ref) && source.ref >= 0) {
      target.set(source.ref, source);
    }
  }
}
