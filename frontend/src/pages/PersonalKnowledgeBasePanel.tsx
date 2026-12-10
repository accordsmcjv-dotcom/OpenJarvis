import { useCallback, useEffect, useState, type FormEvent } from 'react';
import { BookOpen, Pencil, Plus, RefreshCw, Search, Trash2, X } from 'lucide-react';
import {
  deletePersonalKnowledgeItem,
  fetchPersonalKnowledgeItems,
  savePersonalKnowledgeItem,
  searchPersonalKnowledgeItems,
  type PersonalKnowledgeItem,
} from '../lib/personal-knowledge-base';

const panel = { background: 'var(--color-surface)', border: '1px solid var(--color-border)' };
const muted = { color: 'var(--color-text-secondary)' };
const button = { background: 'var(--color-bg-secondary)', color: 'var(--color-text)', border: '1px solid var(--color-border)' };

export function PersonalKnowledgeBasePanel() {
  const [items, setItems] = useState<PersonalKnowledgeItem[]>([]);
  const [query, setQuery] = useState('');
  const [title, setTitle] = useState('');
  const [content, setContent] = useState('');
  const [source, setSource] = useState('');
  const [tags, setTags] = useState('');
  const [editingId, setEditingId] = useState('');
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  const refresh = useCallback(async (search = '') => {
    setLoading(true);
    setError('');
    try {
      const results = search.trim()
        ? await searchPersonalKnowledgeItems(search.trim())
        : await fetchPersonalKnowledgeItems();
      setItems(results);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'माहिती मिळवता आली नाही.');
    } finally {
      setLoading(false);
    }
  }, [query]);

  useEffect(() => { void refresh(''); }, [refresh]);

  const resetForm = () => {
    setTitle('');
    setContent('');
    setSource('');
    setTags('');
    setEditingId('');
  };

  const save = async (event: FormEvent) => {
    event.preventDefault();
    if (!title.trim() || !content.trim()) {
      setError('शीर्षक आणि माहिती भरणे आवश्यक आहे.');
      return;
    }
    setSaving(true);
    setError('');
    try {
      await savePersonalKnowledgeItem({
        title: title.trim(),
        content: content.trim(),
        source: source.trim(),
        tags: tags.split(',').map(tag => tag.trim()).filter(Boolean),
        ...(editingId ? { item_id: editingId } : {}),
      });
      resetForm();
      await refresh('');
      setQuery('');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'माहिती जतन करता आली नाही.');
    } finally {
      setSaving(false);
    }
  };

  const edit = (item: PersonalKnowledgeItem) => {
    setEditingId(item.id);
    setTitle(item.title);
    setContent(item.content);
    setSource(item.source);
    setTags(item.tags.join(', '));
    setError('');
  };

  const remove = async (id: string) => {
    try {
      await deletePersonalKnowledgeItem(id);
      setItems(current => current.filter(item => item.id !== id));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'माहिती हटवता आली नाही.');
    }
  };

  const submitSearch = (event: FormEvent) => {
    event.preventDefault();
    void refresh(query);
  };

  return (
    <section className="space-y-4">
      <header>
        <h2 className="flex items-center gap-2 text-lg font-semibold" style={{ color: 'var(--color-text)' }}>
          <BookOpen className="h-5 w-5" /> Personal Knowledge Base
        </h2>
        <p className="mt-1 text-xs" style={muted}>
          फक्त तुम्ही स्पष्टपणे जतन केलेली माहिती स्वतंत्र स्थानिक डेटाबेसमध्ये साठवली जाते.
        </p>
      </header>

      {error && <p role="alert" className="rounded-lg p-3 text-sm" style={{ color: 'var(--color-error)' }}>{error}</p>}

      <form onSubmit={save} className="space-y-3 rounded-xl p-4" style={panel}>
        <h3 className="text-sm font-semibold">{editingId ? 'माहिती बदला' : 'नवीन माहिती जतन करा'}</h3>
        <input value={title} onChange={event => setTitle(event.target.value)} maxLength={200} required
          placeholder="शीर्षक" className="w-full rounded-lg px-3 py-2 text-sm" style={panel} />
        <textarea value={content} onChange={event => setContent(event.target.value)} maxLength={20000} rows={4} required
          placeholder="जतन करायची माहिती" className="w-full rounded-lg px-3 py-2 text-sm" style={panel} />
        <input value={source} onChange={event => setSource(event.target.value)} maxLength={500}
          placeholder="स्रोत (ऐच्छिक)" className="w-full rounded-lg px-3 py-2 text-sm" style={panel} />
        <input value={tags} onChange={event => setTags(event.target.value)}
          placeholder="Tags — स्वल्पविरामाने वेगळे करा" className="w-full rounded-lg px-3 py-2 text-sm" style={panel} />
        <div className="flex flex-wrap gap-2">
          <button type="submit" disabled={saving} className="inline-flex items-center gap-2 rounded-lg px-4 py-2 text-sm disabled:opacity-50"
            style={{ background: 'var(--color-accent)', color: 'white' }}>
            <Plus size={15} /> {saving ? 'जतन करत आहे...' : editingId ? 'बदल जतन करा' : 'जतन करा'}
          </button>
          {editingId && <button type="button" onClick={resetForm} className="inline-flex items-center gap-2 rounded-lg px-3 py-2 text-sm" style={button}>
            <X size={15} /> रद्द करा
          </button>}
        </div>
      </form>

      <form onSubmit={submitSearch} className="flex gap-2">
        <input value={query} onChange={event => setQuery(event.target.value)} maxLength={300}
          placeholder="जतन केलेल्या माहितीत शोधा..." className="min-w-0 flex-1 rounded-lg px-3 py-2 text-sm" style={panel} />
        <button type="submit" disabled={loading} className="inline-flex items-center gap-2 rounded-lg px-3 py-2 text-sm" style={button}>
          <Search size={15} /> शोधा
        </button>
        {query && <button type="button" onClick={() => { setQuery(''); void refresh(''); }} className="rounded-lg px-3 py-2 text-sm" style={button}>सर्व</button>}
      </form>

      <div className="flex items-center justify-between gap-2">
        <h3 className="text-sm font-semibold">जतन केलेल्या नोंदी ({items.length})</h3>
        <div className="flex items-center gap-2">
          {loading && <span className="text-xs" style={muted}>लोड होत आहे...</span>}
          <button type="button" aria-label="Refresh Personal Knowledge Base" onClick={() => void refresh(query)} disabled={loading} className="rounded-lg p-2 disabled:opacity-50" style={button}><RefreshCw size={15} className={loading ? "animate-spin" : ""} /></button>
        </div>
      </div>
      {items.length === 0 && !loading && <p className="rounded-xl p-5 text-center text-sm" style={{ ...panel, ...muted }}>
        {query ? 'या शोधासाठी नोंदी सापडल्या नाहीत.' : 'अजून कोणतीही नोंद जतन केलेली नाही.'}
      </p>}
      {items.map(item => (
        <article key={item.id} className="space-y-2 rounded-xl p-4" style={panel}>
          <div className="flex items-start justify-between gap-3">
            <div className="min-w-0">
              <h4 className="break-words text-sm font-semibold" style={{ color: 'var(--color-text)' }}>{item.title}</h4>
              {item.source && <p className="mt-1 text-xs" style={muted}>स्रोत: {item.source}</p>}
            </div>
            <div className="flex shrink-0 gap-1">
              <button type="button" aria-label="माहिती बदला" title="माहिती बदला" onClick={() => edit(item)} className="rounded-lg p-2" style={button}><Pencil size={15} /></button>
              <button type="button" aria-label="माहिती हटवा" title="माहिती हटवा" onClick={() => void remove(item.id)} className="rounded-lg p-2" style={button}><Trash2 size={15} /></button>
            </div>
          </div>
          <p className="whitespace-pre-wrap break-words text-sm" style={muted}>{item.content}</p>
          {item.tags.length > 0 && <div className="flex flex-wrap gap-1">{item.tags.map(tag => <span key={tag} className="rounded-full px-2 py-1 text-xs" style={{ background: 'var(--color-bg-secondary)', ...muted }}>{tag}</span>)}</div>}
          <p className="text-xs" style={muted}>अद्ययावत: {new Date(item.updated_at).toLocaleString('mr-IN')}</p>
        </article>
      ))}
    </section>
  );
}
