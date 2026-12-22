import { apiFetch } from './api';

export interface LongTermMemory {
  id: string;
  category: string;
  title: string;
  content: string;
  tags: string[];
  importance: number;
  pinned: boolean;
  created_at: string;
  updated_at: string;
}

export interface LongTermMemorySearchResult extends LongTermMemory {
  score: number;
}

export async function fetchLongTermMemories(): Promise<LongTermMemory[]> {
  const response = await apiFetch('/v1/long-term-memory');
  if (!response.ok) throw new Error((await response.text()) || 'दीर्घकालीन स्मरणशक्ती मिळाली नाही.');
  const data = await response.json();
  return data.items || [];
}

export async function searchLongTermMemories(
  query: string,
  limit = 20,
): Promise<LongTermMemorySearchResult[]> {
  const cleaned = query.trim();
  if (!cleaned) return [];
  const params = new URLSearchParams({ q: cleaned, limit: String(limit) });
  const response = await apiFetch(`/v1/memory-search?${params.toString()}`);
  if (!response.ok) {
    throw new Error((await response.text()) || 'स्मरणशक्ती शोधता आली नाही.');
  }
  const data = await response.json();
  return data.items || [];
}

export async function saveLongTermMemory(input: {
  title: string;
  content: string;
  category: string;
  tags: string[];
  importance: number;
  pinned: boolean;
  memory_id?: string;
}): Promise<LongTermMemory> {
  const response = await apiFetch('/v1/long-term-memory', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(input),
  });
  if (!response.ok) throw new Error((await response.text()) || 'स्मरण जतन झाले नाही.');
  const data = await response.json();
  return data.item;
}

export async function deleteLongTermMemory(id: string): Promise<void> {
  const response = await apiFetch(`/v1/long-term-memory/${encodeURIComponent(id)}`, {
    method: 'DELETE',
  });
  if (!response.ok) throw new Error((await response.text()) || 'स्मरण हटवता आले नाही.');
}
