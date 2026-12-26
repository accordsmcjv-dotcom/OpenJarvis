import type { ModelInfo, SavingsData, ServerInfo } from '../types';
import { SUPABASE_ANON_KEY, SUPABASE_URL } from './supabase';
import { serializeToolCallArguments } from './tool-call';

// ---------------------------------------------------------------------------
// Supabase config
// ---------------------------------------------------------------------------

declare global {
  interface Window {
    __TAURI_INTERNALS__?: unknown;
  }
}

export const isTauri = () => typeof window !== 'undefined' && !!window.__TAURI_INTERNALS__;

export type CloudKeyStatus = Record<string, boolean>;

export async function getCloudKeyStatus(): Promise<CloudKeyStatus> {
  if (!isTauri()) {
    try {
      const res = await apiFetch('/v1/cloud/status');
      if (!res.ok) return {};
      return await res.json();
    } catch {
      return {};
    }
  }
  try {
    const { invoke } = await import('@tauri-apps/api/core');
    const rows = await invoke<Array<{ key: string; set: boolean }>>('get_cloud_key_status');
    return Object.fromEntries(rows.map((row) => [row.key, row.set]));
  } catch (e: any) {
    throw new Error(e?.message ?? e ?? 'Failed to read cloud key status');
  }
}

export async function saveCloudKey(keyName: string, keyValue: string): Promise<void> {
  if (!isTauri()) {
    throw new Error('Cloud API keys can be saved in the desktop app only.');
  }
  try {
    const { invoke } = await import('@tauri-apps/api/core');
    await invoke('save_cloud_key', { keyName, keyValue });
  } catch (e: any) {
    throw new Error(e?.message ?? e ?? 'Failed to save cloud key');
  }
}

// Cached API base URL fetched from the Tauri backend at startup.
// This avoids hardcoding the port — the Rust backend is the single
// source of truth for JARVIS_PORT.
let _tauriApiBase: string | null = null;

/** Pre-fetch the API base URL from the Tauri backend (call once at init). */
export async function initApiBase(): Promise<void> {
  if (!isTauri()) return;
  try {
    const { invoke } = await import('@tauri-apps/api/core');
    _tauriApiBase = await invoke<string>('get_api_base');
  } catch {
    // Command may not exist on older builds; fall through to default.
  }
}

const DESKTOP_API_FALLBACK = 'http://127.0.0.1:8000';

const getSettingsApiUrl = (): string => {
  try {
    const raw = localStorage.getItem('openjarvis-settings');
    if (raw) {
      const parsed = JSON.parse(raw);
      if (parsed.apiUrl) return parsed.apiUrl.replace(/\/+$/, '');
    }
  } catch {}
  return '';
};

export const getBase = (): string => {
  const settingsUrl = getSettingsApiUrl();
  if (settingsUrl) return settingsUrl;
  if (import.meta.env.VITE_API_URL) return import.meta.env.VITE_API_URL;
  if (isTauri()) return _tauriApiBase || DESKTOP_API_FALLBACK;
  return DESKTOP_API_FALLBACK;
};

// Resolve the local server API key (OPENJARVIS_API_KEY). When `jarvis serve`
// is started with a key, AuthMiddleware 401s every /v1 and /api request that
// lacks a Bearer token — so the frontend must send it (#266). Sourced from the
// same settings blob as the API URL, with an optional build-time env override.
// Returns '' when unset, so a keyless local server keeps working unchanged.
export const getApiKey = (): string => {
  try {
    const raw = localStorage.getItem('openjarvis-settings');
    if (raw) {
      const parsed = JSON.parse(raw);
      if (parsed.apiKey) return String(parsed.apiKey);
    }
  } catch {}
  if (import.meta.env.VITE_OPENJARVIS_API_KEY) {
    return import.meta.env.VITE_OPENJARVIS_API_KEY as string;
  }
  return '';
};

// Build request headers with the Bearer Authorization token when a local key
// is configured, merging any caller-supplied headers. Adds no Authorization
// header when no key is set, so keyless local dev is byte-for-byte unchanged.
export const authHeaders = (
  extra: Record<string, string> = {},
): Record<string, string> => {
  const key = getApiKey();
  return key ? { ...extra, Authorization: `Bearer ${key}` } : { ...extra };
};

// Centralized fetch for the local server: prepends getBase() and injects the
// Bearer auth header (when a key is set) on every call. Using this everywhere
// guarantees no /v1 or /api request is sent without auth — the bug in #266 was
// that direct fetch() calls omitted the header and 401'd. `path` is the
// server-relative path (e.g. "/v1/savings").
export const apiFetch = (
  path: string,
  init: RequestInit = {},
): Promise<Response> => {
  const headers = authHeaders(
    (init.headers as Record<string, string> | undefined) ?? {},
  );
  return fetch(`${getBase()}${path}`, { ...init, headers });
};

async function tauriInvoke<T>(command: string, args: Record<string, unknown> = {}): Promise<T> {
  const { invoke } = await import('@tauri-apps/api/core');
  const apiUrl = getBase();
  return invoke<T>(command, { apiUrl, ...args });
}

// ---------------------------------------------------------------------------
// Setup status (desktop only)
// ---------------------------------------------------------------------------

export interface SetupStatus {
  phase: string;
  detail: string;
  ollama_ready: boolean;
  server_ready: boolean;
  model_ready: boolean;
  error: string | null;
  source: 'unconfigured' | 'ollama' | 'custom';
  requires_source: boolean;
}

export async function getSetupStatus(): Promise<SetupStatus | null> {
  if (!isTauri()) return null;
  try {
    const { invoke } = await import('@tauri-apps/api/core');
    return await invoke<SetupStatus>('get_setup_status');
  } catch {
    return null;
  }
}

/** Start desktop services after an inference source has been persisted. */
export async function startBackend(): Promise<void> {
  if (!isTauri()) throw new Error('The desktop backend is available in the desktop app only.');
  try {
    const { invoke } = await import('@tauri-apps/api/core');
    await invoke<void>('start_backend');
  } catch (e: any) {
    throw new Error(e?.message ?? e ?? 'Failed to start the desktop backend');
  }
}

/** Stop an in-flight setup and return the desktop to its inert source chooser. */
export async function resetInferenceSource(): Promise<void> {
  if (!isTauri()) throw new Error('Inference setup recovery is available in the desktop app only.');
  try {
    const { invoke } = await import('@tauri-apps/api/core');
    await invoke<void>('reset_inference_source');
  } catch (e: any) {
    throw new Error(e?.message ?? e ?? 'Failed to reset inference setup');
  }
}

// ---------------------------------------------------------------------------
// API functions
// ---------------------------------------------------------------------------

export async function fetchModels(): Promise<ModelInfo[]> {
  if (isTauri()) {
    try {
      const result = await tauriInvoke<{ data?: ModelInfo[] }>('fetch_models');
      return result?.data || [];
    } catch {
      // Fall through to fetch
    }
  }
  const res = await apiFetch(`/v1/models`);
  if (!res.ok) throw new Error(`Failed to fetch models: ${res.status}`);
  const data = await res.json();
  return data.data || [];
}

export async function fetchRecommendedModel(): Promise<{ model: string; reason: string }> {
  const res = await apiFetch(`/v1/recommended-model`);
  if (!res.ok) return { model: '', reason: 'Failed to fetch' };
  return res.json();
}

export async function pullModel(modelName: string): Promise<void> {
  // In Tauri, go through the Rust backend directly (avoids CORS / timeout
  // issues with long model downloads via fetch).
  if (isTauri()) {
    try {
      const { invoke } = await import('@tauri-apps/api/core');
      await invoke('pull_ollama_model', { modelName });
      return;
    } catch (e: any) {
      throw new Error(e?.message || e || 'Download failed');
    }
  }
  const res = await apiFetch(`/v1/models/pull`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ model: modelName }),
  });
  if (!res.ok) {
    const detail = await res.text().catch(() => res.statusText);
    throw new Error(`Failed to pull model: ${detail}`);
  }
}

export async function deleteModel(modelName: string): Promise<void> {
  if (isTauri()) {
    try {
      const { invoke } = await import('@tauri-apps/api/core');
      await invoke('delete_ollama_model', { modelName });
      return;
    } catch (e: any) {
      throw new Error(e?.message || e || 'Delete failed');
    }
  }
  const res = await apiFetch(`/v1/models/${encodeURIComponent(modelName)}`, {
    method: 'DELETE',
  });
  if (!res.ok) {
    const detail = await res.text().catch(() => res.statusText);
    throw new Error(`Failed to delete model: ${detail}`);
  }
}

const _CLOUD_PREFIXES = ['gpt-', 'o1-', 'o3-', 'o4-', 'claude-', 'gemini-', 'openrouter/'];

