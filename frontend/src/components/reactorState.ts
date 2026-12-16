export type ReactorMode = 'idle' | 'listening' | 'thinking' | 'speaking' | 'executing';

export function resolveReactorMode(input: {
  voiceState: string;
  streaming: boolean;
  speaking: boolean;
  activeTools: number;
}): ReactorMode {
  if (input.voiceState === 'recording') return 'listening';
  if (input.voiceState === 'transcribing') return 'thinking';
  if (input.activeTools > 0) return 'executing';
  if (input.speaking) return 'speaking';
  if (input.streaming) return 'thinking';
  return 'idle';
}
