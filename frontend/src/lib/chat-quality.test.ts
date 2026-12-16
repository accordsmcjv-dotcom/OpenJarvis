import { describe, expect, it } from 'vitest';
import {
  buildMarathiChatMessages,
  MARATHI_CHAT_SYSTEM_INSTRUCTION,
  parseConversationStore,
  serializeConversationStore,
} from './chat-quality';

describe('Marathi chat request policy', () => {
  it('adds a Marathi-first system instruction without changing message order', () => {
    const input = [{ role: 'user', content: 'नमस्कार' }, { role: 'assistant', content: 'नमस्कार!' }];
    const result = buildMarathiChatMessages(input);
    expect(result[0]).toEqual({ role: 'system', content: MARATHI_CHAT_SYSTEM_INSTRUCTION });
    expect(result.slice(1)).toEqual(input);
  });

  it('preserves an existing system prompt and adds the Marathi policy once', () => {
    const result = buildMarathiChatMessages([{ role: 'system', content: 'Be helpful.' }, { role: 'user', content: 'Hi' }]);
    expect(result).toHaveLength(2);
    expect(result[0].content).toContain('Be helpful.');
    expect(result[0].content).toContain(MARATHI_CHAT_SYSTEM_INSTRUCTION);
  });

  it('does not mutate the caller message array', () => {
    const input = [{ role: 'user', content: 'कसे आहात?' }];
    buildMarathiChatMessages(input);
    expect(input).toHaveLength(1);
  });
});

describe('conversation history persistence', () => {
  const conversation = {
    id: 'chat-1', title: 'मराठी संभाषण', createdAt: 100, updatedAt: 200,
    model: 'local-model',
    messages: [
      { id: 'm1', role: 'user' as const, content: 'नमस्कार', timestamp: 100 },
      { id: 'm2', role: 'assistant' as const, content: 'नमस्कार! सांगा.', timestamp: 150 },
    ],
  };

  it('round-trips conversations, messages, and active selection', () => {
    const store = { version: 1 as const, conversations: { 'chat-1': conversation }, activeId: 'chat-1' };
    expect(parseConversationStore(serializeConversationStore(store))).toEqual(store);
  });

  it('returns a safe empty history for malformed JSON or unsupported versions', () => {
    expect(parseConversationStore('{bad json')).toEqual({ version: 1, conversations: {}, activeId: null });
    expect(parseConversationStore(JSON.stringify({ version: 2, conversations: {} }))).toEqual({ version: 1, conversations: {}, activeId: null });
  });

  it('drops malformed entries and clears an invalid active conversation id', () => {
    const raw = JSON.stringify({ version: 1, activeId: 'missing', conversations: { broken: { id: 'wrong' } } });
    expect(parseConversationStore(raw)).toEqual({ version: 1, conversations: {}, activeId: null });
  });

  it('handles empty storage as a first-run history', () => {
    expect(parseConversationStore(null)).toEqual({ version: 1, conversations: {}, activeId: null });
  });
});
