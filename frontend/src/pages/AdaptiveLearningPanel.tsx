import { useCallback, useEffect, useState } from 'react';
import type { FormEvent } from 'react';
import { CheckCircle2, RefreshCw, Sparkles } from 'lucide-react';
import {
  getAdaptiveProfile,
  getAdaptiveSuggestions,
  listAdaptiveFeedback,
  recordAdaptiveFeedback,
  updateAdaptiveProfile,
  type AdaptiveFeedback,
  type AdaptiveProfile,
  type AdaptiveSuggestion,
} from '../lib/adaptive-learning-api';

const panelStyle = { background: 'var(--color-surface)', border: '1px solid var(--color-border)' };
const mutedStyle = { color: 'var(--color-text-secondary)' };

function dateLabel(value: string) {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? 'वेळ उपलब्ध नाही' : date.toLocaleString('mr-IN');
}

export function AdaptiveLearningPanel() {
  const [profile, setProfile] = useState<AdaptiveProfile | null>(null);
  const [feedback, setFeedback] = useState<AdaptiveFeedback[]>([]);
  const [suggestions, setSuggestions] = useState<AdaptiveSuggestion[]>([]);
  const [signal, setSignal] = useState<AdaptiveFeedback['signal']>('positive');
  const [category, setCategory] = useState('');
  const [note, setNote] = useState('');
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');

  const refresh = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [nextProfile, nextFeedback, nextSuggestions] = await Promise.all([
        getAdaptiveProfile(),
        listAdaptiveFeedback(),
        getAdaptiveSuggestions(),
      ]);
      setProfile(nextProfile);
      setFeedback(nextFeedback);
      setSuggestions(nextSuggestions);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Adaptive Learning माहिती मिळाली नाही.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { void refresh(); }, [refresh]);

  const saveProfile = async (enabled: boolean, mode: 'manual' | 'suggestions') => {
    setSaving(true);
    setError('');
    setMessage('');
    try {
      const updated = await updateAdaptiveProfile({
        enabled,
        mode,
        preferences: profile?.preferences ?? {},
      });
      setProfile(updated);
      setMessage('Adaptive Learning सेटिंग जतन झाली.');
      setSuggestions(await getAdaptiveSuggestions());
    } catch (err) {
      setError(err instanceof Error ? err.message : 'सेटिंग जतन झाली नाही.');
    } finally {
      setSaving(false);
    }
  };

  const submitFeedback = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!category.trim()) {
      setError('विभाग किंवा कौशल्याचे नाव लिहा.');
      return;
    }
    setSaving(true);
    setError('');
    setMessage('');
    try {
      await recordAdaptiveFeedback({ signal, category: category.trim(), note: note.trim() });
      setCategory('');
      setNote('');
      setMessage('अभिप्राय जतन झाला.');
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'अभिप्राय जतन झाला नाही.');
    } finally {
      setSaving(false);
    }
  };

  return <section className="space-y-4">
    <header className="flex flex-wrap items-center justify-between gap-3">
      <div>
        <h2 className="font-medium" style={{ color: 'var(--color-text)' }}>Adaptive Learning</h2>
        <p className="mt-1 text-xs" style={mutedStyle}>तुम्ही दिलेला अभिप्राय स्थानिक पातळीवर जतन होतो. कोणतेही मॉडेल आपोआप retrain किंवा बदलले जात नाही.</p>
      </div>
      <button type="button" onClick={() => void refresh()} disabled={loading} className="inline-flex items-center gap-2 rounded-lg border px-3 py-2 text-sm disabled:opacity-50" style={panelStyle}>
        <RefreshCw size={14} className={loading ? 'animate-spin' : ''}/> पुन्हा तपासा
      </button>
    </header>

    {error && <p role="alert" className="rounded-lg p-3 text-sm" style={{ color: 'var(--color-error)' }}>{error}</p>}
    {message && <p role="status" className="rounded-lg p-3 text-sm" style={{ color: 'var(--color-success, var(--color-text))' }}>{message}</p>}

    {profile && <div className="rounded-xl p-4 space-y-3" style={panelStyle}>
      <h3 className="font-medium" style={{ color: 'var(--color-text)' }}>नियंत्रण</h3>
      <label className="flex items-center gap-3 text-sm" style={{ color: 'var(--color-text)' }}>
        <input type="checkbox" checked={profile.enabled} disabled={saving} onChange={event => void saveProfile(event.target.checked, profile.mode)}/>
        Adaptive Learning सुरू करा
      </label>
      <label className="block space-y-1 text-sm" style={mutedStyle}>
        अभिप्राय वापरण्याची पद्धत
        <select value={profile.mode} disabled={saving} onChange={event => void saveProfile(profile.enabled, event.target.value as 'manual' | 'suggestions')} className="w-full rounded-lg border px-3 py-2" style={panelStyle}>
          <option value="manual">Manual — फक्त नोंद</option>
          <option value="suggestions">Suggestions — फक्त सूचना दाखवा</option>
        </select>
      </label>
      <p className="text-xs" style={mutedStyle}>सूचना आपोआप लागू होत नाहीत. प्रत्येक बदलासाठी स्वतंत्र मानवी निर्णय आवश्यक आहे.</p>
    </div>}

    <form onSubmit={submitFeedback} className="rounded-xl p-4 space-y-3" style={panelStyle}>
      <h3 className="font-medium" style={{ color: 'var(--color-text)' }}>नवीन अभिप्राय</h3>
      <label className="block space-y-1 text-sm" style={mutedStyle}>
        विभाग / कौशल्य
        <input value={category} onChange={event => setCategory(event.target.value)} maxLength={500} required className="w-full rounded-lg border px-3 py-2" style={panelStyle} placeholder="उदा. उत्तराची स्पष्टता"/>
      </label>
      <label className="block space-y-1 text-sm" style={mutedStyle}>
        अभिप्राय
        <select value={signal} onChange={event => setSignal(event.target.value as AdaptiveFeedback['signal'])} className="w-full rounded-lg border px-3 py-2" style={panelStyle}>
          <option value="positive">चांगले झाले</option>
          <option value="negative">सुधारणा हवी</option>
          <option value="correction">दुरुस्ती</option>
        </select>
      </label>
      <label className="block space-y-1 text-sm" style={mutedStyle}>
        नोंद (ऐच्छिक)
        <textarea value={note} onChange={event => setNote(event.target.value)} maxLength={500} rows={2} className="w-full rounded-lg border px-3 py-2" style={panelStyle} placeholder="काय चांगले झाले किंवा काय सुधारावे?"/>
      </label>
      <button disabled={saving} className="rounded-lg px-4 py-2 text-sm font-medium disabled:opacity-50" style={{ background: 'var(--color-accent)', color: 'white' }}>
        {saving ? 'जतन करत आहे...' : 'अभिप्राय जतन करा'}
      </button>
    </form>

    <div className="rounded-xl p-4 space-y-3" style={panelStyle}>
      <div className="flex items-center gap-2"><Sparkles size={16}/><h3 className="font-medium" style={{ color: 'var(--color-text)' }}>पुनरावलोकनासाठी सूचना ({suggestions.length})</h3></div>
      {suggestions.length === 0 && <p className="text-sm" style={mutedStyle}>पुरेसा अभिप्राय मिळाल्यावर सूचना येथे दिसतील.</p>}
      {suggestions.map(item => <article key={item.category} className="rounded-lg p-3" style={{ background: 'var(--color-bg-secondary)' }}>
        <div className="flex flex-wrap items-center gap-2"><strong className="text-sm">{item.category}</strong><span className="text-xs" style={mutedStyle}>{item.action === 'review_preference' ? 'पसंती तपासा' : 'पसंती मजबूत करा'}</span></div>
        <p className="mt-1 text-xs" style={mutedStyle}>{item.reason}</p>
        <p className="mt-1 text-xs" style={mutedStyle}>सकारात्मक {item.counts.positive} · नकारात्मक {item.counts.negative} · दुरुस्ती {item.counts.corrections}</p>
      </article>)}
    </div>

    <div className="rounded-xl p-4 space-y-3" style={panelStyle}>
      <h3 className="font-medium" style={{ color: 'var(--color-text)' }}>अभिप्राय इतिहास ({feedback.length})</h3>
      {feedback.length === 0 && <p className="text-sm" style={mutedStyle}>अजून अभिप्राय नोंदवलेला नाही.</p>}
      {feedback.map(item => <article key={item.id} className="flex items-start gap-2 border-t pt-3 first:border-0 first:pt-0" style={{ borderColor: 'var(--color-border)' }}>
        <CheckCircle2 size={15} className="mt-0.5" style={mutedStyle}/>
        <div className="min-w-0 flex-1"><div className="flex flex-wrap gap-2 text-sm"><strong>{item.category}</strong><span style={mutedStyle}>{item.signal === 'positive' ? 'चांगले' : item.signal === 'negative' ? 'सुधारणा' : 'दुरुस्ती'}</span></div>{item.note && <p className="mt-1 text-sm whitespace-pre-wrap break-words" style={mutedStyle}>{item.note}</p>}<p className="mt-1 text-xs" style={mutedStyle}>{dateLabel(item.created_at)}</p></div>
      </article>)}
    </div>
  </section>;
}
