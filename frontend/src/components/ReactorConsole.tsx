import { useEffect, useMemo, useState } from 'react';
import '../styles/reactor.css';
import { Activity, AudioLines, Cpu, Network, Radio, Sparkles, Zap } from 'lucide-react';
import { useAppStore } from '../lib/store';
import { useTtsStore } from '../lib/tts';

import { resolveReactorMode, type ReactorMode } from './reactorState';

const MODE_COPY: Record<ReactorMode, { label: string; detail: string }> = {
  idle: { label: 'STANDBY', detail: 'SHIVAM is ready' },
  listening: { label: 'LISTENING', detail: 'Voice input active' },
  thinking: { label: 'THINKING', detail: 'Processing your request' },
  speaking: { label: 'SPEAKING', detail: 'Voice response active' },
  executing: { label: 'EXECUTING', detail: 'Running an action' },
};

const VOICE_COPY: Record<string, string> = {
  idle: 'READY',
  recording: 'LISTENING',
  transcribing: 'TRANSCRIBING',
};

export function ReactorConsole() {
  const streamState = useAppStore((s) => s.streamState);
  const selectedModel = useAppStore((s) => s.selectedModel);
  const serverInfo = useAppStore((s) => s.serverInfo);
  const ttsState = useTtsStore((s) => s.state);
  const [voiceState, setVoiceState] = useState('idle');
  const [clock, setClock] = useState(() => new Date());

  useEffect(() => {
    const handleVoiceState = (event: Event) => {
      const detail = (event as CustomEvent<string>).detail;
      setVoiceState(detail || 'idle');
    };
    window.addEventListener('shivam:voice-state', handleVoiceState);
    return () => window.removeEventListener('shivam:voice-state', handleVoiceState);
  }, []);

  useEffect(() => {
    const timer = window.setInterval(() => setClock(new Date()), 1000);
    return () => window.clearInterval(timer);
  }, []);

  const mode = useMemo(() => resolveReactorMode({
    voiceState,
    streaming: streamState.isStreaming,
    speaking: ttsState === 'speaking',
    activeTools: streamState.activeToolCalls.length,
  }), [voiceState, streamState.isStreaming, streamState.activeToolCalls.length, ttsState]);

  const copy = MODE_COPY[mode];
  const modelName = selectedModel || serverInfo?.model || 'MODEL NOT SELECTED';
  const apiStatus = serverInfo ? 'CONNECTED' : 'CHECKING';
  const voiceLabel = VOICE_COPY[voiceState] || 'READY';
  const outputLabel = ttsState === 'speaking' ? 'ACTIVE' : ttsState === 'loading' ? 'PREPARING' : 'STANDBY';

  return (
    <section className={`reactor-console reactor-${mode}`} aria-label="SHIVAM futuristic reactor interface">
      <div className="reactor-topline">
        <div className="reactor-brand">
          <span className="reactor-brand-mark"><Sparkles size={15} /></span>
          <span>SHIVAM <span className="reactor-muted">/ BEYOND JARVIS</span></span>
        </div>
        <div className="reactor-clock">
          <span className={`reactor-live-dot reactor-link-${serverInfo ? 'connected' : 'checking'}`} />
          {serverInfo ? 'SYSTEM CONNECTED' : 'SYSTEM CHECKING'}
          <span>{clock.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })}</span>
        </div>
      </div>

      <div className="reactor-main">
        <div className="reactor-side-metric" aria-label={`Neural engine: ${modelName}`}>
          <div className="reactor-metric-icon"><Cpu size={16} /></div>
          <span className="reactor-metric-label">NEURAL ENGINE</span>
          <strong title={modelName}>{modelName}</strong>
          <small>ACTIVE MODEL</small>
        </div>

        <div className="reactor-core-wrap" role="status" aria-live="polite" aria-label={copy.label}>
          <div className="reactor-orbit reactor-orbit-one" />
          <div className="reactor-orbit reactor-orbit-two" />
          <div className="reactor-orbit reactor-orbit-three" />
          <div className="reactor-core">
            <div className="reactor-core-inner"><Zap size={27} strokeWidth={1.5} /></div>
          </div>
          <div className="reactor-core-caption">
            <strong>{copy.label}</strong>
            <span>{copy.detail}</span>
          </div>
        </div>

        <div className="reactor-side-metric reactor-side-right" aria-label={`System link: ${apiStatus}`}>
          <div className="reactor-metric-icon"><Network size={16} /></div>
          <span className="reactor-metric-label">SYSTEM LINK</span>
          <strong>{apiStatus}</strong>
          <small>{streamState.isStreaming ? 'LIVE RESPONSE' : 'SESSION READY'}</small>
        </div>
      </div>

      <div className="reactor-footer" aria-label="Live system activity">
        <div className="reactor-footer-item"><Radio size={13} /><span>VOICE</span><b>{voiceLabel}</b></div>
        <div className="reactor-footer-item"><Activity size={13} /><span>PROCESS</span><b>{mode.toUpperCase()}</b></div>
        <div className="reactor-footer-item"><AudioLines size={13} /><span>OUTPUT</span><b>{outputLabel}</b></div>
      </div>
    </section>
  );
}
