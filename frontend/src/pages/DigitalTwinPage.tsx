import { useCallback, useEffect, useState } from 'react';
import { Plus, RefreshCw, Trash2 } from 'lucide-react';
import { deleteDigitalTwinFact, fetchDigitalTwin, saveDigitalTwinFact, type DigitalTwinFact } from '../lib/api';

const panel = { background: 'var(--color-surface)', border: '1px solid var(--color-border)' };
const muted = { color: 'var(--color-text-secondary)' };
const button = { background: 'var(--color-bg-secondary)', color: 'var(--color-text)', border: '1px solid var(--color-border)' };
function dateLabel(value: string | number | null | undefined) {
  if (value == null) return 'वेळ उपलब्ध नाही';
  const date = typeof value === 'number' ? new Date(value * 1000) : new Date(value);
  return Number.isNaN(date.getTime()) ? 'वेळ उपलब्ध नाही' : date.toLocaleString('mr-IN');
}

export function DigitalTwinPage() {
  const [facts, setFacts] = useState<DigitalTwinFact[]>([]);
  const [category, setCategory] = useState('general');
  const [title, setTitle] = useState('');
  const [content, setContent] = useState('');
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  const refresh = useCallback(async () => {
    setLoading(true); setError('');
    try { setFacts((await fetchDigitalTwin()).facts); }
    catch (err) { setError(err instanceof Error ? err.message : 'माहिती मिळवता आली नाही.'); }
    finally { setLoading(false); }
  }, []);
  useEffect(() => { void refresh(); }, [refresh]);

  const save = async () => {
    if (!title.trim() || !content.trim()) { setError('शीर्षक आणि माहिती दोन्ही भरा.'); return; }
    setSaving(true); setError('');
    try {
      await saveDigitalTwinFact({ category, title, content });
      setTitle(''); setContent(''); await refresh();
    } catch (err) { setError(err instanceof Error ? err.message : 'माहिती जतन झाली नाही.'); }
    finally { setSaving(false); }
  };
  const remove = async (id: string) => {
    try { await deleteDigitalTwinFact(id); setFacts(items => items.filter(item => item.id !== id)); }
    catch (err) { setError(err instanceof Error ? err.message : 'माहिती हटवता आली नाही.'); }
  };

  return <div className="flex-1 min-h-0 overflow-y-auto px-4 py-6 md:px-8">
    <div className="max-w-5xl mx-auto space-y-5">
      <header className="flex flex-wrap justify-between gap-3">
        <div><h1 className="text-xl font-semibold" style={{ color: 'var(--color-text)' }}>Digital Twin</h1><p className="text-sm mt-1" style={muted}>फक्त तुम्ही स्वतः जतन केलेली वैयक्तिक माहिती.</p></div>
        <button onClick={() => void refresh()} disabled={loading} className="inline-flex items-center gap-2 rounded-lg px-3 py-2 text-sm disabled:opacity-50" style={button}><RefreshCw size={14} className={loading ? 'animate-spin' : ''}/> Refresh</button>
      </header>
      {error && <div role="alert" className="rounded-lg px-3 py-2 text-sm" style={{ background: 'color-mix(in srgb, var(--color-error) 10%, transparent)', color: 'var(--color-error)' }}>{error}</div>}
      <section className="rounded-xl p-4 space-y-3" style={panel}>
        <div><h2 className="font-medium" style={{ color: 'var(--color-text)' }}>माहिती जोडा</h2><p className="text-xs mt-1" style={muted}>SHIVAM कोणतीही माहिती आपोआप गृहीत धरणार नाही.</p></div>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          <label className="text-sm space-y-1" style={muted}>विभाग<input value={category} onChange={e => setCategory(e.target.value)} className="w-full rounded-lg px-3 py-2" style={panel} placeholder="उदा. preferences"/></label>
          <label className="text-sm space-y-1" style={muted}>शीर्षक<input value={title} onChange={e => setTitle(e.target.value)} className="w-full rounded-lg px-3 py-2" style={panel} placeholder="उदा. भाषा"/></label>
        </div>
        <label className="block text-sm space-y-1" style={muted}>माहिती<textarea rows={3} value={content} onChange={e => setContent(e.target.value)} className="w-full rounded-lg px-3 py-2" style={panel} placeholder="जतन करायची माहिती लिहा..."/></label>
        <button onClick={() => void save()} disabled={saving} className="inline-flex items-center gap-2 rounded-lg px-4 py-2 text-sm disabled:opacity-50" style={{ background: 'var(--color-accent)', color: 'white' }}><Plus size={15}/>{saving ? 'जतन करत आहे...' : 'माहिती जतन करा'}</button>
      </section>
      <h2 className="font-medium" style={{ color: 'var(--color-text)' }}>जतन केलेली माहिती ({facts.length})</h2>
      {facts.length === 0 && <p className="rounded-xl p-5 text-sm text-center" style={{ ...panel, ...muted }}>अजून माहिती जतन केलेली नाही.</p>}
      {facts.map(f => <article key={f.id} className="rounded-xl p-4 flex gap-3" style={panel}><div className="flex-1 min-w-0"><div className="flex flex-wrap gap-2"><strong style={{ color: 'var(--color-text)' }}>{f.title}</strong><span className="text-xs rounded-full px-2 py-0.5" style={{ background: 'var(--color-bg-secondary)', ...muted }}>{f.category}</span></div><p className="text-sm mt-2 whitespace-pre-wrap break-words" style={muted}>{f.content}</p><p className="text-xs mt-2" style={muted}>अद्ययावत: {dateLabel(f.updated_at)}</p></div><button aria-label="माहिती हटवा" title="माहिती हटवा" onClick={() => void remove(f.id)} className="p-2 rounded-lg" style={button}><Trash2 size={15}/></button></article>)}
    </div>
  </div>;
}