export async function preloadModel(modelName: string, owner?: string): Promise<void> {
  // Cloud models don't need Ollama preloading
  if (owner === 'litellm' || _CLOUD_PREFIXES.some(p => modelName.startsWith(p))) {
    return;
  }
  // Trigger Ollama to load the model into memory (empty prompt, no generation).
  const ollamaUrl = 'http://127.0.0.1:11434';
  try {
    const res = await fetch(`${ollamaUrl}/api/generate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ model: modelName, prompt: '', keep_alive: '5m' }),
      signal: AbortSignal.timeout(120_000),
    });
    if (!res.ok) throw new Error(`Preload failed: ${res.status}`);
  } catch (e: any) {
    if (e.name === 'TimeoutError') throw new Error('Model load timed out (120s)');
    throw e;
  }
}

export async function fetchSavings(): Promise<SavingsData> {
  const res = await apiFetch(`/v1/savings`);
  if (!res.ok) throw new Error(`Failed to fetch savings: ${res.status}`);
  return res.json();
}

export async function fetchServerInfo(): Promise<ServerInfo> {
  const res = await apiFetch(`/v1/info`);
  if (!res.ok) throw new Error(`Failed to fetch server info: ${res.status}`);
  return res.json();
}

export async function checkHealth(): Promise<boolean> {
  if (isTauri()) {
    try {
      await tauriInvoke('check_health', { apiUrl: getBase() });
      return true;
    } catch {
      return false;
    }
  }
  // In the browser, hit /health relative to the page origin so the request
  // flows through whatever path is already serving the SPA — the Vite
  // proxy in dev, FastAPI's static mount in prod. This avoids the
  // false-negative "Cannot reach backend" banner when getBase() points at
  // an absolute URL the browser can't reach directly.
  //
  // If /health itself fails for any reason (proxy quirk, stale service
  // worker, etc.) fall back to an arbitrary API endpoint we know the rest
  // of the app polls successfully. If THAT also fails we genuinely can't
  // reach the backend.
  const probe = async (url: string): Promise<boolean> => {
    try {
      const res = await fetch(url, { cache: 'no-store' });
      return res.ok;
    } catch {
      return false;
    }
  };
  // In browser mode Vite serves the SPA on a different port than the API.
  // Probe the configured API base first; the relative fallback supports
  // production deployments where both are served from one origin.
  const base = getBase().replace(/\/+$/, '');
  if (base && await probe(`${base}/health`)) return true;
  if (await probe('/health')) return true;
  if (base && await probe(`${base}/v1/connectors`)) return true;
  return probe('/v1/connectors');
}

export async function fetchEnergy(): Promise<unknown> {
  if (isTauri()) {
    try {
      return await tauriInvoke('fetch_energy', { apiUrl: getBase() });
    } catch {}
  }
  const res = await apiFetch(`/v1/telemetry/energy`);
  if (!res.ok) throw new Error(`Failed: ${res.status}`);
  return res.json();
}

export async function fetchTelemetry(): Promise<unknown> {
  if (isTauri()) {
    try {
      return await tauriInvoke('fetch_telemetry', { apiUrl: getBase() });
    } catch {}
  }
  const res = await apiFetch(`/v1/telemetry/stats`);
  if (!res.ok) throw new Error(`Failed: ${res.status}`);
  return res.json();
}

export async function fetchTraces(limit: number = 50): Promise<unknown> {
  if (isTauri()) {
    try {
      return await tauriInvoke('fetch_traces', { apiUrl: getBase(), limit });
    } catch {}
  }
  const res = await apiFetch(`/v1/traces?limit=${limit}`);
  if (!res.ok) throw new Error(`Failed: ${res.status}`);
  return res.json();
}

// ---------------------------------------------------------------------------
// Speech
// ---------------------------------------------------------------------------

export interface TranscriptionResult {
  text: string;
  language: string | null;
  confidence: number | null;
  duration_seconds: number;
}

export interface SpeechHealth {
  available: boolean;
  backend?: string;
  reason?: string;
}

export async function transcribeAudio(audioBlob: Blob, filename = 'recording.webm'): Promise<TranscriptionResult> {
  if (isTauri()) {
    try {
      const buffer = await audioBlob.arrayBuffer();
      return await tauriInvoke<TranscriptionResult>('transcribe_audio', {
        audioData: Array.from(new Uint8Array(buffer)),
        filename,
      });
    } catch (err) {
      const msg = err instanceof Error ? err.message : String(err);
      throw new Error(msg || 'Transcription failed');
    }
  }
  const formData = new FormData();
  formData.append('file', audioBlob, filename);
  const res = await apiFetch(`/v1/speech/transcribe`, {
    method: 'POST',
    body: formData,
  });
  if (!res.ok) {
    let detail = "";
    try {
      const body = await res.json();
      detail = typeof body.detail === 'string' ? body.detail : "";
    } catch {
      // Keep the status-only message below when the body is not JSON.
    }
    throw new Error(detail || `Transcription failed: ${res.status}`);
  }
  return res.json();
}

export interface TtsHealth {
  available: boolean;
  backend?: string;
  voice_id?: string;
  speed?: number;
  reason?: string;
}

export async function synthesizeSpeech(
  text: string,
  opts: { voiceId?: string; speed?: number; signal?: AbortSignal } = {},
): Promise<Blob> {
  const res = await apiFetch(`/v1/speech/synthesize`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text, voice_id: opts.voiceId, speed: opts.speed }),
    signal: opts.signal,
  });
  if (!res.ok) {
    let detail = '';
    try {
      const body = await res.json();
      detail = typeof body.detail === 'string' ? body.detail : '';
    } catch {
      // Keep the status-only message below when the body is not JSON.
    }
    throw new Error(detail || `Speech synthesis failed: ${res.status}`);
  }
  return res.blob();
}

export async function fetchTtsHealth(): Promise<TtsHealth> {
  const res = await apiFetch(`/v1/speech/tts/health`);
  if (!res.ok) return { available: false };
  return res.json();
}

export async function fetchSpeechHealth(): Promise<SpeechHealth> {
  if (isTauri()) {
    try {
      return await tauriInvoke<SpeechHealth>('speech_health');
    } catch {
      return { available: false };
    }
  }
  const res = await apiFetch(`/v1/speech/health`);
  if (!res.ok) return { available: false };
  return res.json();
}

// ---------------------------------------------------------------------------
// Agent Manager
// ---------------------------------------------------------------------------

export interface ManagedAgentConfig extends Record<string, unknown> {
  schedule_type?: string;
  schedule_value?: string | number;
}

export interface ManagedAgent {
  id: string;
  name: string;
  agent_type: string;
  config: ManagedAgentConfig;
  status: 'idle' | 'running' | 'paused' | 'error' | 'archived' | 'needs_attention' | 'budget_exceeded' | 'stalled';
  summary_memory: string;
  created_at: number;
  updated_at: number;
  // Runtime stats
  total_runs?: number;
  total_cost?: number;
  total_tokens?: number;
  input_tokens?: number;
  output_tokens?: number;
  last_run_at?: number | null;
  // Budget
  budget?: number;
  // Learning
  learning_enabled?: boolean;
  // Live progress
  current_activity?: string;
}

export interface AgentTask {
  id: string;
  agent_id: string;
  description: string;
  status: 'pending' | 'active' | 'completed' | 'failed';
  progress: Record<string, unknown>;
  findings: unknown[];
  created_at: number;
}

export interface ChannelBinding {
  id: string;
  agent_id: string;
  channel_type: string;
  config: Record<string, unknown>;
  session_id: string;
  routing_mode: string;
}

export interface AgentTemplate {
  id: string;
  name: string;
  description: string;
  source: 'built-in' | 'user';
  agent_type: string;
  [key: string]: unknown;
}

export interface PersistedToolCall {
  tool: string;
  arguments: string;
  result?: string;
  success?: boolean;
  latency?: number;
}

export interface AgentMessage {
  id: string;
  agent_id: string;
  direction: 'user_to_agent' | 'agent_to_user';
  content: string;
  mode: 'immediate' | 'queued';
  status: 'pending' | 'delivered' | 'responded';
  created_at: number;
  tool_calls?: PersistedToolCall[] | null;
}

export async function fetchManagedAgents(): Promise<ManagedAgent[]> {
  const res = await apiFetch(`/v1/managed-agents`);
  if (!res.ok) throw new Error(`Failed: ${res.status}`);
  const data = await res.json();
  return data.agents || [];
}

export async function fetchManagedAgent(agentId: string): Promise<ManagedAgent> {
  const res = await apiFetch(`/v1/managed-agents/${agentId}`);
  if (!res.ok) throw new Error(`Failed: ${res.status}`);
  return res.json();
}

export async function createManagedAgent(body: {
  name: string;
  agent_type?: string;
  template_id?: string;
  config?: Record<string, unknown>;
}): Promise<ManagedAgent> {
  const res = await apiFetch(`/v1/managed-agents`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
  if (!res.ok) throw new Error(`Failed: ${res.status}`);
  return res.json();
}

export async function updateManagedAgent(
  agentId: string,
  body: Partial<{ name: string; agent_type: string; config: Record<string, unknown> }>,
): Promise<ManagedAgent> {
  const res = await apiFetch(`/v1/managed-agents/${agentId}`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
  if (!res.ok) throw new Error(`Failed: ${res.status}`);
  return res.json();
}

export async function deleteManagedAgent(agentId: string): Promise<void> {
  const res = await apiFetch(`/v1/managed-agents/${agentId}`, { method: 'DELETE' });
  if (!res.ok) throw new Error(`Failed: ${res.status}`);
}

export async function pauseManagedAgent(agentId: string): Promise<void> {
  const res = await apiFetch(`/v1/managed-agents/${agentId}/pause`, { method: 'POST' });
  if (!res.ok) throw new Error(`Failed: ${res.status}`);
}

export async function resumeManagedAgent(agentId: string): Promise<void> {
  const res = await apiFetch(`/v1/managed-agents/${agentId}/resume`, { method: 'POST' });
  if (!res.ok) throw new Error(`Failed: ${res.status}`);
}

export async function fetchAgentTasks(agentId: string): Promise<AgentTask[]> {
  const res = await apiFetch(`/v1/managed-agents/${agentId}/tasks`);
  if (!res.ok) throw new Error(`Failed: ${res.status}`);
  const data = await res.json();
  return data.tasks || [];
}

export async function createAgentTask(agentId: string, description: string): Promise<AgentTask> {
  const res = await apiFetch(`/v1/managed-agents/${agentId}/tasks`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ description }),
  });
  if (!res.ok) throw new Error(`Failed: ${res.status}`);
  return res.json();
}

export async function fetchAgentChannels(agentId: string): Promise<ChannelBinding[]> {
  const res = await apiFetch(`/v1/managed-agents/${agentId}/channels`);
  if (!res.ok) throw new Error(`Failed: ${res.status}`);
  const data = await res.json();
  return data.bindings || [];
}

export interface TelegramConnectorStatus {
  configured: boolean;
  transport: 'long_polling' | string;
  public_webhook_required: boolean;
}

export async function fetchTelegramStatus(): Promise<TelegramConnectorStatus> {
  const res = await apiFetch('/v1/telegram/status');
  if (!res.ok) throw new Error(`Telegram status failed: ${res.status}`);
  return res.json();
}

export async function saveTelegramBotToken(botToken: string): Promise<void> {
  const res = await apiFetch('/v1/telegram/credentials', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ bot_token: botToken }),
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(body.detail || `Telegram credential save failed: ${res.status}`);
  }
}

export async function sendTelegramMessage(chatId: string, text: string): Promise<void> {
  const res = await apiFetch('/v1/telegram/send', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ chat_id: chatId, text }),
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(body.detail || `Telegram send failed: ${res.status}`);
  }
}

export async function bindAgentChannel(
  agentId: string,
  channelType: string,
  config?: Record<string, unknown>,
): Promise<ChannelBinding> {
  const res = await fetch(
    `${getBase()}/v1/managed-agents/${agentId}/channels`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        channel_type: channelType,
        config: config || {},
        routing_mode: 'dedicated',
      }),
    },
  );
  if (!res.ok) throw new Error(`Failed: ${res.status}`);
  return res.json();
}

export async function unbindAgentChannel(
  agentId: string,
  bindingId: string,
): Promise<void> {
  const res = await fetch(
    `${getBase()}/v1/managed-agents/${agentId}/channels/${bindingId}`,
    { method: 'DELETE' },
  );
  if (!res.ok) throw new Error(`Failed: ${res.status}`);
}

// -- SendBlue auto-setup helpers ------------------------------------------

export async function sendblueVerify(
  apiKeyId: string,
  apiSecretKey: string,
): Promise<{ valid: boolean; numbers: string[]; raw: unknown }> {
  const res = await apiFetch(`/v1/channels/sendblue/verify`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ api_key_id: apiKeyId, api_secret_key: apiSecretKey }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || `Verification failed: ${res.status}`);
  }
  return res.json();
}

export async function sendblueRegisterWebhook(
  apiKeyId: string,
  apiSecretKey: string,
  webhookUrl: string,
): Promise<{ registered: boolean; status: number }> {
  const res = await apiFetch(`/v1/channels/sendblue/register-webhook`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      api_key_id: apiKeyId,
      api_secret_key: apiSecretKey,
      webhook_url: webhookUrl,
    }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || `Webhook registration failed: ${res.status}`);
  }
  return res.json();
}

export async function sendblueTest(
  apiKeyId: string,
  apiSecretKey: string,
  fromNumber: string,
  toNumber: string,
): Promise<{ sent: boolean; status: number }> {
  const res = await apiFetch(`/v1/channels/sendblue/test`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      api_key_id: apiKeyId,
      api_secret_key: apiSecretKey,
      from_number: fromNumber,
      to_number: toNumber,
    }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || `Test message failed: ${res.status}`);
  }
  return res.json();
}

export async function sendblueHealth(): Promise<{ channel_connected: boolean; bridge_wired: boolean; ready: boolean }> {
  const res = await apiFetch(`/v1/channels/sendblue/health`);
  if (!res.ok) return { channel_connected: false, bridge_wired: false, ready: false };
  return res.json();
}

export async function fetchTemplates(): Promise<AgentTemplate[]> {
  const res = await apiFetch(`/v1/templates`);
  if (!res.ok) throw new Error(`Failed: ${res.status}`);
  const data = await res.json();
  return data.templates || [];
}

export async function runManagedAgent(agentId: string): Promise<void> {
  const res = await apiFetch(`/v1/managed-agents/${agentId}/run`, { method: 'POST' });
  if (!res.ok) {
    const body = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(body.detail || `Failed: ${res.status}`);
  }
}

export async function recoverManagedAgent(agentId: string): Promise<{ recovered: boolean; checkpoint: unknown }> {
  const res = await apiFetch(`/v1/managed-agents/${agentId}/recover`, { method: 'POST' });
  if (!res.ok) {
    const body = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(body.detail || `Failed: ${res.status}`);
  }
  return res.json();
}

export async function fetchAgentState(agentId: string): Promise<{
  agent: ManagedAgent;
  tasks: AgentTask[];
  channels: ChannelBinding[];
  messages: AgentMessage[];
  checkpoint: unknown;
}> {
  const res = await apiFetch(`/v1/managed-agents/${agentId}/state`);
  if (!res.ok) throw new Error(`Failed: ${res.status}`);
  return res.json();
}

export interface AgentToolCallStart {
  tool: string;
  arguments: string;
}

export interface AgentToolCallEnd {
  tool: string;
  success: boolean;
  latency: number;
  result?: string;
}

export async function sendAgentMessage(
  agentId: string,
  content: string,
  mode: 'immediate' | 'queued' = 'queued',
  callbacks?: {
    onProgress?: (label: string) => void;
    onContentDelta?: (delta: string, fullContent: string) => void;
    onToolCallStart?: (info: AgentToolCallStart) => void;
    onToolCallEnd?: (info: AgentToolCallEnd) => void;
    onDone?: (fullContent: string, usage?: Record<string, number>, telemetry?: Record<string, unknown>) => void;
  },
): Promise<AgentMessage> {
  const res = await apiFetch(`/v1/managed-agents/${agentId}/messages`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ content, mode, stream: true }),
  });
  if (!res.ok) throw new Error(`Failed: ${res.status}`);

  // If streaming, consume the SSE response so the agent runs
  const contentType = res.headers.get('content-type') || '';
  if (contentType.includes('text/event-stream') && res.body) {
    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let fullContent = '';
    let buffer = '';
    let lastUsage: Record<string, number> | undefined;
    let lastTelemetry: Record<string, unknown> | undefined;
    let currentEvent: string | undefined;
    try {
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        buffer = lines.pop() || '';
        for (const line of lines) {
          if (line.startsWith('event: ')) {
            currentEvent = line.slice(7).trim();
            continue;
          }
          if (!line.startsWith('data: ')) {
            if (line.trim() === '') currentEvent = undefined;
            continue;
          }
          const data = line.slice(6);
          if (data === '[DONE]') {
            currentEvent = undefined;
            continue;
          }
          const evName = currentEvent;
          currentEvent = undefined;

          if (evName === 'tool_call_start') {
            try {
              const parsed = JSON.parse(data);
              callbacks?.onToolCallStart?.({
                tool: parsed.tool,
                arguments: serializeToolCallArguments(parsed.arguments),
              });
            } catch {
              /* skip */
            }
            continue;
          }
          if (evName === 'tool_call_end') {
            try {
              const parsed = JSON.parse(data);
              callbacks?.onToolCallEnd?.({
                tool: parsed.tool,
                success: !!parsed.success,
                latency: typeof parsed.latency === 'number' ? parsed.latency : 0,
                result: parsed.result,
              });
            } catch {
              /* skip */
            }
            continue;
          }

          try {
            const chunk = JSON.parse(data);
            // Deep-research branch still uses tool_progress in a data chunk
            const toolProgress = chunk.choices?.[0]?.tool_progress;
            if (toolProgress) {
              callbacks?.onProgress?.(toolProgress);
            }
            const delta = chunk.choices?.[0]?.delta?.content || '';
            if (delta) {
              fullContent += delta;
              callbacks?.onContentDelta?.(delta, fullContent);
            }
            if (chunk.usage) lastUsage = chunk.usage;
            if (chunk.telemetry) lastTelemetry = chunk.telemetry;
          } catch {
            /* skip malformed chunks */
          }
        }
      }
    } catch { /* stream ended */ }

    callbacks?.onDone?.(fullContent, lastUsage, lastTelemetry);

    return {
      id: '',
      agent_id: agentId,
      direction: 'agent_to_user',
      content: fullContent,
      mode,
      status: 'delivered',
      created_at: Date.now() / 1000,
    };
  }

  return res.json();
}

/**
 * Ask the agent a question by triggering an ad-hoc run.
 *
 * Posts the question as an `immediate`, non-streamed message — the backend
 * stores it and spawns a real agent tick (`execute_tick`) that consumes it as
 * the run's input (tools, trace, and all), rather than a raw one-shot chat.
 * Returns immediately with the stored user message; progress is observed via
 * the `/v1/agents/events` WebSocket and the resulting trace.
 */
export async function askAgent(agentId: string, content: string): Promise<AgentMessage> {
  const res = await apiFetch(`/v1/managed-agents/${agentId}/messages`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ content, mode: 'immediate', stream: false }),
  });
  if (!res.ok) throw new Error(`Failed: ${res.status}`);
  return res.json();
}

export async function fetchAgentMessages(agentId: string): Promise<AgentMessage[]> {
  const res = await apiFetch(`/v1/managed-agents/${agentId}/messages`);
  if (!res.ok) throw new Error(`Failed: ${res.status}`);
  const data = await res.json();
  return data.messages || [];
}

export async function fetchErrorAgents(): Promise<ManagedAgent[]> {
  const res = await apiFetch(`/v1/agents/errors`);
  if (!res.ok) throw new Error(`Failed: ${res.status}`);
  const data = await res.json();
  return data.agents || [];
}

// ---------------------------------------------------------------------------
// Agent Learning + Traces
// ---------------------------------------------------------------------------

export interface LearningLogEntry {
  id: string;
  agent_id: string;
  event_type: string;
  description: string;
  data: Record<string, unknown>;
  created_at: number;
}

export interface AgentTrace {
  id: string;
  outcome: string;
  duration: number;
  started_at: number;
  steps: number;
  error_message?: string;
  metadata?: Record<string, unknown>;
}

export interface ToolInfo {
  name: string;
  description: string;
  category: string;
  source: 'tool' | 'channel';
  requires_credentials: boolean;
  credential_keys: string[];
  configured: boolean;
}

export async function fetchAvailableTools(): Promise<ToolInfo[]> {
  const res = await apiFetch(`/v1/tools`);
  if (!res.ok) throw new Error(`Failed: ${res.status}`);
  const data = await res.json();
  return data.tools || [];
}

export async function saveToolCredentials(
  toolName: string,
  credentials: Record<string, string>,
): Promise<void> {
  const res = await apiFetch(`/v1/tools/${toolName}/credentials`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(credentials),
  });
  if (!res.ok) throw new Error(`Failed: ${res.status}`);
}

export async function fetchToolCredentialStatus(
  toolName: string,
): Promise<Record<string, boolean>> {
  const res = await apiFetch(`/v1/tools/${toolName}/credentials/status`);
  if (!res.ok) throw new Error(`Failed: ${res.status}`);
  return await res.json();
}

export async function deleteToolCredential(
  toolName: string,
  keyName: string,
): Promise<void> {
  const res = await apiFetch(
    `/v1/tools/${encodeURIComponent(toolName)}/credentials/${encodeURIComponent(keyName)}`,
    { method: 'DELETE' },
  );
  if (!res.ok) throw new Error(`Failed: ${res.status}`);
}

export interface AgentTraceDetail {
  id: string;
  agent: string;
  outcome: string;
  duration: number;
  started_at: number;
  steps: Array<{
    step_type: string;
    input: unknown;
    output: string;
    duration: number;
    metadata: Record<string, unknown>;
  }>;
}

export async function fetchLearningLog(agentId: string): Promise<LearningLogEntry[]> {
  const res = await apiFetch(`/v1/managed-agents/${agentId}/learning`);
  if (!res.ok) throw new Error(`Failed: ${res.status}`);
  const data = await res.json();
  return data.learning_log || [];
}

export async function triggerLearning(agentId: string): Promise<void> {
  const res = await apiFetch(`/v1/managed-agents/${agentId}/learning/run`, { method: 'POST' });
  if (!res.ok) throw new Error(`Failed: ${res.status}`);
}

export async function fetchAgentTraces(agentId: string, limit = 20): Promise<AgentTrace[]> {
  const res = await apiFetch(`/v1/managed-agents/${agentId}/traces?limit=${limit}`);
  if (!res.ok) throw new Error(`Failed: ${res.status}`);
  const data = await res.json();
  return data.traces || [];
}

export async function fetchAgentTrace(agentId: string, traceId: string): Promise<AgentTraceDetail> {
  const res = await apiFetch(`/v1/managed-agents/${agentId}/traces/${traceId}`);
  if (!res.ok) throw new Error(`Failed: ${res.status}`);
  return res.json();
}

// ---------------------------------------------------------------------------
// Leaderboard savings submission (Supabase)
// ---------------------------------------------------------------------------

export interface SavingsSubmission {
  anon_id: string;
  display_name: string;
  email: string;
  total_calls: number;
  total_tokens: number;
  dollar_savings: number;
  energy_wh_saved: number;
  flops_saved: number;
  token_counting_version?: number;
}

export async function submitSavings(data: SavingsSubmission): Promise<boolean> {
  if (!SUPABASE_URL || !SUPABASE_ANON_KEY) return false;
  try {
    const res = await fetch(
      `${SUPABASE_URL}/rest/v1/savings_entries?on_conflict=anon_id`,
      {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          apikey: SUPABASE_ANON_KEY,
          Authorization: `Bearer ${SUPABASE_ANON_KEY}`,
          Prefer: 'resolution=merge-duplicates',
        },
        body: JSON.stringify(data),
      },
    );
    return res.ok || res.status === 201 || res.status === 200;
  } catch {
    return false;
  }
}

// ---------------------------------------------------------------------------
// Memory
// ---------------------------------------------------------------------------

export interface MemorySearchResult {
  content: string;
  score: number;
  metadata: Record<string, unknown>;
}

export interface MemoryStats {
  entries: number;
  backend: string;
  [key: string]: unknown;
}

export interface MemoryConfig {
  backend: string;
  // Set by the server when the native `openjarvis_rust` extension is missing,
  // so the UI can show the real cause instead of a healthy-looking config.
  available?: boolean;
  detail?: string | null;
  context_from_memory: boolean;
  context_top_k: number;
  context_min_score: number;
  context_max_tokens: number;
}

/**
 * Extract the server's `detail` message from a failed JSON response so the UI
 * surfaces the real cause (e.g. "openjarvis_rust extension is not installed")
 * instead of a blanket fallback string (#502).
 */
async function memoryErrorDetail(res: Response, fallback: string): Promise<string> {
  try {
    const data = await res.json();
    if (data && typeof data.detail === 'string' && data.detail) return data.detail;
  } catch {
    // Non-JSON body — fall through to the generic message below.
  }
  return fallback;
}

export async function getMemoryStats(): Promise<MemoryStats> {
  let res: Response;
  try {
    res = await apiFetch(`/v1/memory/stats`);
  } catch {
    throw new Error('Could not reach the OpenJarvis API. Check the server status and API URL, then retry.');
  }
  if (!res.ok) {
    const detail = await memoryErrorDetail(res, 'Memory status request failed');
    throw new Error(`${detail} (HTTP ${res.status})`);
  }
  return res.json();
}

export async function searchMemory(query: string, topK: number = 5): Promise<MemorySearchResult[]> {
  const res = await apiFetch(`/v1/memory/search`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ query, top_k: topK }),
  });
  if (!res.ok) throw new Error('Failed to search memory');
  const data = await res.json();
  return data.results;
}

export async function storeMemory(content: string, metadata?: Record<string, unknown>): Promise<void> {
  const res = await apiFetch(`/v1/memory/store`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ content, metadata }),
  });
  if (!res.ok) throw new Error(await memoryErrorDetail(res, 'Failed to store memory'));
}

export async function indexMemoryPath(path: string): Promise<{ chunks_indexed: number; note?: string }> {
  const res = await apiFetch(`/v1/memory/index`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ path }),
  });
  if (!res.ok) throw new Error(await memoryErrorDetail(res, 'Failed to index path'));
  return res.json();
}

export async function getMemoryConfig(): Promise<MemoryConfig> {
  const res = await apiFetch(`/v1/memory/config`);
  if (!res.ok) throw new Error('Failed to fetch memory config');
  return res.json();
}

// ---------------------------------------------------------------------------
// Approvals
// ---------------------------------------------------------------------------

export interface PendingApproval {
  id: string;
  action_type: string;
  description: string;
  payload: Record<string, unknown>;
  permission_key: string;
  tier: 'trivial' | 'low' | 'medium' | 'high';
  status: string;
  created_at: string;
  expires_at: string;
}

export async function fetchPendingApprovals(): Promise<PendingApproval[]> {
  const res = await apiFetch(`/v1/approvals/pending`);
  if (!res.ok) throw new Error(`Failed: ${res.status}`);
  const data = await res.json();
  return data.actions || [];
}

export async function approveAction(actionId: string): Promise<void> {
  const res = await apiFetch(`/v1/approvals/${actionId}/approve`, { method: 'POST' });
  const data = await res.json().catch(() => ({}));
  if (!res.ok || data.success === false || data.status === 'failed') {
    const detail = typeof data.error === 'string'
      ? data.error
      : typeof data.result?.error === 'string'
      ? data.result.error
      : `HTTP ${res.status}`;
    throw new Error(detail);
  }
}

export async function denyAction(actionId: string): Promise<void> {
  const res = await apiFetch(`/v1/approvals/${actionId}/deny`, { method: 'POST' });
  const data = await res.json().catch(() => ({}));
  if (!res.ok || data.success === false || data.status === 'failed') {
    const detail = typeof data.error === 'string'
      ? data.error
      : typeof data.result?.error === 'string'
      ? data.result.error
      : `HTTP ${res.status}`;
    throw new Error(detail);
  }
}

// ---------------------------------------------------------------------------
// Inference source (desktop only)
// ---------------------------------------------------------------------------

export type InferenceSource = {
  kind: 'ollama' | 'custom';
  model?: string;
  host?: string;
  engine?: string;
};

export async function getInferenceSource(): Promise<InferenceSource> {
  if (isTauri()) {
    try {
      const { invoke } = await import('@tauri-apps/api/core');
      return await invoke<InferenceSource>('get_inference_source');
    } catch (e: any) {
      throw new Error(e?.message ?? e ?? 'Failed to read inference source');
    }
  }
  return { kind: 'ollama' };
}

export async function setInferenceSource(
  src: InferenceSource & { apiKey?: string },
  options: { pending?: boolean } = {},
): Promise<void> {
  if (!isTauri()) throw new Error('Inference source is configurable in the desktop app only.');
  try {
    const { invoke } = await import('@tauri-apps/api/core');
    await invoke<void>('set_inference_source', {
      kind: src.kind,
      model: src.model ?? null,
      host: src.host ?? null,
      engine: src.engine ?? null,
      apiKey: src.apiKey ?? null,
      pending: options.pending ?? null,
    });
  } catch (e: any) {
    // Surface the backend's actionable error strings (e.g. "A server URL is
    // required…", "Could not store the API key…") as proper Error instances.
    throw new Error(e?.message ?? e ?? 'Failed to save inference source');
  }
}

/** Stage a first-run choice; Rust confirms it only after backend readiness. */
export const stageInferenceSource = (
  src: InferenceSource & { apiKey?: string },
): Promise<void> => setInferenceSource(src, { pending: true });


// ---------------------------------------------------------------------------
// SHIVAM Smart Notes API
// ---------------------------------------------------------------------------
export interface SmartNote {
  id: string;
  title: string;
  content: string;
  created_at: string;
  updated_at: string;
}

export async function fetchNotes(query = ""): Promise<SmartNote[]> {
  const params = query.trim() ? `?q=${encodeURIComponent(query.trim())}` : "";
  const res = await apiFetch(`/v1/notes${params}`);
  if (!res.ok) throw new Error(`Notes fetch failed: ${res.status}`);
  const data = await res.json();
  return Array.isArray(data.notes) ? data.notes : [];
}

export async function createNote(title: string, content: string): Promise<SmartNote> {
  const res = await apiFetch("/v1/notes", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ title, content }),
  });
  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    throw new Error(data.error || "नोंद जतन करता आली नाही");
  }
  return (await res.json()).note;
}

export async function updateNote(id: string, title: string, content: string): Promise<SmartNote> {
  const res = await apiFetch(`/v1/notes/${encodeURIComponent(id)}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ title, content }),
  });
  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    throw new Error(data.error || "नोंद बदलता आली नाही");
  }
  return (await res.json()).note;
}

