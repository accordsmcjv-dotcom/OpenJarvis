import { describe, expect, it } from 'vitest';
import type { ResearchSource } from '../../types';
import { upsertResearchSources } from './research-sources';

describe('upsertResearchSources', () => {
  it('uses final source metadata when a ref is repeated', () => {
    const sources = new Map<number, ResearchSource>([
      [1, { ref: 1, title: 'Initial title', url: 'https://example.com/old' }],
    ]);
    upsertResearchSources(sources, [
      { ref: 1, title: 'Canonical title', url: 'https://example.com/new' },
    ]);
    expect(sources.get(1)).toEqual({
      ref: 1,
      title: 'Canonical title',
      url: 'https://example.com/new',
    });
  });

  it('keeps valid sources when the URL is missing', () => {
    const sources = new Map<number, ResearchSource>();
    upsertResearchSources(sources, [{ ref: 2, title: 'Source without URL' }]);
    expect(sources.get(2)).toEqual({ ref: 2, title: 'Source without URL' });
  });

  it('ignores invalid citation references and absent source arrays', () => {
    const sources = new Map<number, ResearchSource>();
    upsertResearchSources(sources, [
      { ref: 3, title: 'Valid' },
      { ref: Number.NaN, title: 'Invalid' },
    ]);
    upsertResearchSources(sources);
    expect([...sources.keys()]).toEqual([3]);
  });
});
