import { useCallback, useEffect, useState } from 'react';
import { apiFetch } from '../lib/api';

type SkillSummary = {
  skill: string;
  total: number;
  average_rating: number;
  successes: number;
  failures: number;
};

export function AdaptiveLearningPage() {
  const [skills, setSkills] = useState<SkillSummary[]>([]);
  const [skill, setSkill] = useState('');
  const [outcome, setOutcome] = useState('success');
  const [rating, setRating] = useState(4);
  const [note, setNote] = useState('');
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');

  const refresh = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const response = await apiFetch('/v1/intelligence-memory/learning-summary');
      if (!response.ok) throw new Error(`माहिती मिळाली नाही (HTTP ${response.status})`);
      const data = await response.json() as { skills: SkillSummary[] };
      setSkills(data.skills);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'माहिती मिळवता आली नाही.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { void refresh(); }, [refresh]);

  const submit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!skill.trim()) {
      setError('कौशल्याचे नाव लिहा.');
      return;
    }
    setSaving(true);
    setError('');
    setMessage('');
    try {
      const response = await apiFetch('/v1/intelligence-memory/feedback', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ skill: skill.trim(), outcome, rating, note: note.trim() }),
      });
      if (!response.ok) {
        const data = await response.json().catch(() => ({})) as { detail?: string };
        throw new Error(data.detail || `अभिप्राय जतन झाला नाही (HTTP ${response.status})`);
      }
      setMessage('अभिप्राय जतन झाला.');
      setNote('');
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'अभिप्राय जतन झाला नाही.');
    } finally {
      setSaving(false);
    }
  };

  return <div className="flex-1 min-h-0 overflow-y-auto px-4 py-6 md:px-8">
    <div className="mx-auto max-w-4xl space-y-5">
      <header className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold" style={{ color: 'var(--color-text)' }}>Adaptive Learning</h1>
          <p className="mt-1 text-sm" style={{ color: 'var(--color-text-secondary)' }}>कामाच्या परिणामांवर अभिप्राय नोंदवा आणि कौशल्यानुसार प्रगती पाहा.</p>
        </div>
        <button type="button" onClick={() => void refresh()} disabled={loading} className="rounded-lg border px-3 py-2 text-sm" style={{ borderColor: 'var(--color-border)', color: 'var(--color-text)' }}>पुन्हा तपासा</button>
      </header>

      <form onSubmit={submit} className="space-y-3 rounded-xl border p-4" style={{ borderColor: 'var(--color-border)', background: 'var(--color-surface)' }}>
        <h2 className="font-medium" style={{ color: 'var(--color-text)' }}>नवीन अभिप्राय</h2>
        <label className="block space-y-1 text-sm" style={{ color: 'var(--color-text-secondary)' }}>
          कौशल्य / काम
          <input value={skill} onChange={event => setSkill(event.target.value)} maxLength={120} required className="w-full rounded-lg border px-3 py-2" style={{ borderColor: 'var(--color-border)', background: 'var(--color-bg)', color: 'var(--color-text)' }} placeholder="उदा. Calendar scheduling" />
        </label>
        <div className="grid gap-3 sm:grid-cols-2">
          <label className="block space-y-1 text-sm" style={{ color: 'var(--color-text-secondary)' }}>
            परिणाम
            <select value={outcome} onChange={event => setOutcome(event.target.value)} className="w-full rounded-lg border px-3 py-2" style={{ borderColor: 'var(--color-border)', background: 'var(--color-bg)', color: 'var(--color-text)' }}>
              <option value="success">यशस्वी</option>
              <option value="partial">अंशतः यशस्वी</option>
              <option value="failure">अयशस्वी</option>
            </select>
          </label>
          <label className="block space-y-1 text-sm" style={{ color: 'var(--color-text-secondary)' }}>
            गुण: {rating}/5
            <input type="range" min="1" max="5" value={rating} onChange={event => setRating(Number(event.target.value))} aria-label="गुण" className="w-full" />
          </label>
        </div>
        <label className="block space-y-1 text-sm" style={{ color: 'var(--color-text-secondary)' }}>
          नोंद (ऐच्छिक)
          <textarea value={note} onChange={event => setNote(event.target.value)} maxLength={2000} rows={3} aria-label="नोंद (ऐच्छिक)" className="w-full rounded-lg border px-3 py-2" style={{ borderColor: 'var(--color-border)', background: 'var(--color-bg)', color: 'var(--color-text)' }} placeholder="काय चांगले झाले किंवा काय सुधारावे?" />
        </label>
        <button disabled={saving} className="rounded-lg px-4 py-2 text-sm font-medium disabled:opacity-50" style={{ background: 'var(--color-accent)', color: 'white' }}>{saving ? 'जतन करत आहे...' : 'अभिप्राय जतन करा'}</button>
      </form>

      {error && <p role="alert" className="rounded-lg p-3 text-sm" style={{ color: 'var(--color-error)' }}>{error}</p>}
      {message && <p role="status" className="rounded-lg p-3 text-sm" style={{ color: 'var(--color-success, var(--color-text))' }}>{message}</p>}

      <section className="space-y-3">
        <h2 className="font-medium" style={{ color: 'var(--color-text)' }}>कौशल्यानुसार शिकण्याचा सारांश</h2>
        {loading && <p className="text-sm" style={{ color: 'var(--color-text-secondary)' }}>माहिती मिळवत आहे...</p>}
        {!loading && skills.length === 0 && <p className="rounded-xl border p-5 text-center text-sm" style={{ borderColor: 'var(--color-border)', color: 'var(--color-text-secondary)' }}>अजून अभिप्राय नोंदवलेला नाही.</p>}
        {skills.map(item => <article key={item.skill} className="rounded-xl border p-4" style={{ borderColor: 'var(--color-border)', background: 'var(--color-surface)' }}>
          <div className="flex flex-wrap items-center justify-between gap-2">
            <strong style={{ color: 'var(--color-text)' }}>{item.skill}</strong>
            <span className="text-sm" style={{ color: 'var(--color-text-secondary)' }}>{item.total} नोंदी · सरासरी {Number(item.average_rating || 0).toFixed(1)}/5</span>
          </div>
          <div className="mt-3 flex gap-4 text-sm" style={{ color: 'var(--color-text-secondary)' }}>
            <span>यशस्वी: {item.successes}</span><span>अयशस्वी: {item.failures}</span>
          </div>
        </article>)}
      </section>
      <p className="text-xs" style={{ color: 'var(--color-text-secondary)' }}>नोंदवलेला अभिप्राय स्थानिक डेटाबेसमध्ये जतन होतो. तो स्वतःहून मॉडेलचे प्रशिक्षण किंवा वर्तन बदलत नाही.</p>
    </div>
  </div>;
}
