import { apiFetch } from './api';

export interface LearningRun {
  id: string;
  created_at: string;
  status: string;
  summary: string;
  details: Record<string, unknown>;
}

export async function fetchLearningRunLog(limit = 50): Promise<{ runs: LearningRun[]; count: number }> {
  const response = await apiFetch(`/v1/learning/log?limit=${encodeURIComponent(String(limit))}`);
  if (!response.ok) {
    const detail = await response.text().catch(() => response.statusText);
    throw new Error(detail || `Learning Log request failed: ${response.status}`);
  }
  return response.json() as Promise<{ runs: LearningRun[]; count: number }>;
}