export async function deleteNote(id: string): Promise<void> {
  const res = await apiFetch(`/v1/notes/${encodeURIComponent(id)}`, {
    method: "DELETE",
  });
  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    throw new Error(data.error || "नोंद हटवता आली नाही");
  }
}

export interface DailyBriefingTask {
  task: string;
  done: boolean;
}

export interface DailyBriefingReminder {
  id: string;
  text: string;
  due: number;
  due_at: string;
  repeat: 'daily' | 'weekly' | null;
  overdue: boolean;
}

export interface DailyBriefing {
  generated_at: string;
  tasks: {
    total: number;
    pending: number;
    completed: number;
    items: DailyBriefingTask[];
  };
  reminders: {
    total: number;
    items: DailyBriefingReminder[];
  };
}

export async function fetchDailyBriefing(): Promise<DailyBriefing> {
  const res = await apiFetch('/v1/daily-briefing');
  if (!res.ok) throw new Error(`Daily Briefing fetch failed: ${res.status}`);
  return res.json();
}


export interface PriorityItem {
  type: "task" | "reminder";
  title: string;
  priority: "urgent" | "high" | "normal";
  reason: string;
  due_at: string | null;
}

export interface PriorityBriefing {
  generated_at: string;
  urgent: number;
  high: number;
  total: number;
  items: PriorityItem[];
}

