import { useCallback, useEffect, useState } from 'react';
import type { FormEvent } from 'react';
import { Brain, BookOpen, History, Plus, Pencil, RefreshCw, Search, Trash2 } from 'lucide-react';
import { deleteDigitalTwinFact, fetchDigitalTwin, fetchLearningRunLog, fetchTraceHistory, saveDigitalTwinFact, type DigitalTwinFact, type LearningRun, type TraceHistoryItem } from '../lib/api';
import { deleteLongTermMemory, fetchLongTermMemories, saveLongTermMemory, searchLongTermMemories, type LongTermMemory, type LongTermMemorySearchResult } from '../lib/long-term-memory';

type Tab = 'twin' | 'learning' | 'traces' | 'longterm';
const panel = { background: 'var(--color-surface)', border: '1px solid var(--color-border)' };
const muted = { color: 'var(--color-text-secondary)' };
const button = { background: 'var(--color-bg-secondary)', color: 'var(--color-text)', border: '1px solid var(--color-border)' };
function hasSearchScore(item: LongTermMemory | LongTermMemorySearchResult): item is LongTermMemorySearchResult {
  return 'score' in item && typeof item.score === 'number';
}

function dateLabel(value: string | number | null | undefined) {
  if (value == null) return 'वेळ उपलब्ध नाही';
  const date = typeof value === 'number' ? new Date(value * 1000) : new Date(value);
  return Number.isNaN(date.getTime()) ? 'वेळ उपलब्ध नाही' : date.toLocaleString('mr-IN');
}

