import { apiFetch } from './api';

export type MissionStepStatus = 'pending' | 'in_progress' | 'completed' | 'failed' | 'skipped';
export type MissionStatus = 'active' | 'paused' | 'completed' | 'failed';
export interface MissionStep {
  id: string; position: number; title: string; description: string;
  status: MissionStepStatus; result: string; updated_at: string;
}
export interface Mission {
  id: string; title: string; objective: string; status: MissionStatus;
  created_at: string; updated_at: string; progress: number; steps: MissionStep[];
}
async function read<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await apiFetch(path, init);
  if (!response.ok) {
    let detail = '';
    try { const body = await response.json(); detail = body.detail || ''; } catch { /* ignore */ }
    throw new Error(detail || `Mission Planner request failed (${response.status})`);
  }
  return response.json() as Promise<T>;
}
export async function fetchMissions(status = ''): Promise<Mission[]> {
  const query = status ? `?status=${encodeURIComponent(status)}` : '';
  const result = await read<{ items: Mission[] }>(`/v1/mission-planner/missions${query}`);
  return result.items;
}
export async function createMission(input: { title: string; objective: string; steps: Array<{ title: string; description: string }> }): Promise<Mission> {
  const result = await read<{ item: Mission }>('/v1/mission-planner/missions', {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(input),
  });
  return result.item;
}
export async function updateMissionStep(missionId: string, stepId: string, status: MissionStepStatus, result = ''): Promise<Mission> {
  const response = await read<{ item: Mission }>(`/v1/mission-planner/missions/${encodeURIComponent(missionId)}/steps/${encodeURIComponent(stepId)}`, {
    method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ status, result }),
  });
  return response.item;
}
export async function setMissionStatus(missionId: string, status: 'active' | 'paused'): Promise<Mission> {
  const response = await read<{ item: Mission }>(`/v1/mission-planner/missions/${encodeURIComponent(missionId)}/status`, {
    method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ status }),
  });
  return response.item;
}
export async function deleteMission(missionId: string): Promise<void> {
  await read<{ status: string }>(`/v1/mission-planner/missions/${encodeURIComponent(missionId)}`, { method: 'DELETE' });
}
