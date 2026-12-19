import { useCallback, useEffect, useState, type FormEvent } from 'react';
import { toast } from 'sonner';
import { CheckCircle2, Lightbulb, Plus, X } from 'lucide-react';
import { apiFetch } from '../../lib/api';

type Suggestion = {
  id: string; title: string; details: string; due_at: string;
  priority: number; score: number; reason: string; suggested_action: string;
};

export function AutoSuggestPanel() {
  const [items, setItems] = useState<Suggestion[]>([]);
  const [title, setTitle] = useState('');
  const [details, setDetails] = useState('');
  const [dueAt, setDueAt] = useState('');
  const [priority, setPriority] = useState(50);
  const [busy, setBusy] = useState(false);

  const refresh = useCallback(async () => {
    const response = await apiFetch('/v1/auto-suggest');
    if (!response.ok) throw new Error('सूचना मिळवता आल्या नाहीत.');
    setItems((await response.json()).items ?? []);
  }, []);

  useEffect(() => { void refresh().catch(() => undefined); }, [refresh]);

  const add = async (event: FormEvent) => {
    event.preventDefault();
    if (!title.trim()) return;
    setBusy(true);
    try {
      const response = await apiFetch('/v1/auto-suggest', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ title: title.trim(), details: details.trim(), due_at: dueAt, priority }),
      });
      if (!response.ok) throw new Error('सूचना जतन झाली नाही.');
      setTitle(''); setDetails(''); setDueAt(''); setPriority(50);
      await refresh();
      toast.success('सूचना जतन झाली.');
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'सूचना जतन करता आली नाही.');
    } finally { setBusy(false); }
  };

  const update = async (id: string, action: 'complete' | 'dismiss') => {
    try {
      const response = await apiFetch(`/v1/auto-suggest/${encodeURIComponent(id)}/${action}`, { method: 'POST' });
      if (!response.ok) throw new Error('स्थिती बदलता आली नाही.');
      await refresh();
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'स्थिती बदलता आली नाही.');
    }
  };

  return (
    <section className="mx-auto w-full max-w-3xl space-y-4 p-4">
      <header>
        <h2 className="flex items-center gap-2 text-lg font-semibold"><Lightbulb className="h-5 w-5 text-cyan-500" /> स्वयंचलित सूचना</h2>
        <p className="text-xs text-muted-foreground">स्वतंत्र स्थानिक डेटाबेसमधील कामांना प्राधान्य आणि मुदतीनुसार क्रम दिला जातो. कोणतीही कृती आपोआप केली जात नाही.</p>
      </header>
      <form onSubmit={add} className="space-y-3 rounded-xl border border-border p-4">
        <input value={title} onChange={e => setTitle(e.target.value)} required maxLength={180} placeholder="कामाचे शीर्षक" className="w-full rounded-lg border border-border bg-background px-3 py-2 text-sm" />
        <textarea value={details} onChange={e => setDetails(e.target.value)} maxLength={3000} rows={2} placeholder="सूचवलेले पुढील पाऊल / तपशील" className="w-full rounded-lg border border-border bg-background px-3 py-2 text-sm" />
        <label className="block text-xs text-muted-foreground">मुदत
          <input type="datetime-local" value={dueAt} onChange={e => setDueAt(e.target.value)} className="mt-1 w-full rounded-lg border border-border bg-background px-3 py-2 text-sm" />
        </label>
        <label className="block text-xs text-muted-foreground">प्राधान्य: {priority}/100
          <input type="range" min={0} max={100} value={priority} onChange={e => setPriority(Number(e.target.value))} className="w-full" />
        </label>
        <button type="submit" disabled={busy || !title.trim()} className="inline-flex items-center gap-2 rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground disabled:opacity-50"><Plus className="h-4 w-4" /> सूचना जोडा</button>
      </form>
      <div className="space-y-2">
        <h3 className="text-sm font-semibold">प्राधान्यक्रमानुसार सूचना ({items.length})</h3>
        {items.length === 0 ? <p className="rounded-lg border border-dashed border-border p-4 text-center text-sm text-muted-foreground">अजून सूचना नाही.</p> : items.map(item => (
          <article key={item.id} className="space-y-2 rounded-xl border border-border p-3">
            <div className="flex items-center justify-between gap-2"><p className="text-sm font-semibold">{item.title}</p><span className="rounded-full bg-muted px-2 py-1 text-xs">{item.score}/100</span></div>
            <p className="text-xs text-muted-foreground">{item.reason}</p>
            <p className="text-sm">{item.suggested_action}</p>
            {item.due_at && <p className="text-xs text-muted-foreground">मुदत: {new Date(item.due_at).toLocaleString()}</p>}
            <div className="flex gap-2">
              <button type="button" onClick={() => void update(item.id, 'complete')} className="inline-flex items-center gap-1 rounded-lg border border-border px-3 py-2 text-xs"><CheckCircle2 className="h-4 w-4" /> पूर्ण</button>
              <button type="button" onClick={() => void update(item.id, 'dismiss')} className="inline-flex items-center gap-1 rounded-lg border border-border px-3 py-2 text-xs"><X className="h-4 w-4" /> काढा</button>
            </div>
          </article>
        ))}
      </div>
    </section>
  );
}
