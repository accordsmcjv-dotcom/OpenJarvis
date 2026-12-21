import { useCallback, useEffect, useMemo, useState } from 'react';
import { Download, FilePlus2, FileText, Loader2, Printer, Save, Search, Sparkles, Trash2 } from 'lucide-react';
import {
  deleteDocument,
  exportDocument,
  exportDocumentDocx,
  fetchDocumentTemplates,
  fetchDocuments,
  generateDocument,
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

function escapeHtml(value: string): string {
  return value.replace(/[&<>"']/g, (character) => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
  })[character] ?? character);
}

function openPrintView(title: string, content: string): boolean {
  const printWindow = window.open('', '_blank');
  if (!printWindow) return false;
  const rendered = content.split('\n').map((line) => {
    const safe = escapeHtml(line);
    if (line.startsWith('### ')) return `<h3>${escapeHtml(line.slice(4))}</h3>`;
    if (line.startsWith('## ')) return `<h2>${escapeHtml(line.slice(3))}</h2>`;
    if (line.startsWith('# ')) return `<h1>${escapeHtml(line.slice(2))}</h1>`;
    if (!line.trim()) return '<div class="space"></div>';
    return `<p>${safe}</p>`;
  }).join('');
  printWindow.document.open();
  printWindow.document.write(`<!doctype html><html><head><meta charset="utf-8"><title>${escapeHtml(title)}</title><style>
    body{font-family:Arial,"Noto Sans Devanagari",sans-serif;color:#111;max-width:800px;margin:40px auto;padding:0 24px;line-height:1.6}
    h1,h2,h3{break-after:avoid}p{white-space:pre-wrap;margin:0 0 8px}.space{height:8px}
    @page{margin:20mm}@media print{body{margin:0;max-width:none}}
  </style></head><body><h1>${escapeHtml(title)}</h1>${rendered}</body></html>`);
  printWindow.document.close();
  printWindow.focus();
  printWindow.onload = () => printWindow.print();
  return true;
}

export function DocumentCreatorPage() {
  const [templates, setTemplates] = useState<DocumentTemplate[]>([]);
  const [documents, setDocuments] = useState<CreatorDocument[]>([]);
  const [selectedId, setSelectedId] = useState('');
  const [draft, setDraft] = useState<Draft>(emptyDraft);
  const [query, setQuery] = useState('');
  const [aiInstructions, setAiInstructions] = useState('');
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
    setAiInstructions('');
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

  const handleGenerate = async () => {
    if (!draft.title.trim() || aiInstructions.trim().length < 3) {
      setError('AI मसुद्यासाठी दस्तऐवजाचे नाव आणि सूचना लिहा.');
      return;
    }
    setBusy(true);
    setError('');
    try {
      const generated = await generateDocument({
        title: draft.title,
        template: draft.template,
        instructions: aiInstructions.trim(),
      });
      setDraft((current) => ({ ...current, content: generated.content, format: 'markdown' }));
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'AI मसुदा तयार करता आला नाही.');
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

  const handleExportDocx = async () => {
    if (!selectedId) {
      setError('DOCX डाउनलोड करण्यापूर्वी दस्तऐवज जतन करा.');
      return;
    }
    try {
      const blob = await exportDocumentDocx(selectedId);
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement('a');
      anchor.href = url;
      anchor.download = `${draft.title.trim().replace(/[^A-Za-z0-9._-]+/g, '_') || 'document'}.docx`;
      anchor.click();
      URL.revokeObjectURL(url);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'DOCX तयार करता आला नाही.');
    }
  };

  const handlePrintPdf = () => {
    if (!draft.title.trim() || !draft.content.trim()) {
      setError('PDF तयार करण्यापूर्वी नाव आणि मजकूर भरा.');
      return;
    }
    if (!openPrintView(draft.title, draft.content)) {
      setError('नवीन विंडो उघडली नाही. ब्राउझरमध्ये pop-up परवानगी द्या.');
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
              <h1 className="text-xl font-semibold" style={{ color: 'var(--color-text)' }}>Smart Documents</h1>
              <p className="mt-1 text-sm" style={{ color: 'var(--color-text-secondary)' }}>दस्तऐवज तयार करा, संपादित करा आणि निर्यात करा.</p>
            </div>
            <div className="flex flex-wrap gap-2">
              <button onClick={handleSave} disabled={busy || !draft.title.trim()} className="flex items-center gap-2 rounded-lg px-3 py-2 text-sm disabled:opacity-50" style={{ background: 'var(--color-accent)', color: 'white' }}>
                {busy ? <Loader2 size={15} className="animate-spin" /> : <Save size={15} />} जतन करा
              </button>
              <button onClick={handleExport} disabled={!selectedId} className="flex items-center gap-2 rounded-lg px-3 py-2 text-sm disabled:opacity-50" style={fieldStyle}>
                <Download size={15} /> MD/TXT
              </button>
              <button onClick={handleExportDocx} disabled={!selectedId} className="flex items-center gap-2 rounded-lg px-3 py-2 text-sm disabled:opacity-50" style={fieldStyle}>
                <Download size={15} /> DOCX
              </button>
              <button onClick={handlePrintPdf} disabled={!draft.content.trim()} className="flex items-center gap-2 rounded-lg px-3 py-2 text-sm disabled:opacity-50" style={fieldStyle}>
                <Printer size={15} /> PDF / प्रिंट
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
            <label className="grid gap-1 text-sm sm:col-span-2">
              <span style={{ color: 'var(--color-text-secondary)' }}>AI मसुद्यासाठी सूचना (Gemini API आवश्यक)</span>
              <textarea value={aiInstructions} onChange={(event) => setAiInstructions(event.target.value)} rows={3} maxLength={5000} placeholder="उदा. मराठीत कामाचा मासिक अहवाल तयार करा..." className="w-full rounded-lg px-3 py-2 text-sm outline-none" style={fieldStyle} />
              <button onClick={handleGenerate} disabled={busy || !draft.title.trim() || aiInstructions.trim().length < 3} className="flex w-fit items-center gap-2 rounded-lg px-3 py-2 text-sm disabled:opacity-50" style={fieldStyle}>
                <Sparkles size={15} /> AI मसुदा तयार करा
              </button>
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
          <p className="mt-3 text-xs" style={{ color: 'var(--color-text-tertiary)' }}>AI मसुदा आधी संपादनासाठी दाखवला जातो; तुमच्या परवानगीशिवाय तो जतन किंवा पाठवला जात नाही. PDF साठी प्रिंट संवादातून “Save as PDF” निवडा.</p>
        </section>
      </div>
    </div>
  );
}