export async function fetchPriorityBriefing(): Promise<PriorityBriefing> {
  const res = await apiFetch("/v1/priority");
  if (!res.ok) throw new Error(`Priority fetch failed: ${res.status}`);
  return res.json();
}

export interface ProactiveSuggestion {
  success: boolean;
  generated_at: string;
  count: number;
  approval_required: boolean;
  suggestions: Array<{ kind: string; title: string; action: string }>;
}

export async function fetchProactiveSuggestions(): Promise<ProactiveSuggestion> {
  return apiFetch("/v1/proactive-suggestions").then(response => response.json() as Promise<ProactiveSuggestion>);
}

export async function createSmartReply(message: string, tone = "polite"): Promise<{ success: boolean; draft: string; sent: boolean }> {
  const res = await apiFetch("/v1/smart-reply", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message, tone }),
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || "मसुदा तयार करता आला नाही");
  return data;
}

export interface SmartRecallResult {
  success: boolean;
  query: string;
  notes_count: number;
  notes: Array<Record<string, unknown>>;
  memory_count: number;
  memories: Array<Record<string, unknown>>;
}

export async function fetchSmartRecall(query: string): Promise<SmartRecallResult> {
  return apiFetch(`/v1/smart-recall?q=${encodeURIComponent(query)}`).then(response => response.json() as Promise<SmartRecallResult>);
}

