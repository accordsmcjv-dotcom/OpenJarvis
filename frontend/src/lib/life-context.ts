import { apiFetch } from './api';

export interface LifeContextEntry {
  id: string;
  category: string;
  title: string;
  content: string;
  source: string;
  created_at: number;
  expires_at: number | null;
}

async function readLifeContext<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await apiFetch(path, init);
  if (!response.ok) {
    let detail = response.statusText;
    try {
      const body = await response.json();
      if (typeof body.detail === 'string') detail = body.detail;
    } catch {
      // Keep the HTTP status fallback for non-JSON error responses.
    }
    throw new Error(detail || `Life Context request failed: ${response.status}`);
  }
  return response.json() as Promise<T>;
}

export async function fetchLifeContextEntries(options: { category?: string; query?: string; limit?: number } = {}): Promise<LifeContextEntry[]> {
  const limit = options.limit ?? 100;
  if (options.query?.trim()) {
    const params = new URLSearchParams({ q: options.query.trim(), limit: String(limit) });
    return (await readLifeContext<{ entries: LifeContextEntry[] }>(`/v1/life-context/search?${params}`)).entries;
  }
  const params = new URLSearchParams({ limit: String(limit) });
  if (options.category?.trim()) params.set('category', options.category.trim());
  return (await readLifeContext<{ entries: LifeContextEntry[] }>(`/v1/life-context/entries?${params}`)).entries;
}

export async function createLifeContextEntry(input: { category: string; title: string; content: string; source?: string; expires_at?: number }): Promise<LifeContextEntry> {
  const data = await readLifeContext<{ entry: LifeContextEntry }>('/v1/life-context/entries', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(input),
  });
  return data.entry;
}

export async function deleteLifeContextEntry(id: string): Promise<void> {
  await readLifeContext<void>(`/v1/life-context/entries/${encodeURIComponent(id)}`, { method: 'DELETE' });
}

export async function clearLifeContextEntries(): Promise<number> {
  const data = await readLifeContext<{ deleted: number }>('/v1/life-context/entries', { method: 'DELETE' });
  return data.deleted;
}
