import { useCallback, useEffect, useRef, useState, type FormEvent } from 'react';
import { Bell, CalendarClock, Check, Pencil, Plus, RefreshCw, Trash2, X } from 'lucide-react';
import { toast } from 'sonner';
import { apiFetch } from '../../lib/api';
import { useAppStore } from '../../lib/store';
import { useTtsStore } from '../../lib/tts';
import { requestSystemNotificationPermission, sendSystemNotification } from '../../lib/notifications';

type FollowUp = {
  id: string;
  title: string;
  due_at: string;
  context: string;
  source: string;
  status: 'active' | 'completed';
  completed_at?: string | null;
};

type FollowUpStatus = 'active' | 'completed' | 'all';

function toLocalDateTime(value: string): string {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return '';
  return new Date(date.getTime() - date.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
}

export function FollowUpsPanel() {
  const [items, setItems] = useState<FollowUp[]>([]);
  const [title, setTitle] = useState('');
  const [dueAt, setDueAt] = useState('');
  const [context, setContext] = useState('');
  const [source, setSource] = useState('');
  const [status, setStatus] = useState<FollowUpStatus>('active');
  const [editingId, setEditingId] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const notifiedRef = useRef(new Set<string>());
  const voiceOutputEnabled = useAppStore((state) => state.settings.voiceOutputEnabled);
  const speak = useTtsStore((state) => state.speak);

  const refresh = useCallback(async () => {
    const response = await apiFetch(`/v1/follow-ups?status=${status}`);
    if (!response.ok) throw new Error('स्मरणपत्रे मिळाली नाहीत.');
    const data = await response.json();
    setItems(data.items ?? []);
  }, [status]);

  useEffect(() => {
    let cancelled = false;
    const checkDue = async () => {
      try {
        const response = await apiFetch('/v1/follow-ups?status=active');
        if (!response.ok) return;
        const data = await response.json();
        if (cancelled) return;
        const active: FollowUp[] = data.items ?? [];
        if (status === 'active' || status === 'all') setItems((current) => {
          const completed = status === 'all' ? current.filter((item) => item.status === 'completed') : [];
          return [...active, ...completed];
        });
        const now = Date.now();
        for (const item of active) {
          if (new Date(item.due_at).getTime() <= now && !notifiedRef.current.has(item.id)) {
            notifiedRef.current.add(item.id);
            toast('स्मरणपत्राची वेळ झाली', { description: item.title, duration: 10000 });
            void sendSystemNotification('SHIVAM — स्मरणपत्र', item.title, item.id);
            if (voiceOutputEnabled) {
              void speak(`follow-up-${item.id}`, `तुमचे स्मरणपत्र: ${item.title}. काम पूर्ण झाले असल्यास पूर्ण करा; अन्यथा पाच, दहा किंवा पंधरा मिनिटांनी पुन्हा आठवण करून देऊ शकतो.`);
            }
          }
        }
      } catch {
        // Keep the last reminder list during temporary network failures.
      }
    };
    void refresh().catch((error) => toast.error(error.message));
    void checkDue();
    const interval = window.setInterval(() => {
      void refresh().catch(() => undefined);
      void checkDue();
    }, 60000);
    return () => { cancelled = true; window.clearInterval(interval); };
  }, [status, refresh, voiceOutputEnabled, speak]);

  const resetForm = () => {
    setEditingId(null);
    setTitle('');
    setDueAt('');
    setContext('');
    setSource('');
  };

  const save = async (event: FormEvent) => {
    event.preventDefault();
    if (!title.trim() || !dueAt) return;
    setBusy(true);
    try {
      const response = await apiFetch(
        editingId ? `/v1/follow-ups/${encodeURIComponent(editingId)}` : '/v1/follow-ups',
        {
          method: editingId ? 'PUT' : 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            title: title.trim(),
            due_at: new Date(dueAt).toISOString(),
            context: context.trim(),
            source: source.trim(),
          }),
        },
      );
      if (!response.ok) {
        const body = await response.json().catch(() => ({}));
        throw new Error(body.detail ?? 'स्मरणपत्र जतन झाले नाही.');
      }
      resetForm();
      await refresh();
      toast.success(editingId ? 'स्मरणपत्र अद्ययावत झाले.' : 'स्मरणपत्र जतन झाले.');
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'त्रुटी आली.');
    } finally {
      setBusy(false);
    }
  };

  const edit = (item: FollowUp) => {
    setEditingId(item.id);
    setTitle(item.title);
    setDueAt(toLocalDateTime(item.due_at));
    setContext(item.context ?? '');
    setSource(item.source ?? '');
    setStatus('active');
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
      toast.success(`${minutes} मिनिटांनी पुन्हा आठवण करून देईन.`);
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'त्रुटी आली.');
    }
  };

  const remove = async (id: string) => {
    try {
      const response = await apiFetch(`/v1/follow-ups/${encodeURIComponent(id)}`, { method: 'DELETE' });
      if (!response.ok) throw new Error('स्मरणपत्र हटवता आले नाही.');
      setItems((current) => current.filter((item) => item.id !== id));
      if (editingId === id) resetForm();
      toast.success('स्मरणपत्र हटवले.');
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'त्रुटी आली.');
    }
  };

  const enableNotifications = async () => {
    const granted = await requestSystemNotificationPermission();
    if (granted) toast.success('सिस्टम सूचना परवानगी सुरू झाली.');
    else toast.error('सिस्टम सूचना परवानगी मिळाली नाही.');
  };

  return (
    <section className="mx-auto w-full max-w-3xl space-y-4 p-4">
      <header className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <CalendarClock className="h-5 w-5 text-cyan-500" />
          <h2 className="text-lg font-semibold">स्मार्ट रिमाइंडर्स</h2>
        </div>
        <div className="flex gap-2">
          <button type="button" onClick={() => void enableNotifications()} className="inline-flex items-center gap-2 rounded-lg border border-border px-3 py-2 text-xs hover:bg-muted">
            <Bell className="h-4 w-4" /> सूचना परवानगी
          </button>
          <button type="button" onClick={() => void refresh().catch((e) => toast.error(e.message))} className="rounded-lg p-2 hover:bg-muted" aria-label="Refresh reminders">
            <RefreshCw className="h-4 w-4" />
          </button>
        </div>
      </header>

      <form onSubmit={save} className="space-y-3 rounded-xl border border-border p-4">
        <h3 className="text-sm font-semibold">{editingId ? 'स्मरणपत्र संपादित करा' : 'नवीन स्मरणपत्र'}</h3>
        <input value={title} onChange={(e) => setTitle(e.target.value)} required maxLength={200} placeholder="कशाची आठवण हवी आहे?" className="w-full rounded-lg border border-border bg-background px-3 py-2 text-sm" />
        <input type="datetime-local" value={dueAt} onChange={(e) => setDueAt(e.target.value)} required className="w-full rounded-lg border border-border bg-background px-3 py-2 text-sm" />
        <textarea value={context} onChange={(e) => setContext(e.target.value)} maxLength={2000} rows={2} placeholder="तपशील (ऐच्छिक)" className="w-full rounded-lg border border-border bg-background px-3 py-2 text-sm" />
        <input value={source} onChange={(e) => setSource(e.target.value)} maxLength={200} placeholder="संबंधित व्यक्ती / काम (ऐच्छिक)" className="w-full rounded-lg border border-border bg-background px-3 py-2 text-sm" />
        <div className="flex flex-wrap gap-2">
          <button type="submit" disabled={busy || !title.trim() || !dueAt} className="inline-flex items-center gap-2 rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground disabled:opacity-50">
            <Plus className="h-4 w-4" /> {editingId ? 'बदल जतन करा' : 'जतन करा'}
          </button>
          {editingId && <button type="button" onClick={resetForm} className="inline-flex items-center gap-2 rounded-lg border border-border px-4 py-2 text-sm"><X className="h-4 w-4" /> रद्द करा</button>}
        </div>
        <p className="text-xs text-muted-foreground">देय वेळ तपासणी अॅप सुरू असताना दर मिनिटाला होते. लॉक स्क्रीन / अॅप बंद असताना सूचना देण्यासाठी स्वतंत्र Android पार्श्वभूमी सेवा आवश्यक आहे.</p>
      </form>

      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-sm font-semibold">स्मरणपत्रे ({items.length})</h3>
        <select value={status} onChange={(e) => setStatus(e.target.value as FollowUpStatus)} aria-label="स्मरणपत्र स्थिती" className="rounded-lg border border-border bg-background px-3 py-2 text-sm">
          <option value="active">सक्रिय</option>
          <option value="completed">पूर्ण</option>
          <option value="all">सर्व</option>
        </select>
      </div>
      {items.length === 0 ? (
        <p className="rounded-xl border border-dashed border-border p-6 text-center text-sm text-muted-foreground">या विभागात स्मरणपत्र नाही.</p>
      ) : items.map((item) => (
        <article key={item.id} className="flex items-start justify-between gap-3 rounded-xl border border-border p-3">
          <div className="min-w-0">
            <p className="break-words text-sm font-medium">{item.title}</p>
            <p className="mt-1 text-xs text-muted-foreground">{new Date(item.due_at).toLocaleString()}</p>
            {item.context && <p className="mt-1 whitespace-pre-wrap text-sm text-muted-foreground">{item.context}</p>}
            {item.source && <p className="mt-1 text-xs text-muted-foreground">संदर्भ: {item.source}</p>}
            {item.status === 'active' && new Date(item.due_at).getTime() <= Date.now() && (
              <div className="mt-2 flex flex-wrap items-center gap-2">
                <span className="w-full text-xs font-medium text-amber-600">हे काम पूर्ण झाले का?</span>
                {([5, 10, 15] as const).map((minutes) => (
                  <button key={minutes} type="button" onClick={() => void snooze(item.id, minutes)} className="rounded-lg border border-border px-2 py-1 text-xs hover:bg-muted">
                    {minutes} मिनिटे
                  </button>
                ))}
              </div>
            )}
            {item.status === 'completed' && <p className="mt-1 text-xs text-green-600">पूर्ण</p>}
          </div>
          <div className="flex shrink-0 gap-1">
            {item.status === 'active' && <>
              <button type="button" onClick={() => edit(item)} aria-label="स्मरणपत्र संपादित करा" className="rounded-lg p-2 hover:bg-muted"><Pencil className="h-4 w-4" /></button>
              <button type="button" onClick={() => void complete(item.id)} aria-label="स्मरणपत्र पूर्ण करा" className="rounded-lg p-2 hover:bg-muted"><Check className="h-4 w-4" /></button>
            </>}
            {item.status === 'active' && <button type="button" onClick={() => void remove(item.id)} aria-label="स्मरणपत्र हटवा" className="rounded-lg p-2 text-muted-foreground hover:bg-muted"><Trash2 className="h-4 w-4" /></button>}
          </div>
        </article>
      ))}
    </section>
  );
}