export interface NightReview {
  generated_at: string;
  tasks: { pending_count: number; pending: string[]; completed_total: number; completion_dates_available: boolean };
  notes: { today_count: number; items: { title: string; text: string }[] };
  tomorrow_reminders: { count: number; items: { text: string; due_at: string }[] };
}

export async function fetchNightReview(): Promise<NightReview> {
  const res = await apiFetch("/v1/night-review");
  if (!res.ok) throw new Error(`Night Review failed: ${res.status}`);
  return res.json();
}

export interface SiteVisit {
  id: string; title: string; site: string; visit_date: string;
  observations: string; next_action: string; created_at: string; updated_at: string;
}

export async function fetchSiteVisits(query = ""): Promise<SiteVisit[]> {
  const params = query.trim() ? `?q=${encodeURIComponent(query.trim())}` : "";
  const res = await apiFetch(`/v1/site-visits${params}`);
  if (!res.ok) throw new Error(`Site visits fetch failed: ${res.status}`);
  const data = await res.json();
  return Array.isArray(data.visits) ? data.visits : [];
}

export async function createSiteVisit(input: {
  title: string; site: string; visit_date: string;
  observations: string; next_action: string;
}): Promise<SiteVisit> {
  const res = await apiFetch("/v1/site-visits", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(input),
  });
  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    throw new Error(data.error || "साइट व्हिजिट नोंद जतन करता आली नाही.");
  }
  return (await res.json()).visit;
}

export interface GovernmentSchemeSearch {
  query: string;
  answer: string;
  sources: Array<{ title: string; url: string; content: string }>;
  notice: string;
}

export async function searchGovernmentSchemes(query: string): Promise<GovernmentSchemeSearch> {
  const res = await apiFetch("/v1/government-schemes/search", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ query }),
  });
  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    throw new Error(data.error || "सरकारी योजना शोधता आली नाही.");
  }
  return res.json();
}


export interface SmartActionSuggestion {
  kind: "task" | "reminder";
  title: string;
  suggestion: string;
  due_at?: string;
  approval_required: boolean;
}

export async function fetchSmartActions(): Promise<{ suggestions: SmartActionSuggestion[] }> {
  const res = await apiFetch('/v1/smart-actions');
  if (!res.ok) throw new Error(`Smart actions failed: ${res.status}`);
  return res.json();
}

export async function saveDecisionMemory(decision: string, confirmed: boolean): Promise<{ success: boolean }> {
  const res = await apiFetch('/v1/decision-memory', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ decision, confirmed }),
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || 'निर्णय जतन करता आला नाही.');
  return data;
}

export async function actOnReminder(id: string, text: string, due: number, action: "complete" | "5" | "10" | "15" | "30" | "tomorrow"): Promise<{ success: boolean; message: string }> {
  const res = await apiFetch('/v1/reminders/action', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ id, text, due, action }),
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || 'आठवणीवर कृती करता आली नाही.');
  return data;
}

export interface SelfHealthCheck { name: string; status: "ok" | "warning" | "info"; detail: string; free_mb?: number; }
export interface SelfHealthStatus { generated_at: string; status: "ok" | "warning"; warning_count: number; checks: SelfHealthCheck[]; }
export async function fetchSelfHealth(): Promise<SelfHealthStatus> {
  const res = await apiFetch("/v1/self-health");
  if (!res.ok) throw new Error("Health माहिती मिळाली नाही.");
  return res.json();
}
export interface AttentionItem { type: "task" | "reminder" | "approval"; title: string; level: "urgent" | "high" | "normal"; reason: string; due_at?: string; }
export interface AttentionFilterResult { generated_at: string; urgent: number; high: number; total: number; items: AttentionItem[]; }
export async function fetchAttentionFilter(): Promise<AttentionFilterResult> {
  const res = await apiFetch("/v1/attention-filter");
  if (!res.ok) throw new Error("Attention माहिती मिळाली नाही.");
  return res.json();
}

export interface TimeOptimizerSuggestion {
  title: string; reminder_text: string; current_due: string; suggested_due: string;
  reason: string; requires_confirmation: boolean;
}
export interface TimeOptimizerResult {
  generated_at: string; suggestions: TimeOptimizerSuggestion[];
  conflicts: Array<{ first: string; second: string; time: string; reason: string }>;
  automatic_reschedule: boolean;
}
export async function fetchTimeOptimizer(): Promise<TimeOptimizerResult> {
  const res = await apiFetch("/v1/time-optimizer");
  if (!res.ok) throw new Error("वेळ नियोजन माहिती मिळाली नाही.");
  return res.json();
}
export async function rescheduleOptimizedReminder(input: {
  text: string; old_due: number; new_due: number; confirmed: boolean;
}): Promise<{ success: boolean; message: string }> {
  const res = await apiFetch("/v1/time-optimizer/reschedule", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify(input),
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || "वेळ बदलता आली नाही.");
  return data;
}
export interface KnowledgeGraphResult {
  success: boolean;
  nodes: Array<{ id: string; type: string; label: string; source: string }>;
  edges: Array<{ from: string; to: string; relation: string }>;
  node_count: number; edge_count: number;
}
export async function fetchKnowledgeGraph(): Promise<KnowledgeGraphResult> {
  const res = await apiFetch("/v1/knowledge-graph");
  if (!res.ok) throw new Error("Knowledge Graph माहिती मिळाली नाही.");
  return res.json();
}
export async function saveKnowledgeGraphLink(input: {
  from: string; to: string; relation: string; confirmed: boolean;
}): Promise<{ success: boolean }> {
  const res = await apiFetch("/v1/knowledge-graph/link", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify(input),
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || "संबंध जतन करता आला नाही.");
  return data;
}
export interface RiskPredictorResult {
  generated_at: string; risk_count: number; high: number;
  automatic_actions_taken: boolean;
  risks: Array<{ type: string; severity: string; title: string; reason: string; next_action?: string; due_at?: string }>;
}
export async function fetchRiskPredictor(): Promise<RiskPredictorResult> {
  const res = await apiFetch("/v1/risk-predictor");
  if (!res.ok) throw new Error("जोखीम माहिती मिळाली नाही.");
  return res.json();
}


// SHIVAM Batch 28–30: Self Learning, Digital Twin, Deep Research
export interface SelfLearningEntry {
  id: string;
  title: string;
  value: string;
  category: "preference" | "routine" | "workflow";
  created_at: string;
}
export interface SelfLearningResult {
  enabled: boolean;
  entries: SelfLearningEntry[];
  count: number;
}
export interface DigitalTwinResult {
  enabled: boolean;
  entry_count: number;
  categories: Record<string, number>;
  profile?: SelfLearningEntry[];
  generated_at?: string;
  inference?: boolean;
  message?: string;
}
export interface DeepResearchResult {
  success: boolean;
  query: string;
  summary: string;
  findings: Array<{ title: string; summary: string; url: string }>;
  sources: Array<{ title: string; summary: string; url: string }>;
  generated_at: string;
  note: string;
}
export async function fetchSelfLearning(): Promise<SelfLearningResult> {
  const res = await apiFetch("/v1/self-learning");
  if (!res.ok) throw new Error("Self Learning माहिती मिळाली नाही.");
  return res.json();
}
export async function updateSelfLearning(input: {
  action: "enable" | "disable" | "add" | "delete";
  confirmed: boolean;
  title?: string;
  value?: string;
  category?: "preference" | "routine" | "workflow";
  id?: string;
}): Promise<SelfLearningResult> {
  const res = await apiFetch("/v1/self-learning", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify(input),
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || "Self Learning बदलता आले नाही.");
  return data;
}
export async function fetchDigitalTwin(): Promise<DigitalTwinResult> {
  const res = await apiFetch("/v1/digital-twin");
  if (!res.ok) throw new Error("Digital Twin माहिती मिळाली नाही.");
  return res.json();
}
export async function runDeepResearch(query: string, confirmed: boolean): Promise<DeepResearchResult> {
  const res = await apiFetch("/v1/deep-research", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ query, confirmed }),
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || "Deep Research पूर्ण झाले नाही.");
  return data;
}


