import { useCallback, useEffect, useMemo, useState } from 'react';
import { Download, FilePlus2, FileText, Loader2, Save, Search, Trash2 } from 'lucide-react';
import {
  deleteDocument,
  exportDocument,
  fetchDocumentTemplates,
  fetchDocuments,
  saveDocument,
  type CreatorDocument,
  type DocumentTemplate,
} from '../lib/document-creator';

type Draft = {
  title: string;
  template: string;
  format: 'markdown' | 'text';
  content: string;
};

const emptyDraft: Draft = { title: '', template: 'blank', format: 'markdown', content: '' };

export function DocumentCreatorPage() {
  const [templates, setTemplates] = useState<DocumentTemplate[]>([]);
  const [documents, setDocuments] = useState<CreatorDocument[]>([]);
  const [selectedId, setSelectedId] = useState('');
  const [draft, setDraft] = useState<Draft>(emptyDraft);
  const [query, setQuery] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const selected = useMemo(() => documents.find((item) => item.id === selectedId), [documents, selectedId]);

  const refresh = useCallback(async (search = query) => {
    const rows = await fetchDocuments(search);
    setDocuments(rows);
    if (selectedId && !rows.some((row) => row.id === selectedId)) setSelectedId('');
  }, [query, selectedId]);

  useEffect(() => {
    let active = true;
    Promise.all([fetchDocumentTemplates(), fetchDocuments()])
      .then(([available, rows]) => {
        if (!active) return;
        setTemplates(available);
        setDocuments(rows);
      })
      .catch((reason: unknown) => setError(reason instanceof Error ? reason.message : 'दस्तऐवज लोड झाले नाहीत.'));
    return () => { active = false; };
  }, []);

  useEffect(() => {
    if (selected) {
      setDraft({ title: selected.title, template: selected.template, format: selected.format, content: selected.content });
    }
  }, [selected]);

  const startNew = () => {
    setSelectedId('');
    setDraft(emptyDraft);
    setError('');
  };

  const handleSave = async () => {
    setBusy(true);
    setError('');
    try {
      const saved = await saveDocument(draft, selectedId || undefined);
      setSelectedId(saved.id);
      await refresh();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'दस्तऐवज जतन करता आला नाही.');
    } finally {
      setBusy(false);
    }
  };

  const handleDelete = async () => {
    if (!selectedId || !window.confirm('हा दस्तऐवज कायमचा हटवायचा आहे का?')) return;
    setBusy(true);
    try {
      await deleteDocument(selectedId);
      startNew();
      await refresh();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'दस्तऐवज हटवता आला नाही.');
    } finally {
      setBusy(false);
    }
  };

  const handleExport = async () => {
    if (!selectedId) {
      setError('डाउनलोड करण्यापूर्वी दस्तऐवज जतन करा.');
      return;
    }
    try {
      const file = await exportDocument(selectedId);
      const url = URL.createObjectURL(new Blob([file.content], { type: file.media_type }));
      const anchor = document.createElement('a');
      anchor.href = url;
      anchor.download = file.filename;
      anchor.click();
      URL.revokeObjectURL(url);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'डाउनलोड तयार करता आला नाही.');
    }
  };

  const fieldStyle = {
    background: 'var(--color-bg-secondary)',
    color: 'var(--color-text)',
    border: '1px solid var(--color-border)',
  };

  return (
    <div className="flex-1 overflow-y-auto px-4 py-6 md:px-8 md:py-10">
      <div className="mx-auto grid max-w-6xl gap-5 lg:grid-cols-[280px_minmax(0,1fr)]">
        <aside className="rounded-xl p-4" style={{ background: 'var(--color-surface)', border: '1px solid var(--color-border)' }}>
          <div className="mb-4 flex items-center justify-between gap-2">
            <h2 className="font-semibold" style={{ color: 'var(--color-text)' }}>माझे दस्तऐवज</h2>
            <button onClick={startNew} className="rounded-lg p-2" style={fieldStyle} aria-label="नवीन दस्तऐवज">
              <FilePlus2 size={16} />
            </button>
          </div>
          <label className="mb-3 flex items-center gap-2 rounded-lg px-3 py-2" style={fieldStyle}>
            <Search size={15} />
            <input value={query} onChange={(event) => { setQuery(event.target.value); void refresh(event.target.value); }} placeholder="शोधा..." className="min-w-0 flex-1 bg-transparent text-sm outline-none" />
          </label>
          <div className="space-y-1">
            {documents.map((item) => (
              <button key={item.id} onClick={() => setSelectedId(item.id)} className="flex w-full items-center gap-2 rounded-lg px-3 py-2 text-left text-sm" style={{ background: selectedId === item.id ? 'var(--color-accent-subtle)' : 'transparent', color: 'var(--color-text)' }}>
                <FileText size={15} className="shrink-0" />
                <span className="truncate">{item.title}</span>
              </button>
            ))}
            {documents.length === 0 && <p className="py-5 text-center text-xs" style={{ color: 'var(--color-text-tertiary)' }}>अजून दस्तऐवज नाहीत.</p>}
          </div>
        </aside>

        <section className="rounded-xl p-4 md:p-6" style={{ background: 'var(--color-surface)', border: '1px solid var(--color-border)' }}>
          <header className="mb-5 flex flex-wrap items-center justify-between gap-3">
            <div>
              <h1 className="text-xl font-semibold" style={{ color: 'var(--color-text)' }}>Smart Document Creator</h1>
              <p className="mt-1 text-sm" style={{ color: 'var(--color-text-secondary)' }}>पत्र, अहवाल, प्रस्ताव आणि प्रकल्प आराखडे तयार करा.</p>
            </div>
            <div className="flex flex-wrap gap-2">
              <button onClick={handleSave} disabled={busy || !draft.title.trim()} className="flex items-center gap-2 rounded-lg px-3 py-2 text-sm disabled:opacity-50" style={{ background: 'var(--color-accent)', color: 'white' }}>
                {busy ? <Loader2 size={15} className="animate-spin" /> : <Save size={15} />} जतन करा
              </button>
              <button onClick={handleExport} disabled={!selectedId} className="flex items-center gap-2 rounded-lg px-3 py-2 text-sm disabled:opacity-50" style={fieldStyle}>
                <Download size={15} /> डाउनलोड
              </button>
              <button onClick={handleDelete} disabled={!selectedId || busy} className="rounded-lg p-2 disabled:opacity-50" style={fieldStyle} aria-label="दस्तऐवज हटवा">
                <Trash2 size={15} />
              </button>
            </div>
          </header>

          {error && <p role="alert" className="mb-3 rounded-lg p-3 text-sm" style={{ color: 'var(--color-error)', background: 'var(--color-bg-secondary)' }}>{error}</p>}
          <div className="grid gap-3 sm:grid-cols-2">
            <label className="grid gap-1 text-sm" style={{ color: 'var(--color-text-secondary)' }}>
              दस्तऐवजाचे नाव
              <input value={draft.title} onChange={(event) => setDraft({ ...draft, title: event.target.value })} maxLength={200} placeholder="उदा. कामाचा अहवाल" className="rounded-lg px-3 py-2 outline-none" style={fieldStyle} />
            </label>
            <label className="grid gap-1 text-sm" style={{ color: 'var(--color-text-secondary)' }}>
              नमुना
              <select value={draft.template} onChange={(event) => setDraft({ ...draft, template: event.target.value })} className="rounded-lg px-3 py-2 outline-none" style={fieldStyle}>
                {templates.map((template) => <option key={template.id} value={template.id}>{template.label}</option>)}
              </select>
            </label>
            <label className="grid gap-1 text-sm sm:col-span-2" style={{ color: 'var(--color-text-secondary)' }}>
              मजकूर
              <textarea value={draft.content} onChange={(event) => setDraft({ ...draft, content: event.target.value })} rows={15} maxLength={200000} placeholder="दस्तऐवजाचा मजकूर येथे लिहा..." className="w-full resize-y rounded-lg px-3 py-3 font-mono text-sm outline-none" style={fieldStyle} />
            </label>
            <label className="grid gap-1 text-sm" style={{ color: 'var(--color-text-secondary)' }}>
              फाइल प्रकार
              <select value={draft.format} onChange={(event) => setDraft({ ...draft, format: event.target.value as 'markdown' | 'text' })} className="rounded-lg px-3 py-2 outline-none" style={fieldStyle}>
                <option value="markdown">Markdown (.md)</option>
                <option value="text">Text (.txt)</option>
              </select>
            </label>
          </div>
          <p className="mt-3 text-xs" style={{ color: 'var(--color-text-tertiary)' }}>नमुना निवडल्यावर शीर्षके व विभाग आपोआप मांडले जातात. मजकूर तुम्ही संपादित करू शकता; दस्तऐवज स्वतंत्र स्थानिक SQLite संचयात राहतो.</p>
        </section>
      </div>
    </div>
  );
}
