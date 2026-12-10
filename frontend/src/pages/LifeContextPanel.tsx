import { useCallback, useEffect, useState } from 'react';
import { Plus, RefreshCw, Search, Trash2 } from 'lucide-react';
import { clearLifeContextEntries, createLifeContextEntry, deleteLifeContextEntry, fetchLifeContextEntries, type LifeContextEntry } from '../lib/life-context';

const panelStyle = { background: 'var(--color-surface)', border: '1px solid var(--color-border)' };
const muted = { color: 'var(--color-text-secondary)' };
const buttonStyle = { background: 'var(--color-bg-secondary)', color: 'var(--color-text)', border: '1px solid var(--color-border)' };

function createdLabel(timestamp: number) {
  const date = new Date(timestamp * 1000);
  return Number.isNaN(date.getTime()) ? 'वेळ उपलब्ध नाही' : date.toLocaleString('mr-IN');
}

export function LifeContextPanel() {
  const [entries, setEntries] = useState<LifeContextEntry[]>([]);
  const [category, setCategory] = useState('general');
  const [title, setTitle] = useState('');
  const [content, setContent] = useState('');
  const [source, setSource] = useState('user');
  const [query, setQuery] = useState('');
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [clearing, setClearing] = useState(false);
  const [confirmClear, setConfirmClear] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  const refresh = useCallback(async (search = query) => {
    setLoading(true);
    setError('');
    try {
      setEntries(await fetchLifeContextEntries({ query: search, limit: 100 }));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Life Context माहिती मिळाली नाही.');
    } finally {
      setLoading(false);
    }
  }, [query]);

  useEffect(() => { void refresh(''); }, []);

  const save = async () => {
    if (!category.trim() || !title.trim() || !content.trim()) {
      setError('विभाग, शीर्षक आणि माहिती भरणे आवश्यक आहे.');
      return;
    }
    setSaving(true);
    setError('');
    setNotice('');
    try {
      await createLifeContextEntry({ category: category.trim(), title: title.trim(), content: content.trim(), source: source.trim() });
      setTitle('');
      setContent('');
      setNotice('Life Context जतन झाला.');
      await refresh('');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'माहिती जतन करता आली नाही.');
    } finally {
      setSaving(false);
    }
  };

  const remove = async (id: string) => {
    setError('');
    try {
      await deleteLifeContextEntry(id);
      setEntries(items => items.filter(item => item.id !== id));
      setNotice('नोंद हटवली.');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'नोंद हटवता आली नाही.');
    }
  };

  const clearAll = async () => {
    setClearing(true);
    setError('');
    try {
      const deleted = await clearLifeContextEntries();
      setEntries([]);
      setConfirmClear(false);
      setNotice(`${deleted} नोंदी हटवल्या.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'नोंदी हटवता आल्या नाहीत.');
    } finally {
      setClearing(false);
    }
  };

  return <section className="space-y-4">
    <div className="rounded-xl p-4 space-y-3" style={panelStyle}>
      <div>
        <h2 className="font-medium" style={{ color: 'var(--color-text)' }}>Life Context मध्ये माहिती जतन करा</h2>
        <p className="text-xs mt-1" style={muted}>फक्त तुम्ही स्वतः दिलेली माहिती स्वतंत्र Life Context डेटाबेसमध्ये जतन होते. Chat History, डिव्हाइस किंवा लोकेशनमधून माहिती आपोआप घेतली जात नाही.</p>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
        <label className="text-sm space-y-1" style={muted}>विभाग<input value={category} onChange={event => setCategory(event.target.value)} maxLength={80} className="w-full rounded-lg px-3 py-2" style={panelStyle} placeholder="उदा. काम, कुटुंब, दिनक्रम"/></label>
        <label className="text-sm space-y-1" style={muted}>शीर्षक<input value={title} onChange={event => setTitle(event.target.value)} maxLength={160} className="w-full rounded-lg px-3 py-2" style={panelStyle} placeholder="नोंदीचे शीर्षक"/></label>
      </div>
      <label className="block text-sm space-y-1" style={muted}>माहिती<textarea rows={3} value={content} onChange={event => setContent(event.target.value)} maxLength={5000} className="w-full rounded-lg px-3 py-2" style={panelStyle} placeholder="भविष्यात उपयोगी पडणारी माहिती लिहा..."/></label>
      <label className="block text-sm space-y-1" style={muted}>स्रोत (ऐच्छिक)<input value={source} onChange={event => setSource(event.target.value)} maxLength={120} className="w-full rounded-lg px-3 py-2" style={panelStyle} placeholder="उदा. user"/></label>
      <button onClick={() => void save()} disabled={saving} className="inline-flex items-center gap-2 rounded-lg px-4 py-2 text-sm disabled:opacity-50" style={{ background: 'var(--color-accent)', color: 'white' }}><Plus size={15}/>{saving ? 'जतन करत आहे...' : 'माहिती जतन करा'}</button>
    </div>

    <div className="flex flex-wrap items-center gap-2">
      <form onSubmit={event => { event.preventDefault(); void refresh(query); }} className="flex min-w-0 flex-1 gap-2">
        <div className="relative flex-1"><Search size={15} className="absolute left-3 top-1/2 -translate-y-1/2" style={muted}/><input value={query} onChange={event => setQuery(event.target.value)} className="w-full rounded-lg pl-9 pr-3 py-2 text-sm" style={panelStyle} placeholder="Life Context शोधा..."/></div>
        <button type="submit" disabled={loading} className="rounded-lg px-3 py-2 text-sm" style={buttonStyle}>शोधा</button>
      </form>
      <button onClick={() => void refresh('')} disabled={loading} className="inline-flex items-center gap-2 rounded-lg px-3 py-2 text-sm" style={buttonStyle}><RefreshCw size={14} className={loading ? 'animate-spin' : ''}/> सर्व नोंदी</button>
      {!confirmClear ? <button onClick={() => setConfirmClear(true)} disabled={entries.length === 0} className="rounded-lg px-3 py-2 text-sm disabled:opacity-40" style={buttonStyle}>सर्व हटवा</button> : <div className="flex items-center gap-2 text-sm"><span style={muted}>सर्व नोंदी हटवायच्या?</span><button onClick={() => void clearAll()} disabled={clearing} className="rounded-lg px-3 py-2" style={buttonStyle}>{clearing ? 'हटवत आहे...' : 'होय, हटवा'}</button><button onClick={() => setConfirmClear(false)} className="rounded-lg px-3 py-2" style={buttonStyle}>रद्द</button></div>}
    </div>

    {error && <div role="alert" className="rounded-lg px-3 py-2 text-sm" style={{ background: 'color-mix(in srgb, var(--color-error) 10%, transparent)', color: 'var(--color-error)' }}>{error}</div>}
    {notice && <p role="status" className="text-sm" style={muted}>{notice}</p>}
    <h2 className="font-medium" style={{ color: 'var(--color-text)' }}>जतन केलेल्या नोंदी ({entries.length})</h2>
    {loading && entries.length === 0 && <p className="rounded-xl p-5 text-sm text-center" style={{ ...panelStyle, ...muted }}>नोंदी मिळवत आहे...</p>}
    {!loading && entries.length === 0 && <p className="rounded-xl p-5 text-sm text-center" style={{ ...panelStyle, ...muted }}>जुळणारी Life Context नोंद नाही.</p>}
    {entries.map(entry => <article key={entry.id} className="rounded-xl p-4 flex gap-3" style={panelStyle}>
      <div className="flex-1 min-w-0">
        <div className="flex flex-wrap gap-2"><strong style={{ color: 'var(--color-text)' }}>{entry.title}</strong><span className="text-xs rounded-full px-2 py-0.5" style={{ background: 'var(--color-bg-secondary)', ...muted }}>{entry.category}</span></div>
        <p className="text-sm mt-2 whitespace-pre-wrap break-words" style={muted}>{entry.content}</p>
        <p className="text-xs mt-2" style={muted}>{createdLabel(entry.created_at)}{entry.source ? ` · ${entry.source}` : ''}{entry.expires_at ? ` · समाप्ती: ${createdLabel(entry.expires_at)}` : ''}</p>
      </div>
      <button aria-label={`नोंद हटवा: ${entry.title}`} title="नोंद हटवा" onClick={() => void remove(entry.id)} className="p-2 rounded-lg self-start" style={buttonStyle}><Trash2 size={15}/></button>
    </article>)}
  </section>;
}