export interface WorkOrganizerItem { id:number; task:string; priority:"high"|"medium"|"normal"; reason:string; next_step:string; }
export interface WorkOrganizerResult { items:WorkOrganizerItem[]; count:number; read_only:boolean; }
export async function fetchWorkOrganizer():Promise<WorkOrganizerResult> {
  const r=await apiFetch("/v1/work-organizer");
  if(!r.ok) throw new Error("कामांची यादी मिळाली नाही.");
  return r.json();
}
export async function createSmartDocument(input:{format:"word"|"excel";title:string;filename:string;content:string;confirmed:true}) {
  const r=await apiFetch("/v1/documents/create",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(input)});
  const data=await r.json();
  if(!r.ok) throw new Error(data.error||"दस्तऐवज तयार करता आला नाही.");
  return data as {success:boolean;filename:string;download_url:string;message:string};
}


export interface BusinessFollowup {
  id: string; client: string; project: string; due_date: string;
  note: string; status: "pending" | "completed";
  created_at: string; updated_at: string;
}

export async function fetchBusinessFollowups(): Promise<BusinessFollowup[]> {
  const res = await apiFetch("/v1/business-followups");
  if (!res.ok) throw new Error("क्लायंट फॉलो-अप मिळवता आले नाहीत.");
  const data = await res.json();
  return Array.isArray(data.items) ? data.items : [];
}

export async function createBusinessFollowup(input: {
  client: string; project: string; due_date: string; note: string;
}): Promise<BusinessFollowup> {
  const res = await apiFetch("/v1/business-followups", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify(input),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || "फॉलो-अप जतन करता आला नाही.");
  return data.item;
}

export async function completeBusinessFollowup(id: string): Promise<void> {
  const res = await apiFetch("/v1/business-followups", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ action: "complete", id }),
  });
  if (!res.ok) throw new Error("फॉलो-अप पूर्ण करता आला नाही.");
}


// SHIVAM Features 40-42: Email, Calendar, Finance
export async function fetchShivamEmailDrafts() {
 const r=await apiFetch("/v1/email-drafts"); if(!r.ok) throw new Error("ईमेल मसुदे मिळाले नाहीत."); return r.json();
}
export async function saveShivamEmailDraft(input:{to:string;subject:string;body:string}) {
 const r=await apiFetch("/v1/email-drafts",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(input)});
 const d=await r.json(); if(!r.ok) throw new Error(d.error||"ईमेल मसुदा जतन झाला नाही."); return d;
}
export async function fetchShivamCalendar() {
 const r=await apiFetch("/v1/calendar-events"); if(!r.ok) throw new Error("Calendar मिळाले नाही."); return r.json();
}
export async function addShivamCalendarEvent(input:{title:string;date:string;time:string;note:string}) {
 const r=await apiFetch("/v1/calendar-events",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(input)});
 const d=await r.json(); if(!r.ok) throw new Error(d.error||"कार्यक्रम जतन झाला नाही."); return d;
}
export async function fetchShivamFinance() {
 const r=await apiFetch("/v1/finance"); if(!r.ok) throw new Error("आर्थिक माहिती मिळाली नाही."); return r.json();
}
export async function addShivamFinance(input:{type:"income"|"expense";amount:number;category:string;note:string;date:string}) {
 const r=await apiFetch("/v1/finance",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(input)});
 const d=await r.json(); if(!r.ok) throw new Error(d.error||"आर्थिक नोंद जतन झाली नाही."); return d;
}


// SHIVAM Feature 44: Read-only File Manager
export async function fetchShivamFileManager(query="", type="all") {
  const params = new URLSearchParams({query, type});
  const r = await apiFetch(`/v1/file-manager?${params.toString()}`);
  if (!r.ok) throw new Error("फाइल माहिती मिळाली नाही.");
  return r.json();
}


// SHIVAM Feature 43: Smart Travel Planner
export async function fetchShivamTravelPlans() {
  const r = await apiFetch("/v1/travel-plans");
  if (!r.ok) throw new Error("प्रवासाची माहिती मिळाली नाही.");
  return r.json();
}
export async function addShivamTravelPlan(input: {
  origin: string;
  destination: string;
  date: string;
  mode: "car" | "bike" | "bus" | "train" | "flight" | "walk";
  notes: string;
  checklist: string[];
}) {
  const r = await apiFetch("/v1/travel-plans", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(input),
  });
  const d = await r.json();
  if (!r.ok) throw new Error(d.error || "प्रवासाची नोंद जतन झाली नाही.");
  return d;
}

// SHIVAM Feature 48: Smart Workflow & Routine Automation
export type ShivamWorkflowStep = {
  id: string;
  title: string;
  done: boolean;
};

export type ShivamWorkflow = {
  id: string;
  title: string;
  template: string;
  steps: ShivamWorkflowStep[];
  created_at: string;
  updated_at: string;
};

export async function fetchShivamWorkflows(): Promise<{items: ShivamWorkflow[]; count: number}> {
  const r = await apiFetch("/v1/workflows");
  if (!r.ok) throw new Error("Workflow माहिती मिळाली नाही.");
  return r.json();
}

export async function createShivamWorkflow(input: {title: string; template: string; steps: string[]}) {
  const r = await apiFetch("/v1/workflows", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({action: "create", ...input}),
  });
  const d = await r.json();
  if (!r.ok) throw new Error(d.error || "Workflow तयार झाला नाही.");
  return d;
}

export async function updateShivamWorkflowStep(input: {workflow_id: string; step_id: string; done: boolean}) {
  const r = await apiFetch("/v1/workflows", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({action: "update_step", ...input}),
  });
  const d = await r.json();
  if (!r.ok) throw new Error(d.error || "Workflow टप्पा अद्ययावत झाला नाही.");
  return d;
}

export async function deleteShivamWorkflow(workflow_id: string) {
  const r = await apiFetch("/v1/workflows", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({action: "delete", workflow_id}),
  });
  const d = await r.json();
  if (!r.ok) throw new Error(d.error || "Workflow हटवता आला नाही.");
  return d;
}


// ---------------------------------------------------------------------------
// SHIVAM service connectors (OAuth/API-key integrations)
// ---------------------------------------------------------------------------
export interface ServiceConnector {
  id: string;
  name: string;
  auth: string;
  configured: boolean;
  setup_required: boolean;
}
export async function fetchServiceConnectors(): Promise<ServiceConnector[]> {
  const res = await apiFetch('/v1/connectors');
  if (!res.ok) throw new Error(`Connector list failed: ${res.status}`);
  const data = await res.json();
  return data.connectors || [];
}
export async function startServiceConnectorOAuth(id: string): Promise<string> {
  const redirect_uri = `${getBase()}/v1/connectors/${encodeURIComponent(id)}/oauth/callback`;
  const res = await apiFetch(`/v1/connectors/${encodeURIComponent(id)}/oauth/start`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ redirect_uri }),
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || 'OAuth setup failed');
  return data.authorization_url;
}
export async function saveServiceConnectorCredentials(id: string, credentials: Record<string, string>): Promise<void> {
  const res = await apiFetch(`/v1/connectors/${encodeURIComponent(id)}/credentials`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(credentials),
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || 'Credential save failed');
}
export async function testServiceConnector(id: string): Promise<{ success: boolean; status_code?: number; detail?: string }> {
  const res = await apiFetch(`/v1/connectors/${encodeURIComponent(id)}/test`, { method: 'POST' });
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || 'Connection test failed');
  return data;
}
export interface GoogleMapsGeocodeResult {
  success: boolean;
  formatted_address: string;
  latitude: number;
  longitude: number;
  place_id?: string;
  maps_url: string;
}
export async function geocodeGoogleMapsAddress(address: string): Promise<GoogleMapsGeocodeResult> {
  const res = await apiFetch('/v1/connectors/google_maps/geocode', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ address }),
  });
  const data = await res.json();
  if (!res.ok || !data.success) throw new Error(data.detail || 'Google Maps पत्ता शोधता आला नाही.');
  return data as GoogleMapsGeocodeResult;
}
export interface GoogleMapsDirectionsResult {
  origin: string; destination: string; distance: string; duration: string; summary: string;
  steps: Array<{instruction:string;distance:string;duration:string}>; maps_url: string; mode: string;
}
export async function getGoogleMapsDirections(origin: string, destination: string, mode = 'driving'): Promise<GoogleMapsDirectionsResult> {
  const res = await apiFetch('/v1/connectors/google_maps/directions', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ origin, destination, mode }),
  });
  const data = await res.json();
  if (!res.ok || !data.success) throw new Error(data.detail || 'Google Maps मार्ग मिळाला नाही.');
  return data as GoogleMapsDirectionsResult;
}
export interface GoogleMapsPlace {
  name: string; address: string; rating?: number; user_ratings_total?: number; place_id?: string;
  latitude?: number; longitude?: number; types: string[]; maps_url: string;
}
export async function searchGoogleMapsNearby(latitude: number, longitude: number, radius = 1500, type = ''): Promise<GoogleMapsPlace[]> {
  const res = await apiFetch('/v1/connectors/google_maps/places', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ latitude, longitude, radius, type }),
  });
  const data = await res.json();
  if (!res.ok || !data.success) throw new Error(data.detail || 'जवळची ठिकाणे मिळाली नाहीत.');
  return Array.isArray(data.places) ? data.places : [];
}

