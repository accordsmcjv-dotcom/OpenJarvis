import { useCallback, useEffect, useRef, useState, type FormEvent } from 'react';
import { CalendarClock, Check, Plus, RefreshCw } from 'lucide-react';
import { toast } from 'sonner';
import { apiFetch } from '../../lib/api';
import { useAppStore } from '../../lib/store';
import { useTtsStore } from '../../lib/tts';

type FollowUp = {
  id: string;
  title: string;
  due_at: string;
  context: string;
  source: string;
  status: 'active' | 'completed';
};

export function FollowUpsPanel() {
  const [items, setItems] = useState<FollowUp[]>([]);
  const [title, setTitle] = useState('');
  const [dueAt, setDueAt] = useState('');
  const [busy, setBusy] = useState(false);
  const notifiedRef = useRef(new Set<string>());
  const voiceOutputEnabled = useAppStore((state) => state.settings.voiceOutputEnabled);
  const speak = useTtsStore((state) => state.speak);

  const refresh = useCallback(async () => {
    const response = await apiFetch('/v1/follow-ups?status=active');
    if (!response.ok) throw new Error('स्मरणपत्रे मिळाली नाहीत.');
    const data = await response.json();
    setItems(data.items ?? []);
  }, []);

  useEffect(() => {
    let cancelled = false;
    const checkDue = async () => {
      try {
        const response = await apiFetch('/v1/follow-ups?status=active');
        if (!response.ok) return;
        const data = await response.json();
        if (cancelled) return;
        const active: FollowUp[] = data.items ?? [];
        setItems(active);
        const now = Date.now();
        for (const item of active) {
          if (new Date(item.due_at).getTime() <= now && !notifiedRef.current.has(item.id)) {
            notifiedRef.current.add(item.id);
            toast('फॉलो-अपची वेळ झाली', { description: item.title, duration: 10000 });
            if (voiceOutputEnabled) {
              void speak(`follow-up-${item.id}`, `आपले काम पूर्ण झाले का? ${item.title}. पूर्ण झाले असल्यास पूर्ण करा, अन्यथा पाच, दहा किंवा पंधरा मिनिटांनी पुन्हा आठवण करून देऊ शकतो.`);
            }
          }
        }
      } catch {
        // Keep the last reminder list during temporary network failures.
      }
    };
    void checkDue();
    const interval = window.setInterval(() => void checkDue(), 60000);
    return () => { cancelled = true; window.clearInterval(interval); };
  }, [voiceOutputEnabled, speak]);

  const create = async (event: FormEvent) => {
    event.preventDefault();
    if (!title.trim() || !dueAt) return;
    setBusy(true);
    try {
      const response = await apiFetch('/v1/follow-ups', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ title: title.trim(), due_at: new Date(dueAt).toISOString() }),
      });
      if (!response.ok) {
        const body = await response.json().catch(() => ({}));
        throw new Error(body.detail ?? 'स्मरणपत्र जतन झाले नाही.');
      }
      setTitle('');
      setDueAt('');
      await refresh();
      toast.success('स्मरणपत्र जतन झाले.');
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'त्रुटी आली.');
    } finally {
      setBusy(false);
    }
  };

  const snooze = async (id: string, minutes: 5 | 10 | 15) => {
    try {
      const response = await apiFetch('/v1/follow-ups/snooze', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ follow_up_id: id, minutes }),
      });
      if (!response.ok) {
        const body = await response.json().catch(() => ({}));
        throw new Error(body.detail ?? 'पुन्हा सूचना ठरवता आली नाही.');
      }
      notifiedRef.current.delete(id);
      await refresh();
      toast.success(`${minutes} मिनिटांनी पुन्हा विचारेन.`);
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'त्रुटी आली.');
    }
  };

  const complete = async (id: string) => {
    try {
      const response = await apiFetch('/v1/follow-ups/complete', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ follow_up_id: id }),
      });
      if (!response.ok) throw new Error('स्मरणपत्र पूर्ण करता आले नाही.');
      await refresh();
      toast.success('स्मरणपत्र पूर्ण झाले.');
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'त्रुटी आली.');
    }
  };

  return (
    <section className="mx-auto w-full max-w-3xl space-y-4 p-4">
      <header className="flex items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <CalendarClock className="h-5 w-5 text-cyan-500" />
          <h2 className="text-lg font-semibold">स्मार्ट फॉलो-अप</h2>
        </div>
        <button type="button" onClick={() => void refresh().catch((e) => toast.error(e.message))} className="rounded-lg p-2 hover:bg-muted" aria-label="Refresh reminders">
          <RefreshCw className="h-4 w-4" />
        </button>
      </header>

      <form onSubmit={create} className="grid gap-3 rounded-xl border border-border p-4 sm:grid-cols-[1fr_auto]">
        <div className="space-y-3">
          <input value={title} onChange={(e) => setTitle(e.target.value)} required maxLength={200} placeholder="कशाचा फॉलो-अप करायचा?" className="w-full rounded-lg border border-border bg-background px-3 py-2 text-sm" />
          <input type="datetime-local" value={dueAt} onChange={(e) => setDueAt(e.target.value)} required className="w-full rounded-lg border border-border bg-background px-3 py-2 text-sm" />
        </div>
        <button type="submit" disabled={busy || !title.trim() || !dueAt} className="inline-flex items-center justify-center gap-2 self-end rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground disabled:opacity-50">
          <Plus className="h-4 w-4" /> जतन करा
        </button>
      </form>

      <div className="space-y-2">
        {items.length === 0 ? (
          <p className="rounded-xl border border-dashed border-border p-6 text-center text-sm text-muted-foreground">सध्या कोणतेही सक्रिय स्मरणपत्र नाही.</p>
        ) : items.map((item) => (
          <article key={item.id} className="flex items-center justify-between gap-3 rounded-xl border border-border p-3">
            <div className="min-w-0 flex-1">
              <p className="break-words text-sm font-medium">{item.title}</p>
              <p className="mt-1 text-xs text-muted-foreground">{new Date(item.due_at).toLocaleString()}</p>
              {new Date(item.due_at).getTime() <= Date.now() && (
                <div className="mt-2 flex flex-wrap items-center gap-2">
                  <span className="w-full text-xs font-medium text-amber-600">हे काम पूर्ण झाले का?</span>
                  {[5, 10, 15].map((minutes) => (
                    <button key={minutes} type="button" onClick={() => void snooze(item.id, minutes as 5 | 10 | 15)} className="rounded-lg border border-border px-2 py-1 text-xs hover:bg-muted">
                      {minutes} मिनिटे
                    </button>
                  ))}
                </div>
              )}
            </div>
            <button type="button" onClick={() => void complete(item.id)} className="inline-flex shrink-0 items-center gap-1 rounded-lg border border-border px-3 py-2 text-xs hover:bg-muted">
              <Check className="h-3.5 w-3.5" /> पूर्ण
            </button>
          </article>
        ))}
      </div>
    </section>
  );
}