export function IntelligenceMemoryPage() {
  const [tab, setTab] = useState<Tab>('twin');
  const [facts, setFacts] = useState<DigitalTwinFact[]>([]);
  const [runs, setRuns] = useState<LearningRun[]>([]);
  const [traces, setTraces] = useState<TraceHistoryItem[]>([]);
  const [longTermMemories, setLongTermMemories] = useState<LongTermMemory[]>([]);
  const [memorySearchQuery, setMemorySearchQuery] = useState('');
  const [memorySearchResults, setMemorySearchResults] = useState<LongTermMemorySearchResult[] | null>(null);
  const [memorySearchLoading, setMemorySearchLoading] = useState(false);
  const [memoryCategory, setMemoryCategory] = useState('general');
  const [memoryTags, setMemoryTags] = useState('');
  const [memoryImportance, setMemoryImportance] = useState(3);
  const [memoryPinned, setMemoryPinned] = useState(false);
  const [editingMemoryId, setEditingMemoryId] = useState('');
  const [query, setQuery] = useState('');
  const [category, setCategory] = useState('general');
  const [title, setTitle] = useState('');
  const [content, setContent] = useState('');
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  const refresh = useCallback(async () => {
    setLoading(true); setError('');
    try {
      if (tab === 'twin') setFacts((await fetchDigitalTwin()).facts);
      else if (tab === 'learning') setRuns((await fetchLearningRunLog()).runs);
      else if (tab === 'longterm') setLongTermMemories(await fetchLongTermMemories());
      else setTraces((await fetchTraceHistory({ limit: 100, query })).items);
    } catch (err) { setError(err instanceof Error ? err.message : 'माहिती मिळवता आली नाही.'); }
    finally { setLoading(false); }
  }, [tab, query]);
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
  const saveLongTerm = async () => {
    if (!title.trim() || !content.trim()) { setError('शीर्षक आणि माहिती दोन्ही भरा.'); return; }
    setSaving(true); setError('');
    try {
      await saveLongTermMemory({ title, content, category: memoryCategory, tags: memoryTags.split(',').map(tag => tag.trim()).filter(Boolean), importance: memoryImportance, pinned: memoryPinned, ...(editingMemoryId ? { memory_id: editingMemoryId } : {}) });
      setTitle(''); setContent(''); setMemoryTags(''); setMemoryPinned(false); setEditingMemoryId(''); setMemorySearchResults(null); await refresh();
    } catch (err) { setError(err instanceof Error ? err.message : 'स्मरण जतन झाले नाही.'); }
    finally { setSaving(false); }
  };
  const searchLongTerm = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!memorySearchQuery.trim()) { setMemorySearchResults(null); return; }
    setMemorySearchLoading(true); setError('');
    try { setMemorySearchResults(await searchLongTermMemories(memorySearchQuery)); }
    catch (err) { setError(err instanceof Error ? err.message : 'स्मरणशक्ती शोधता आली नाही.'); }
    finally { setMemorySearchLoading(false); }
  };
  const clearMemorySearch = () => { setMemorySearchQuery(''); setMemorySearchResults(null); setError(''); };

  const editLongTerm = (item: LongTermMemory) => {
    setEditingMemoryId(item.id); setTitle(item.title); setContent(item.content);
    setMemoryCategory(item.category); setMemoryTags(item.tags.join(', '));
    setMemoryImportance(item.importance); setMemoryPinned(item.pinned);
    setError('');
  };
  const removeLongTerm = async (id: string) => {
    try {
      await deleteLongTermMemory(id);
      setLongTermMemories(items => items.filter(item => item.id !== id));
      setMemorySearchResults(items => items?.filter(item => item.id !== id) ?? null);
    } catch (err) { setError(err instanceof Error ? err.message : 'स्मरण हटवता आले नाही.'); }
  };

  const remove = async (id: string) => {
    try { await deleteDigitalTwinFact(id); setFacts((items) => items.filter((item) => item.id !== id)); }
    catch (err) { setError(err instanceof Error ? err.message : 'माहिती हटवता आली नाही.'); }
  };

  const tabs = [
    { id: 'twin' as const, label: 'Digital Twin', Icon: Brain },
    { id: 'learning' as const, label: 'Learning Log', Icon: BookOpen },
    { id: 'traces' as const, label: 'Trace History', Icon: History },
    { id: 'longterm' as const, label: 'Long-term Memory', Icon: Brain },
  ];

  return <div className="flex-1 min-h-0 overflow-y-auto px-4 py-6 md:px-8">
    <div className="max-w-5xl mx-auto space-y-5">
      <header className="flex flex-wrap justify-between gap-3">
        <div><h1 className="text-xl font-semibold" style={{ color: 'var(--color-text)' }}>Memory & Learning</h1><p className="text-sm mt-1" style={muted}>वैयक्तिक माहिती, शिकण्याच्या नोंदी आणि संवादांचा इतिहास</p></div>
        <button onClick={() => void refresh()} disabled={loading} className="inline-flex items-center gap-2 rounded-lg px-3 py-2 text-sm disabled:opacity-50" style={button}><RefreshCw size={14} className={loading ? 'animate-spin' : ''}/> Refresh</button>
      </header>
      <div className="flex flex-wrap gap-2">{tabs.map(({id,label,Icon}) => <button key={id} onClick={() => setTab(id)} className="inline-flex items-center gap-2 rounded-lg px-3 py-2 text-sm" style={tab === id ? { background: 'var(--color-accent-subtle)', color: 'var(--color-text)', border: '1px solid var(--color-accent)' } : button}><Icon size={15}/>{label}</button>)}</div>
      {error && <div role="alert" className="rounded-lg px-3 py-2 text-sm" style={{ background: 'color-mix(in srgb, var(--color-error) 10%, transparent)', color: 'var(--color-error)' }}>{error}</div>}

      {tab === 'twin' && <section className="space-y-4">
        <div className="rounded-xl p-4 space-y-3" style={panel}>
          <div><h2 className="font-medium" style={{ color: 'var(--color-text)' }}>Digital Twin मध्ये माहिती जोडा</h2><p className="text-xs mt-1" style={muted}>फक्त तुम्ही स्वतः जतन केलेली माहिती. SHIVAM कोणतीही माहिती आपोआप गृहीत धरणार नाही.</p></div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            <label className="text-sm space-y-1" style={muted}>विभाग<input value={category} onChange={e => setCategory(e.target.value)} className="w-full rounded-lg px-3 py-2" style={panel} placeholder="उदा. preferences"/></label>
            <label className="text-sm space-y-1" style={muted}>शीर्षक<input value={title} onChange={e => setTitle(e.target.value)} className="w-full rounded-lg px-3 py-2" style={panel} placeholder="उदा. भाषा"/></label>
          </div>
          <label className="block text-sm space-y-1" style={muted}>माहिती<textarea rows={3} value={content} onChange={e => setContent(e.target.value)} className="w-full rounded-lg px-3 py-2" style={panel} placeholder="जतन करायची माहिती लिहा..."/></label>
          <button onClick={() => void save()} disabled={saving} className="inline-flex items-center gap-2 rounded-lg px-4 py-2 text-sm disabled:opacity-50" style={{ background: 'var(--color-accent)', color: 'white' }}><Plus size={15}/>{saving ? 'जतन करत आहे...' : 'माहिती जतन करा'}</button>
        </div>
        <h2 className="font-medium" style={{ color: 'var(--color-text)' }}>जतन केलेली माहिती ({facts.length})</h2>
        {facts.length === 0 && <p className="rounded-xl p-5 text-sm text-center" style={{ ...panel, ...muted }}>अजून माहिती जतन केलेली नाही.</p>}
        {facts.map(f => <article key={f.id} className="rounded-xl p-4 flex gap-3" style={panel}><div className="flex-1 min-w-0"><div className="flex flex-wrap gap-2"><strong style={{ color: 'var(--color-text)' }}>{f.title}</strong><span className="text-xs rounded-full px-2 py-0.5" style={{ background: 'var(--color-bg-secondary)', ...muted }}>{f.category}</span></div><p className="text-sm mt-2 whitespace-pre-wrap break-words" style={muted}>{f.content}</p><p className="text-xs mt-2" style={muted}>अद्ययावत: {dateLabel(f.updated_at)}</p></div><button aria-label="माहिती हटवा" title="माहिती हटवा" onClick={() => void remove(f.id)} className="p-2 rounded-lg" style={button}><Trash2 size={15}/></button></article>)}
      </section>}

      {tab === 'longterm' && <section className="space-y-4">
        <form onSubmit={searchLongTerm} className="flex flex-wrap gap-2">
          <div className="flex-1 min-w-[220px] relative"><Search size={15} className="absolute left-3 top-1/2 -translate-y-1/2" style={muted}/><input value={memorySearchQuery} onChange={e => setMemorySearchQuery(e.target.value)} placeholder="जतन केलेल्या स्मरणांमध्ये शोधा..." aria-label="दीर्घकालीन स्मरण शोधा" className="w-full rounded-lg pl-9 pr-3 py-2 text-sm" style={panel}/></div>
          <button type="submit" disabled={memorySearchLoading || !memorySearchQuery.trim()} className="rounded-lg px-4 py-2 text-sm disabled:opacity-50" style={button}>{memorySearchLoading ? 'शोधत आहे...' : 'शोधा'}</button>
          {memorySearchResults !== null && <button type="button" onClick={clearMemorySearch} className="rounded-lg px-3 py-2 text-sm" style={button}>शोध साफ करा</button>}
        </form>
        <div className="rounded-xl p-4 space-y-3" style={panel}>
          <div><h2 className="font-medium" style={{ color: 'var(--color-text)' }}>दीर्घकालीन स्मरण जतन करा</h2><p className="text-xs mt-1" style={muted}>फक्त तुम्ही स्पष्टपणे जतन केलेली माहिती स्थानिक SQLite मध्ये कायम ठेवली जाते. कोणतीही माहिती आपोआप साठवली जात नाही.</p></div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            <label className="text-sm space-y-1" style={muted}>विभाग<input value={memoryCategory} onChange={e => setMemoryCategory(e.target.value)} className="w-full rounded-lg px-3 py-2" style={panel}/></label>
            <label className="text-sm space-y-1" style={muted}>शीर्षक<input value={title} onChange={e => setTitle(e.target.value)} className="w-full rounded-lg px-3 py-2" style={panel} placeholder="उदा. कामाची पद्धत"/></label>
          </div>
          <label className="block text-sm space-y-1" style={muted}>स्मरण<textarea rows={3} value={content} onChange={e => setContent(e.target.value)} className="w-full rounded-lg px-3 py-2" style={panel} placeholder="भविष्यात लक्षात ठेवायची माहिती..."/></label>
          <label className="block text-sm space-y-1" style={muted}>Tags (स्वल्पविरामाने वेगळे करा)<input value={memoryTags} onChange={e => setMemoryTags(e.target.value)} className="w-full rounded-lg px-3 py-2" style={panel} placeholder="काम, पसंती"/></label>
          <div className="flex flex-wrap items-center gap-4 text-sm" style={muted}>
            <label className="flex items-center gap-2">महत्त्व<select value={memoryImportance} onChange={e => setMemoryImportance(Number(e.target.value))} className="rounded-lg px-2 py-2" style={panel}>{[1,2,3,4,5].map(value => <option key={value} value={value}>{value}/5</option>)}</select></label>
            <label className="flex items-center gap-2"><input type="checkbox" checked={memoryPinned} onChange={e => setMemoryPinned(e.target.checked)}/> वर ठेवा</label>
          </div>
          <button onClick={() => void saveLongTerm()} disabled={saving} className="inline-flex items-center gap-2 rounded-lg px-4 py-2 text-sm disabled:opacity-50" style={{ background: 'var(--color-accent)', color: 'white' }}><Plus size={15}/>{saving ? 'जतन करत आहे...' : editingMemoryId ? 'बदल जतन करा' : 'दीर्घकालीन स्मरण जतन करा'}</button>
        </div>
        {(() => { const visibleMemories = memorySearchResults ?? longTermMemories; return <>
          <h2 className="font-medium" style={{ color: 'var(--color-text)' }}>{memorySearchResults === null ? 'जतन केलेली स्मरणे' : 'शोधाचे परिणाम'} ({visibleMemories.length})</h2>
          {visibleMemories.length === 0 && <p className="rounded-xl p-5 text-sm text-center" style={{ ...panel, ...muted }}>{memorySearchResults === null ? 'अजून दीर्घकालीन स्मरण जतन केलेले नाही.' : 'या शोधासाठी जुळणारे स्मरण सापडले नाही.'}</p>}
          {visibleMemories.map(item => <article key={item.id} className="rounded-xl p-4 flex gap-3" style={panel}><div className="flex-1 min-w-0"><div className="flex flex-wrap gap-2"><strong style={{ color: 'var(--color-text)' }}>{item.title}</strong><span className="text-xs rounded-full px-2 py-0.5" style={{ background: 'var(--color-bg-secondary)', ...muted }}>{item.category}</span>{item.pinned && <span className="text-xs" style={muted}>Pinned</span>}{hasSearchScore(item) && <span className="text-xs" style={muted}>जुळण्याचा गुण: {item.score}</span>}</div><p className="text-sm mt-2 whitespace-pre-wrap break-words" style={muted}>{item.content}</p><p className="text-xs mt-2" style={muted}>महत्त्व {item.importance}/5 · {item.tags.join(', ') || 'Tags नाहीत'} · {dateLabel(item.updated_at)}</p></div><div className="flex gap-1"><button aria-label="स्मरण बदला" title="स्मरण बदला" onClick={() => editLongTerm(item)} className="p-2 rounded-lg" style={button}><Pencil size={15}/></button><button aria-label="स्मरण हटवा" title="स्मरण हटवा" onClick={() => void removeLongTerm(item.id)} className="p-2 rounded-lg" style={button}><Trash2 size={15}/></button></div></article>)}
        </>; })()}
      </section>}

      {tab === 'learning' && <section className="space-y-3">
        <div className="rounded-xl p-4" style={panel}><h2 className="font-medium" style={{ color: 'var(--color-text)' }}>Learning cycles</h2><p className="text-xs mt-1" style={muted}>प्रत्येक Learning Cycle चा निकाल येथे नोंदवला जातो. कच्चे संवाद किंवा मूळ प्रशिक्षण डेटा येथे साठवला जात नाही.</p></div>
        {runs.length === 0 && <p className="rounded-xl p-5 text-sm text-center" style={{ ...panel, ...muted }}>अजून Learning Cycle नोंदलेली नाही.</p>}
        {runs.map(r => <article key={r.id} className="rounded-xl p-4 space-y-2" style={panel}><div className="flex flex-wrap justify-between gap-2"><strong className="text-sm" style={{ color: 'var(--color-text)' }}>{r.summary || 'Learning cycle'}</strong><span className="text-xs rounded-full px-2 py-1" style={{ background: 'var(--color-bg-secondary)', ...muted }}>{r.status}</span></div><p className="text-xs" style={muted}>{dateLabel(r.created_at)}</p><pre className="text-xs whitespace-pre-wrap break-words overflow-x-auto" style={muted}>{JSON.stringify(r.details, null, 2)}</pre></article>)}
      </section>}

      {tab === 'traces' && <section className="space-y-3">
        <form onSubmit={e => { e.preventDefault(); void refresh(); }} className="flex gap-2"><div className="flex-1 relative"><Search size={15} className="absolute left-3 top-1/2 -translate-y-1/2" style={muted}/><input value={query} onChange={e => setQuery(e.target.value)} placeholder="संवाद किंवा निकाल शोधा..." className="w-full rounded-lg pl-9 pr-3 py-2 text-sm" style={panel}/></div><button type="submit" className="rounded-lg px-4 py-2 text-sm" style={button}>शोधा</button></form>
        {traces.length === 0 && <p className="rounded-xl p-5 text-sm text-center" style={{ ...panel, ...muted }}>जुळणारे Trace सापडले नाहीत.</p>}
        {traces.map(t => <article key={t.id} className="rounded-xl p-4 space-y-2" style={panel}><div className="flex flex-wrap justify-between gap-2"><strong className="text-sm" style={{ color: 'var(--color-text)' }}>{t.query || 'रिकामी विनंती'}</strong><span className="text-xs" style={muted}>{t.outcome || 'unknown'}</span></div><p className="text-xs" style={muted}>{dateLabel(t.created_at)} · {t.agent || 'Agent'} · {t.model || 'Model'}</p><p className="text-sm whitespace-pre-wrap break-words" style={muted}>{t.result || 'निकाल उपलब्ध नाही'}</p></article>)}
      </section>}
    </div>
  </div>;
}
