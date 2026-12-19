import { apiFetch } from './api';

export interface PersonalKnowledgeItem {
  id: string;
  title: string;
  content: string;
  source: string;
  tags: string[];
  created_at: string;
  updated_at: string;
  score?: number;
}

async function readItems(path: string): Promise<PersonalKnowledgeItem[]> {
  const response = await apiFetch(path);
  if (!response.ok) {
    const detail = await response.text().catch(() => response.statusText);
    throw new Error(detail || `Personal Knowledge Base request failed: ${response.status}`);
  }
  const data = await response.json() as { items?: PersonalKnowledgeItem[] };
  return data.items ?? [];
}

export function fetchPersonalKnowledgeItems(limit = 100): Promise<PersonalKnowledgeItem[]> {
  return readItems(`/v1/personal-knowledge-base?limit=${limit}`);
}

export function searchPersonalKnowledgeItems(query: string, limit = 50): Promise<PersonalKnowledgeItem[]> {
  return readItems(`/v1/personal-knowledge-base/search?q=${encodeURIComponent(query)}&limit=${limit}`);
}

export async function savePersonalKnowledgeItem(item: {
  title: string; content: string; source?: string; tags?: string[]; item_id?: string;
}): Promise<PersonalKnowledgeItem> {
  const response = await apiFetch('/v1/personal-knowledge-base', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(item),
  });
  if (!response.ok) {
    const detail = await response.text().catch(() => response.statusText);
    throw new Error(detail || `Personal Knowledge Base save failed: ${response.status}`);
  }
  return (await response.json() as { item: PersonalKnowledgeItem }).item;
}

export async function deletePersonalKnowledgeItem(itemId: string): Promise<void> {
  const response = await apiFetch(`/v1/personal-knowledge-base/${encodeURIComponent(itemId)}`, {
    method: 'DELETE',
  });
  if (!response.ok) {
    const detail = await response.text().catch(() => response.statusText);
    throw new Error(detail || `Personal Knowledge Base delete failed: ${response.status}`);
  }
}