export interface GoogleContact { resourceName?: string; name: string; emails: string[]; phones: string[]; organization: string; }
export async function fetchGoogleContacts(): Promise<GoogleContact[]> {
  const res = await apiFetch('/v1/connectors/google_contacts/contacts');
  const data = await res.json();
  if (!res.ok || !data.success) throw new Error(data.detail || 'Google Contacts यादी मिळाली नाही.');
  return Array.isArray(data.contacts) ? data.contacts : [];
}
export interface GooglePhotosPickerSession { session_id: string; picker_uri: string; polling_config?: { pollInterval?: string; timeoutIn?: string }; expire_time?: string; }
export interface GooglePickedMedia { id: string; type: string; filename: string; mime_type: string; create_time?: string; width?: number; height?: number; base_url?: string; }
export async function createGooglePhotosPickerSession(max_item_count = 50): Promise<GooglePhotosPickerSession> {
  const res = await apiFetch('/v1/connectors/google_photos/session', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ max_item_count }) });
  const data = await res.json();
  if (!res.ok || !data.success) throw new Error(data.detail || 'Google Photos निवड सत्र तयार झाले नाही.');
  return data as GooglePhotosPickerSession;
}
export async function getGooglePhotosPickerSession(sessionId: string): Promise<{ media_items_set: boolean; polling_config?: { pollInterval?: string; timeoutIn?: string } }> {
  const res = await apiFetch(`/v1/connectors/google_photos/session?session_id=${encodeURIComponent(sessionId)}`);
  const data = await res.json();
  if (!res.ok || !data.success) throw new Error(data.detail || 'Google Photos सत्र तपासता आले नाही.');
  return data;
}
export async function fetchGooglePickedMedia(sessionId: string): Promise<GooglePickedMedia[]> {
  const res = await apiFetch(`/v1/connectors/google_photos/media_items?session_id=${encodeURIComponent(sessionId)}&page_size=100`);
  const data = await res.json();
  if (!res.ok || !data.success) throw new Error(data.detail || 'निवडलेले फोटो मिळाले नाहीत.');
  return Array.isArray(data.media_items) ? data.media_items : [];
}
export async function deleteGooglePhotosPickerSession(sessionId: string): Promise<void> {
  const res = await apiFetch(`/v1/connectors/google_photos/session?session_id=${encodeURIComponent(sessionId)}`, { method: 'DELETE' });
  const data = await res.json();
  if (!res.ok || !data.success) throw new Error(data.detail || 'Google Photos सत्र हटवता आले नाही.');
}

export interface GoogleTask { id: string; title: string; notes?: string; status: string; due?: string; }
export async function fetchGoogleTasks(): Promise<GoogleTask[]> {
  const res = await apiFetch('/v1/connectors/google_tasks/tasks');
  const data = await res.json();
  if (!res.ok || !data.success) throw new Error(data.detail || 'Google Tasks यादी मिळाली नाही.');
  return Array.isArray(data.tasks) ? data.tasks : [];
}
export async function createGoogleTask(payload: {title:string;notes?:string;due?:string}): Promise<GoogleTask> {
  const res = await apiFetch('/v1/connectors/google_tasks/tasks', {
    method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify(payload),
  });
  const data = await res.json();
  if (!res.ok || !data.success) throw new Error(data.detail || 'Google Tasks मध्ये काम तयार झाले नाही.');
  return data.task as GoogleTask;
}


export interface GitHubRepository { full_name:string; description:string; private:boolean; default_branch:string; updated_at?:string; url:string; }
export interface GitHubIssue { number:number; title:string; state:string; body:string; url:string; updated_at?:string; labels:string[]; }
export interface GitHubPullRequest { number:number; title:string; state:string; draft:boolean; head:string; base:string; url:string; updated_at?:string; }
export interface GitHubWorkflowRun { id:number; name:string; event:string; status:string; conclusion?:string|null; run_number:number; branch:string; url:string; created_at?:string; }
async function fetchGitHubList<T>(path:string):Promise<T[]> {
  const res = await apiFetch(path);
  const data = await res.json();
  if (!res.ok || !data.success) throw new Error(data.detail || 'GitHub माहिती मिळाली नाही.');
  const key = path.includes('/repositories') ? 'repositories' : path.includes('/pulls') ? 'pull_requests' : path.includes('/runs') ? 'workflow_runs' : 'issues';
  return Array.isArray(data[key]) ? data[key] as T[] : [];
}
export async function fetchGitHubRepositories(maxResults=50):Promise<GitHubRepository[]> {
  return fetchGitHubList<GitHubRepository>('/v1/connectors/github/repositories?max_results='+maxResults);
}
export async function fetchGitHubIssues(repository:string,state='open'):Promise<GitHubIssue[]> {
  const params = new URLSearchParams({repository,state,max_results:'30'});
  return fetchGitHubList<GitHubIssue>('/v1/connectors/github/issues?'+params.toString());
}
export async function fetchGitHubPullRequests(repository:string,state='open'):Promise<GitHubPullRequest[]> {
  const params = new URLSearchParams({repository,state,max_results:'30'});
  return fetchGitHubList<GitHubPullRequest>('/v1/connectors/github/pulls?'+params.toString());
}
export async function fetchGitHubWorkflowRuns(repository:string):Promise<GitHubWorkflowRun[]> {
  const params = new URLSearchParams({repository,max_results:'20'});
  return fetchGitHubList<GitHubWorkflowRun>('/v1/connectors/github/runs?'+params.toString());
}
export async function createGitHubIssue(payload:{repository:string;title:string;body?:string}):Promise<GitHubIssue> {
  const res = await apiFetch('/v1/connectors/github/issues', {
    method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(payload),
  });
  const data = await res.json();
  if (!res.ok || !data.success) throw new Error(data.detail || 'GitHub Issue तयार झाली नाही.');
  return data.issue as GitHubIssue;
}

export type GoogleSheetValues = { range: string; values: Array<Array<string | number | boolean>> };
export async function fetchGoogleSheetValues(spreadsheetId: string, range: string): Promise<GoogleSheetValues> {
  const params = new URLSearchParams({ spreadsheet_id: spreadsheetId, range });
  const res = await apiFetch('/v1/connectors/google_sheets/values?' + params.toString());
  const data = await res.json();
  if (!res.ok || !data.success) throw new Error(data.detail || 'Google Sheet वाचता आली नाही.');
  return { range: data.range || range, values: Array.isArray(data.values) ? data.values : [] };
}
export async function appendGoogleSheetRow(payload: { spreadsheet_id: string; range: string; values: string[] }): Promise<{ updated_range: string }> {
  const res = await apiFetch('/v1/connectors/google_sheets/append', {
    method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify(payload),
  });
  const data = await res.json();
  if (!res.ok || !data.success) throw new Error(data.detail || 'Google Sheet मध्ये नोंद जोडता आली नाही.');
  return { updated_range: data.updated_range || '' };
}

export interface OneDriveFile { id:string; name:string; size:number; is_folder:boolean; mime_type:string; modified_at?:string; web_url?:string; }
export async function fetchOneDriveFiles(maxResults = 50): Promise<OneDriveFile[]> {
  const params = new URLSearchParams({max_results:String(maxResults)});
  const res = await apiFetch('/v1/connectors/microsoft_onedrive/files?' + params.toString());
  const data = await res.json();
  if (!res.ok || !data.success) throw new Error(data.detail || 'OneDrive फाइल्स मिळाल्या नाहीत.');
  return Array.isArray(data.files) ? data.files : [];
}
export async function uploadOneDriveTextFile(name:string, content:string): Promise<{id:string;name:string;size:number;web_url?:string}> {
  const res = await apiFetch('/v1/connectors/microsoft_onedrive/upload', {
    method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({name,content}),
  });
  const data = await res.json();
  if (!res.ok || !data.success) throw new Error(data.detail || 'OneDrive अपलोड अयशस्वी.');
  return data.file;
}

export interface DropboxFile { id:string; name:string; path:string; size:number; is_folder:boolean; modified_at?:string; }
export async function fetchDropboxFiles(maxResults = 50): Promise<DropboxFile[]> {
  const params = new URLSearchParams({max_results:String(maxResults)});
  const res = await apiFetch('/v1/connectors/dropbox/files?' + params.toString());
  const data = await res.json();
  if (!res.ok || !data.success) throw new Error(data.detail || 'Dropbox फाइल्स मिळाल्या नाहीत.');
  return Array.isArray(data.files) ? data.files : [];
}
export async function uploadDropboxTextFile(name:string, content:string): Promise<{id:string;name:string;size:number;path:string}> {
  const res = await apiFetch('/v1/connectors/dropbox/upload', {
    method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({name,content}),
  });
  const data = await res.json();
  if (!res.ok || !data.success) throw new Error(data.detail || 'Dropbox अपलोड अयशस्वी.');
  return data.file;
}

export interface AsanaTask { id:string; title:string; notes?:string; due_on?:string; completed:boolean; modified_at?:string; url?:string; }
export async function fetchAsanaTasks(maxResults = 50): Promise<AsanaTask[]> {
  const params = new URLSearchParams({max_results:String(maxResults)});
  const res = await apiFetch('/v1/connectors/asana/tasks?' + params.toString());
  const data = await res.json();
  if (!res.ok || !data.success) throw new Error(data.detail || 'Asana tasks मिळाले नाहीत.');
  return Array.isArray(data.tasks) ? data.tasks : [];
}
export async function createAsanaTask(payload:{title:string;notes?:string;due_on?:string}): Promise<AsanaTask> {
  const res = await apiFetch('/v1/connectors/asana/tasks', {
    method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(payload),
  });
  const data = await res.json();
  if (!res.ok || !data.success) throw new Error(data.detail || 'Asana task तयार झाले नाही.');
  return data.task as AsanaTask;
}

export interface TodoistTask { id:string; title:string; description?:string; due?:string; priority:number; is_completed:boolean; url?:string; }
export async function fetchTodoistTasks(maxResults=50, query=''):Promise<{tasks:TodoistTask[];has_more:boolean;pages_scanned:number}> {
 const params=new URLSearchParams({max_results:String(maxResults),query});
 const res=await apiFetch('/v1/connectors/todoist/tasks?'+params.toString()); const data=await res.json();
 if(!res.ok||!data.success) throw new Error(data.detail||'Todoist tasks मिळाले नाहीत.');
 return {tasks:Array.isArray(data.tasks)?data.tasks:[],has_more:data.has_more===true,pages_scanned:Number(data.pages_scanned)||0};
}

export async function triggerZapierWebhook(event:string,data:Record<string,unknown>):Promise<{success:boolean;event:string}> {
 const res=await apiFetch('/v1/connectors/zapier/trigger',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({event,data})});
 const result=await res.json();if(!res.ok||!result.success)throw new Error(result.detail||'Zapier automation सुरू झाली नाही.');return result;
}

