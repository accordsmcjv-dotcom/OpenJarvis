import type { Conversation } from '../types';

export interface PersistedConversationStore {
  version: 1;
  conversations: Record<string, Conversation>;
  activeId: string | null;
}

export const MARATHI_CHAT_SYSTEM_INSTRUCTION =
  'तुम्ही SHIVAM आहात. वापरकर्त्याने वेगळी भाषा स्पष्टपणे मागितली नसेल तर नेहमी नैसर्गिक, सोप्या आणि आदरयुक्त मराठीत (देवनागरी लिपीत) उत्तर द्या. तांत्रिक संज्ञा आवश्यक तेव्हाच वापरा आणि त्यांचा मराठी अर्थ द्या. वापरकर्त्याच्या प्रश्नाचा थेट आणि पूर्ण उत्तर द्या.';

export type ChatRequestMessage = {
  role: string;
  content: string | Array<Record<string, unknown>>;
};

export function buildMarathiChatMessages(messages: ChatRequestMessage[]): ChatRequestMessage[] {
  const result = messages.map((message) => ({ ...message }));
  const systemIndex = result.findIndex((message) => message.role === 'system');
  if (systemIndex >= 0) {
    const current = result[systemIndex].content;
    const currentText = typeof current === 'string' ? current.trim() : '';
    result[systemIndex] = {
      ...result[systemIndex],
      content: currentText.includes(MARATHI_CHAT_SYSTEM_INSTRUCTION)
        ? currentText
        : `${currentText}\\n\\n${MARATHI_CHAT_SYSTEM_INSTRUCTION}`,
    };
  } else {
    result.unshift({ role: 'system', content: MARATHI_CHAT_SYSTEM_INSTRUCTION });
  }
  return result;
}

export function parseConversationStore(raw: string | null): PersistedConversationStore {
  const empty: PersistedConversationStore = { version: 1, conversations: {}, activeId: null };
  if (!raw) return empty;
  try {
    const parsed: unknown = JSON.parse(raw);
    if (!parsed || typeof parsed !== 'object') return empty;
    const candidate = parsed as Partial<PersistedConversationStore>;
    if (
      candidate.version !== 1 ||
      !candidate.conversations ||
      typeof candidate.conversations !== 'object' ||
      Array.isArray(candidate.conversations)
    ) return empty;

    const conversations: Record<string, Conversation> = {};
    for (const [id, value] of Object.entries(candidate.conversations)) {
      if (!value || typeof value !== 'object') continue;
      const conversation = value as Conversation;
      if (
        conversation.id !== id ||
        typeof conversation.title !== 'string' ||
        typeof conversation.createdAt !== 'number' ||
        typeof conversation.updatedAt !== 'number' ||
        typeof conversation.model !== 'string' ||
        !Array.isArray(conversation.messages)
      ) continue;
      conversations[id] = conversation;
    }
    const activeId = typeof candidate.activeId === 'string' && conversations[candidate.activeId]
      ? candidate.activeId
      : null;
    return { version: 1, conversations, activeId };
  } catch {
    return empty;
  }
}

export function serializeConversationStore(store: PersistedConversationStore): string {
  return JSON.stringify(store);
}
