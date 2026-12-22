import { beforeEach, describe, expect, it, vi } from 'vitest';
import { apiFetch } from './api';
import { searchLongTermMemories } from './long-term-memory';

vi.mock('./api', () => ({ apiFetch: vi.fn() }));

const memory = {
  id: 'memory-1',
  category: 'work',
  title: 'Project preference',
  content: 'Keep the implementation focused',
  tags: ['project', 'preference'],
  importance: 4,
  pinned: true,
  created_at: '2026-01-01T00:00:00Z',
  updated_at: '2026-01-02T00:00:00Z',
  score: 12,
};

beforeEach(() => {
  vi.mocked(apiFetch).mockReset();
});

describe('searchLongTermMemories', () => {
  it('searches the dedicated endpoint and returns ranked memories', async () => {
    vi.mocked(apiFetch).mockResolvedValue(new Response(
      JSON.stringify({ query: 'project preference', items: [memory], count: 1 }),
      { status: 200, headers: { 'Content-Type': 'application/json' } },
    ));

    await expect(searchLongTermMemories(' project preference ')).resolves.toEqual([memory]);
    expect(apiFetch).toHaveBeenCalledWith('/v1/memory-search?q=project+preference&limit=20');
  });

  it('does not call the API for a blank query', async () => {
    await expect(searchLongTermMemories('   ')).resolves.toEqual([]);
    expect(apiFetch).not.toHaveBeenCalled();
  });

  it('surfaces an API error when search fails', async () => {
    vi.mocked(apiFetch).mockResolvedValue(new Response(
      JSON.stringify({ detail: 'query must include a term' }),
      { status: 400, headers: { 'Content-Type': 'application/json' } },
    ));

    await expect(searchLongTermMemories('x')).rejects.toThrow();
  });
});
