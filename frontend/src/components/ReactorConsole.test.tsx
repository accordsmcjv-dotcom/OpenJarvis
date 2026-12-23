import { describe, expect, it } from 'vitest';
import { resolveReactorMode } from './reactorState';

describe('resolveReactorMode', () => {
  it('shows listening while microphone capture is active', () => {
    expect(resolveReactorMode({ voiceState: 'recording', streaming: false, speaking: false, activeTools: 0 })).toBe('listening');
  });

  it('shows thinking while voice input is being transcribed', () => {
    expect(resolveReactorMode({ voiceState: 'transcribing', streaming: false, speaking: false, activeTools: 0 })).toBe('thinking');
  });

  it('prioritizes executing when a tool is running', () => {
    expect(resolveReactorMode({ voiceState: 'idle', streaming: true, speaking: false, activeTools: 1 })).toBe('executing');
  });

  it('shows speaking only while audio playback is active', () => {
    expect(resolveReactorMode({ voiceState: 'idle', streaming: false, speaking: true, activeTools: 0 })).toBe('speaking');
  });

  it('shows thinking while a response is streaming', () => {
    expect(resolveReactorMode({ voiceState: 'idle', streaming: true, speaking: false, activeTools: 0 })).toBe('thinking');
  });

  it('falls back to idle when no activity is present', () => {
    expect(resolveReactorMode({ voiceState: 'idle', streaming: false, speaking: false, activeTools: 0 })).toBe('idle');
  });

  it('ignores unknown voice states when no other activity is present', () => {
    expect(resolveReactorMode({ voiceState: 'unexpected', streaming: false, speaking: false, activeTools: 0 })).toBe('idle');
  });
});
