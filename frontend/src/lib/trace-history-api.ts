import { apiFetch } from './api';

export interface TraceHistoryItem {
  id: string;
  query: string;
  result: string;
  agent: string;
  model: string;
  outcome: string;
  created_at: number | string | null;
}

export async function fetchTraceHistory(
  options: { limit?: number; query?: string; agent?: string; outcome?: string } = {},
): Promise<{ items: TraceHistoryItem[]; count: number; total: number }> {
  const params = new URLSearchParams();
  params.set('limit', String(options.limit ?? 50));
  if (options.query?.trim()) params.set('query', options.query.trim());
  if (options.agent?.trim()) params.set('agent', options.agent.trim());
  if (options.outcome?.trim()) params.set('outcome', options.outcome.trim());
  const response = await apiFetch(`/v1/traces/history?${params.toString()}`);
  if (!response.ok) {
    const detail = await response.text().catch(() => response.statusText);
    throw new Error(detail || `Trace History request failed: ${response.status}`);
  }
  return response.json() as Promise<{ items: TraceHistoryItem[]; count: number; total: number }>;
}