export interface TrelloBoard { id:string; name:string; url:string; closed:boolean; }
export async function fetchTrelloBoards(maxResults=50, query=''):Promise<TrelloBoard[]> {
 const params=new URLSearchParams({max_results:String(maxResults),query});
 const res=await apiFetch('/v1/connectors/trello/boards?'+params.toString()); const data=await res.json();
 if(!res.ok||!data.success) throw new Error(data.detail||'Trello boards मिळाले नाहीत.');
 return Array.isArray(data.boards)?data.boards:[];
}
export interface TrelloCard { id:string; name:string; description:string; due?:string|null; due_complete:boolean; url:string; list_id:string; closed:boolean; }
export async function fetchTrelloCards(boardId:string,maxResults=100,query=''):Promise<TrelloCard[]> {
 const params=new URLSearchParams({board_id:boardId,max_results:String(maxResults),query});
 const res=await apiFetch('/v1/connectors/trello/cards?'+params.toString()); const data=await res.json();
 if(!res.ok||!data.success) throw new Error(data.detail||'Trello cards मिळाले नाहीत.');
 return Array.isArray(data.cards)?data.cards:[];
}

export interface GoogleKeepNote { name:string; title:string; content:string; created_at?:string; updated_at?:string; is_trashed:boolean; }
export async function fetchGoogleKeepNotes(pageSize=50, query=''):Promise<GoogleKeepNote[]> {
 const params=new URLSearchParams({page_size:String(pageSize),query});
 const res=await apiFetch('/v1/connectors/google_keep/notes?'+params.toString()); const data=await res.json();
 if(!res.ok||!data.success) throw new Error(data.detail||'Google Keep notes मिळाल्या नाहीत.');
 return Array.isArray(data.notes)?data.notes:[];
}

export interface MicrosoftTodoTask { id:string; list_id:string; list_name:string; title:string; description?:string; due?:string; importance:string; status:string; is_completed:boolean; modified_at?:string; }
export async function fetchMicrosoftTodoTasks(maxResults=50, query=''):Promise<MicrosoftTodoTask[]> {
 const params=new URLSearchParams({max_results:String(maxResults),query});
 const res=await apiFetch('/v1/connectors/microsoft_todo/tasks?'+params.toString()); const data=await res.json();
 if(!res.ok||!data.success) throw new Error(data.detail||'Microsoft To Do tasks मिळाले नाहीत.');
 return Array.isArray(data.tasks)?data.tasks:[];
}

export interface JiraIssue { id:string; key:string; summary:string; project:string; status:string; issue_type:string; priority:string; updated?:string; created?:string; due_date?:string; url:string; }
export async function fetchJiraIssues(maxResults = 50): Promise<JiraIssue[]> {
  const params = new URLSearchParams({max_results:String(maxResults)});
  const res = await apiFetch('/v1/connectors/jira/issues?' + params.toString());
  const data = await res.json();
  if (!res.ok || !data.success) throw new Error(data.detail || 'Jira issues मिळाले नाहीत.');
  return Array.isArray(data.issues) ? data.issues : [];
}


export interface NotionPage { id:string; title:string; url:string; last_edited_time?:string; created_time?:string; parent_type?:string; }
export async function fetchNotionPages(maxResults = 50, query = ''): Promise<NotionPage[]> {
  const params = new URLSearchParams({max_results:String(maxResults)});
  if (query.trim()) params.set('query', query.trim());
  const res = await apiFetch('/v1/connectors/notion/pages?' + params.toString());
  const data = await res.json();
  if (!res.ok || !data.success) throw new Error(data.detail || 'Notion pages मिळाली नाहीत.');
  return Array.isArray(data.pages) ? data.pages : [];
}

export interface LinearIssue { id:string; identifier:string; title:string; description?:string; url:string; priority?:number|null; status:string; team:string; team_key:string; project:string; due_date?:string|null; created_at?:string; updated_at?:string; }
export async function fetchLinearIssues(maxResults = 50): Promise<LinearIssue[]> {
  const params = new URLSearchParams({max_results:String(maxResults)});
  const res = await apiFetch('/v1/connectors/linear/issues?' + params.toString());
  const data = await res.json();
  if (!res.ok || !data.success) throw new Error(data.detail || 'Linear issues मिळाले नाहीत.');
  return Array.isArray(data.issues) ? data.issues : [];
}

export interface SpotifyPlaylist { id:string; name:string; description?:string; track_count:number; public?:boolean|null; owner?:string; url?:string; }
export async function fetchSpotifyPlaylists(limit = 50): Promise<SpotifyPlaylist[]> {
  const params = new URLSearchParams({limit:String(limit)});
  const res = await apiFetch('/v1/connectors/spotify/playlists?' + params.toString());
  const data = await res.json();
  if (!res.ok || !data.success) throw new Error(data.detail || 'Spotify playlists मिळाल्या नाहीत.');
  return Array.isArray(data.playlists) ? data.playlists : [];
}

export interface OutlookMessage { id:string; subject:string; from_name:string; from_address:string; received_at?:string; is_read:boolean; preview:string; web_link?:string; has_attachments:boolean; }
export async function fetchOutlookInbox(maxResults = 25): Promise<OutlookMessage[]> {
  const params = new URLSearchParams({max_results:String(maxResults)});
  const res = await apiFetch('/v1/connectors/microsoft_outlook/messages?' + params.toString());
  const data = await res.json();
  if (!res.ok || !data.success) throw new Error(data.detail || 'Outlook inbox मिळाला नाही.');
  return Array.isArray(data.messages) ? data.messages : [];
}

export interface YouTubeChannel { id:string; title:string; description?:string; custom_url?:string; thumbnail_url?:string; view_count:string; subscriber_count?:string; video_count:string; }
export interface YouTubeVideo { id:string; title:string; description?:string; published_at?:string; thumbnail_url?:string; url:string; }
export async function fetchYouTubeChannel(): Promise<YouTubeChannel | null> {
  const res = await apiFetch('/v1/connectors/youtube/channel');
  const data = await res.json();
  if (!res.ok || !data.success) throw new Error(data.detail || 'YouTube channel माहिती मिळाली नाही.');
  return data.channel || null;
}
export async function fetchYouTubeUploads(maxResults = 25, pageToken = ''): Promise<{videos:YouTubeVideo[];nextPageToken?:string}> {
  const params = new URLSearchParams({max_results:String(maxResults)});
  if (pageToken) params.set('page_token', pageToken);
  const res = await apiFetch('/v1/connectors/youtube/videos?' + params.toString());
  const data = await res.json();
  if (!res.ok || !data.success) throw new Error(data.detail || 'YouTube व्हिडिओ मिळाले नाहीत.');
  return {videos:Array.isArray(data.videos) ? data.videos : [], nextPageToken:data.next_page_token};
}
export interface GoogleDriveFile {id:string;name?:string;mimeType?:string;modifiedTime?:string;webViewLink?:string;size?:string;parents?:string[];}
export async function fetchGoogleDriveFiles(query='',folderId='',pageToken=''): Promise<{files:GoogleDriveFile[];nextPageToken?:string}> {
  const params=new URLSearchParams();if(query)params.set('query',query);if(folderId)params.set('folder_id',folderId);if(pageToken)params.set('page_token',pageToken);
  const res = await apiFetch('/v1/connectors/google_drive/files'+(params.size?'?'+params.toString():''));
  const data = await res.json();
  if (!res.ok || !data.success) throw new Error(data.detail || 'Google Drive फाइल्स मिळाल्या नाहीत.');
  return {files:Array.isArray(data.files)?data.files:[],nextPageToken:data.next_page_token};
}
export async function downloadGoogleDriveFile(fileId:string):Promise<{name:string;mimeType:string;contentBase64:string}> {
  const params=new URLSearchParams({file_id:fileId});
  const res=await apiFetch('/v1/connectors/google_drive/download?'+params.toString());const data=await res.json();
  if(!res.ok||!data.success)throw new Error(data.detail||'Google Drive फाइल डाउनलोड झाली नाही.');
  return {name:data.name||'drive-file',mimeType:data.mime_type||'application/octet-stream',contentBase64:data.content_base64||''};
}


export async function performServiceConnectorAction(id: string, action: 'send' | 'publish' | 'create' | 'upload', payload: Record<string, string>): Promise<{success:boolean;detail?:string;message_id?:string;post_id?:string;media_id?:string}> {
  const res = await apiFetch(`/v1/connectors/${encodeURIComponent(id)}/${action}`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload),
  });
  const data = await res.json();
  if (!res.ok || !data.success) throw new Error(data.detail || 'Provider action failed');
  return data;
}
export async function disconnectServiceConnector(id: string): Promise<void> {
  const res = await apiFetch(`/v1/connectors/${encodeURIComponent(id)}/disconnect`, { method: 'POST' });
  if (!res.ok) throw new Error('Disconnect failed');
}
export interface EvernoteNote { id:string; title:string; content:string; created?:string; updated?:string; tags:string[]; }
export async function importEvernoteArchive(filename:string,content:string):Promise<{imported:number;total:number;message:string}> {
 const res=await apiFetch('/v1/evernote/import',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({filename,content})});
 const data=await res.json();if(!res.ok||!data.success)throw new Error(data.detail||'Evernote archive आयात करता आली नाही.');return data;
}
export async function searchEvernoteNotes(query=''):Promise<EvernoteNote[]> {
 const params=new URLSearchParams({q:query,limit:'50'});const res=await apiFetch('/v1/evernote/search?'+params.toString());const data=await res.json();
 if(!res.ok||!data.success)throw new Error(data.detail||'Evernote notes शोधता आल्या नाहीत.');return Array.isArray(data.notes)?data.notes:[];
}

export interface HomeAssistantMediaPlayer { entity_id:string; name:string; state:string; source_list:string[]; volume_level:number|null; }
export async function fetchHomeAssistantMediaPlayers():Promise<HomeAssistantMediaPlayer[]> {
 const res=await apiFetch('/v1/connectors/home_assistant/media_players');const data=await res.json();
 if(!res.ok||!data.success)throw new Error(data.detail||'Home Assistant TV devices मिळाली नाहीत.');
 return Array.isArray(data.media_players)?data.media_players:[];
}
export async function controlHomeAssistantTv(payload:{entity_id:string;action:'turn_on'|'turn_off'|'media_play_pause'|'volume_set'|'select_source';volume_level?:number;source?:string}):Promise<void> {
 const res=await apiFetch('/v1/connectors/home_assistant/tv_control',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});
 const data=await res.json();if(!res.ok||!data.success)throw new Error(data.detail||'TV नियंत्रण अयशस्वी झाले.');
}
