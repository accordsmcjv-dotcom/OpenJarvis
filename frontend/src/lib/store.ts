import { create } from 'zustand';
import type {
  Conversation,
  ChatMessage,
  LiveEnergyMetrics,
  LogEntry,
  ModelInfo,
  MessageTelemetry,
  ResearchSearchTrace,
  ResearchSource,
  SavingsData,
  ServerInfo,
  StreamState,
  ToolCallInfo,
  TokenUsage,
} from '../types';
import type { ManagedAgent } from './api';
import { isEmbedOnlyModel } from './model-capabilities';
import { serializeToolCallArguments } from './tool-call';
import { parseConversationStore, serializeConversationStore } from './chat-quality';
type ConversationStore = ReturnType<typeof parseConversationStore>;

export interface CachedConnector {
  connector_id: string;
  display_name: string;
  connected: boolean;
  chunks: number;
  auth_type: string;
}

export interface AgentEvent {
  type: string;
  timestamp: number;
  data: Record<string, unknown>;
}

// ── localStorage persistence ──────────────────────────────────────────

const CONVERSATIONS_KEY = 'openjarvis-conversations';
const SETTINGS_KEY = 'openjarvis-settings';
const OPTIN_KEY = 'openjarvis-optin';
const OPTIN_NAME_KEY = 'openjarvis-display-name';
const OPTIN_EMAIL_KEY = 'openjarvis-email';
const OPTIN_ANONID_KEY = 'openjarvis-anon-id';
const OPTIN_SEEN_KEY = 'openjarvis-optin-seen';

interface ConversationStore {
  version: 1;
  conversations: Record<string, Conversation>;
  activeId: string | null;
}

function generateId(): string {
  return Date.now().toString(36) + Math.random().toString(36).slice(2, 8);
}

function loadConversations(): ConversationStore {
  const parsed = parseConversationStore(localStorage.getItem(CONVERSATIONS_KEY));
  let repaired = false;
  for (const conversation of Object.values(parsed.conversations)) {
    for (const message of conversation.messages ?? []) {
      for (const toolCall of message.toolCalls ?? []) {
        const argumentsText = serializeToolCallArguments(toolCall.arguments);
        if (argumentsText !== toolCall.arguments) {
          toolCall.arguments = argumentsText;
          repaired = true;
        }
      }
    }
  }
  if (repaired) {
    try {
      localStorage.setItem(CONVERSATIONS_KEY, serializeConversationStore(parsed));
    } catch {
      // Keep repaired history usable in memory if storage is unavailable or full.
    }
  }
  return parsed;
}

