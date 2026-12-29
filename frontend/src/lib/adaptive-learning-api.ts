import { apiFetch } from './api';

export type AdaptiveProfile = {
  enabled: boolean;
  mode: 'manual' | 'suggestions';
  preferences: Record<string, unknown>;
  updated_at: string;
};
export type AdaptiveFeedback = {
  id: string;
  signal: 'positive' | 'negative' | 'correction';
  category: string;
  note: string;
  created_at: string;
};
export type AdaptiveSuggestion = {
  category: string;
  action: 'review_preference' | 'reinforce_preference';
  reason: string;
  counts: { positive: number; negative: number; corrections: number };
};

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await apiFetch(path, init);
  if (!response.ok) {
    const body = await response.json().catch(() => ({})) as { detail?: string };
    throw new Error(body.detail || `Request failed (${response.status})`);
  }
  return response.json() as Promise<T>;
}

export function getAdaptiveProfile(): Promise<AdaptiveProfile> {
  return request('/v1/adaptive-learning/profile');
}
export function updateAdaptiveProfile(input: {
  enabled: boolean;
  mode: 'manual' | 'suggestions';
  preferences?: Record<string, unknown>;
}): Promise<AdaptiveProfile> {
  return request('/v1/adaptive-learning/profile', {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(input),
  });
}
export function recordAdaptiveFeedback(input: {
  signal: AdaptiveFeedback['signal'];
  category: string;
  note?: string;
}): Promise<{ item: AdaptiveFeedback }> {
  return request('/v1/adaptive-learning/feedback', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(input),
  });
}
export async function listAdaptiveFeedback(limit = 50): Promise<AdaptiveFeedback[]> {
  const result = await request<{ items: AdaptiveFeedback[] }>(`/v1/adaptive-learning/feedback?limit=${limit}`);
  return result.items;
}
export async function getAdaptiveSuggestions(): Promise<AdaptiveSuggestion[]> {
  const result = await request<{ suggestions: AdaptiveSuggestion[] }>('/v1/adaptive-learning/suggestions');
  return result.suggestions;
}
