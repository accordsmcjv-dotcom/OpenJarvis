import { useCallback, useEffect, useRef, useState, type FormEvent } from 'react';
import { toast } from 'sonner';
import { Bell, ClipboardPlus, Copy, MessageSquareText, Pencil, RefreshCw, Save, Search, Trash2, X } from 'lucide-react';
import { apiFetch } from '../../lib/api';

type Tab = 'alerts' | 'capture' | 'reply';
type AlertItem = { id: string; kind: string; title: string; reason: string; due_at: string; context: string };
type Capture = { id: string; title: string; content: string; category: string; created_at: string };
type Reply = { label: string; text: string };

export function WorkspaceAssistPanel() {
  const [tab, setTab] = useState<Tab>('alerts');
  const [busy, setBusy] = useState(false);
  const [alerts, setAlerts] = useState<AlertItem[]>([]);
  const [captures, setCaptures] = useState<Capture[]>([]);
  const [captureTitle, setCaptureTitle] = useState('');
  const [captureQuery, setCaptureQuery] = useState('');
  const [editingCaptureId, setEditingCaptureId] = useState<string | null>(null);
  const [captureContent, setCaptureContent] = useState('');
  const [category, setCategory] = useState('note');
  const [incoming, setIncoming] = useState('');
  const [replies, setReplies] = useState<Reply[]>([]);
  const notifiedAlertIds = useRef(new Set<string>());

  const refreshAlerts = useCallback(async () => {
    const response = await apiFetch('/v1/workspace/notifications');
    if (!response.ok) throw new Error('संदर्भ सूचना मिळाल्या नाहीत.');
    const items: AlertItem[] = (await response.json()).items ?? [];
    setAlerts(items);
    if ('Notification' in window && Notification.permission === 'granted') {
      items.slice(0, 3).forEach((item) => {
        if (notifiedAlertIds.current.has(item.id)) return;
        new Notification(item.title, { body: item.reason, tag: item.id });
        notifiedAlertIds.current.add(item.id);
      });
    }
  }, []);
  const refreshCaptures = useCallback(async () => {
    const params = new URLSearchParams({ query: captureQuery });
    const response = await apiFetch(`/v1/workspace/quick-captures?${params.toString()}`);
    if (!response.ok) throw new Error('Quick Capture नोंदी मिळाल्या नाहीत.');
    setCaptures((await response.json()).items ?? []);
  }, [captureQuery]);

  useEffect(() => {
    void refreshAlerts().catch(() => undefined);
    void refreshCaptures().catch(() => undefined);
  }, [refreshAlerts, refreshCaptures]);

  const dismissAlert = async (id: string) => {
    try {
      const response = await apiFetch('/v1/workspace/notifications/dismiss', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ notification_id: id }),
      });
      if (!response.ok) throw new Error('सूचना लपवता आली नाही.');
      setAlerts((current) => current.filter((item) => item.id !== id));
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'त्रुटी आली.');
    }
  };

  const enableSystemAlerts = async () => {
    if (!('Notification' in window)) {
      toast.error('या ब्राउझरमध्ये सिस्टम सूचना उपलब्ध नाहीत.');
      return;
    }
    const permission = await Notification.requestPermission();
    if (permission !== 'granted') {
      toast.error('सिस्टम सूचनांची परवानगी मिळाली नाही.');
      return;
    }
    try {
      await refreshAlerts();
      toast.success('सिस्टम सूचना सुरू झाल्या. सूचना फक्त संदर्भातील कामांवर आधारित असतील.');
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'सूचना तपासता आल्या नाहीत.');
    }
  };

  const saveCapture = async (event: FormEvent) => {
    event.preventDefault();
    if (!captureTitle.trim()) return;
    setBusy(true);
    try {
      const response = await apiFetch(editingCaptureId
        ? `/v1/workspace/quick-captures/${encodeURIComponent(editingCaptureId)}`
        : '/v1/workspace/quick-captures', {
        method: editingCaptureId ? 'PUT' : 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ title: captureTitle.trim(), content: captureContent.trim(), category }),
      });
      if (!response.ok) {
        const data = await response.json().catch(() => ({}));
        throw new Error(data.detail ?? 'नोंद जतन झाली नाही.');
      }
      setCaptureTitle(''); setCaptureContent(''); setEditingCaptureId(null);
      await refreshCaptures();
      toast.success(editingCaptureId ? 'नोंद अद्ययावत झाली.' : 'नोंद जतन झाली.');
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'नोंद जतन करता आली नाही.');
    } finally {
      setBusy(false);
    }
  };

  const editCapture = (item: Capture) => {
    setEditingCaptureId(item.id);
    setCaptureTitle(item.title);
    setCaptureContent(item.content);
    setCategory(item.category);
    setTab('capture');
  };

  const cancelCaptureEdit = () => {
    setEditingCaptureId(null);
    setCaptureTitle('');
    setCaptureContent('');
    setCategory('note');
  };

  const deleteCapture = async (id: string) => {
    try {
      const response = await apiFetch(`/v1/workspace/quick-captures/${encodeURIComponent(id)}`, { method: 'DELETE' });
      if (!response.ok) throw new Error('नोंद हटवता आली नाही.');
      setCaptures((current) => current.filter((item) => item.id !== id));
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'त्रुटी आली.');
    }
  };

  const createReplies = async (event: FormEvent) => {
    event.preventDefault();
    if (!incoming.trim()) return;
    setBusy(true);
    try {
      const response = await apiFetch('/v1/workspace/smart-replies', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: incoming.trim(), language: 'auto' }),
      });
      if (!response.ok) {
        const data = await response.json().catch(() => ({}));
        throw new Error(data.detail ?? 'उत्तर सुचवता आले नाही.');
      }
      setReplies((await response.json()).items ?? []);
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'उत्तर तयार करता आले नाही.');
    } finally {
      setBusy(false);
    }
  };

  const copyReply = async (text: string) => {
    try {
      await navigator.clipboard.writeText(text);
      toast.success('उत्तर कॉपी झाले. पाठवण्यापूर्वी तपासा.');
    } catch {
      toast.error('कॉपी करता आले नाही. उत्तर निवडून कॉपी करा.');
    }
  };

  const tabs = [
    { id: 'alerts' as const, label: 'संदर्भ सूचना', icon: Bell },
    { id: 'capture' as const, label: 'स्मार्ट नोट्स', icon: ClipboardPlus },
    { id: 'reply' as const, label: 'Smart Reply', icon: MessageSquareText },
  ];

  return (
    <section className="mx-auto w-full max-w-4xl space-y-4 p-4">
      <header className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold">स्मार्ट सहाय्य</h2>
          <p className="text-xs text-muted-foreground">कामाच्या संदर्भातील सूचना, झटपट नोंदी आणि संदेशासाठी उत्तरांचे मसुदे.</p>
        </div>
        <button type="button" onClick={() => {
          void refreshAlerts().catch((e) => toast.error(e.message));
          void refreshCaptures().catch((e) => toast.error(e.message));
        }} className="rounded-lg p-2 hover:bg-muted" aria-label="Refresh workspace assistance">
          <RefreshCw className="h-4 w-4" />
        </button>
      </header>
      <nav className="grid grid-cols-3 gap-2" aria-label="Smart assistance features">
        {tabs.map(({ id, label, icon: Icon }) => (
          <button key={id} type="button" onClick={() => setTab(id)} aria-pressed={tab === id}
            className={`inline-flex items-center justify-center gap-2 rounded-xl border px-2 py-3 text-xs sm:text-sm ${tab === id ? 'border-cyan-500 bg-cyan-500/10 text-cyan-700 dark:text-cyan-300' : 'border-border hover:bg-muted'}`}>
            <Icon className="h-4 w-4" />{label}
          </button>
        ))}
      </nav>

      {tab === 'alerts' && (
        <div className="space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <p className="text-xs text-muted-foreground">अपूर्ण पाठपुरावा, साइट भेटी आणि पुढील २४ तासांत देय कामे. ही सूचना अॅपमध्ये दिसते; बाह्य संदेश किंवा कृती आपोआप होत नाही.</p>
            <button type="button" onClick={() => void enableSystemAlerts()} className="rounded-lg border border-border px-3 py-2 text-xs hover:bg-muted">सिस्टम सूचना परवानगी</button>
          </div>
          {alerts.length === 0 ? <p className="rounded-lg border border-dashed border-border p-4 text-center text-sm text-muted-foreground">सध्या देय संदर्भ सूचना नाहीत.</p> : alerts.map((item) => (
            <article key={item.id} className="flex items-start justify-between gap-3 rounded-xl border border-border p-3">
              <div className="min-w-0 space-y-1">
                <p className="text-sm font-semibold">{item.title}</p>
                <p className="text-sm">{item.reason}</p>
                {item.context && <p className="text-xs text-muted-foreground">{item.context}</p>}
                <p className="text-xs text-muted-foreground">{new Date(item.due_at).toLocaleString()}</p>
              </div>
              <button type="button" onClick={() => void dismissAlert(item.id)} aria-label="सूचना लपवा" className="rounded-lg p-2 text-muted-foreground hover:bg-muted"><Trash2 className="h-4 w-4" /></button>
            </article>
          ))}
        </div>
      )}

      {tab === 'capture' && (
        <div className="space-y-4">
          <form onSubmit={saveCapture} className="space-y-3 rounded-xl border border-border p-4">
            <h3 className="flex items-center gap-2 text-sm font-semibold"><ClipboardPlus className="h-4 w-4 text-cyan-500" /> {editingCaptureId ? 'नोंद संपादित करा' : 'पटकन नोंद जतन करा'}</h3>
            <input value={captureTitle} onChange={(e) => setCaptureTitle(e.target.value)} required maxLength={180} placeholder="शीर्षक" className="w-full rounded-lg border border-border bg-background px-3 py-2 text-sm" />
            <select value={category} onChange={(e) => setCategory(e.target.value)} className="w-full rounded-lg border border-border bg-background px-3 py-2 text-sm">
              <option value="note">नोंद</option><option value="task">काम</option><option value="idea">कल्पना</option><option value="contact">संपर्क</option><option value="reminder">आठवण</option>
            </select>
            <textarea value={captureContent} onChange={(e) => setCaptureContent(e.target.value)} maxLength={12000} rows={3} placeholder="तपशील (ऐच्छिक)" className="w-full rounded-lg border border-border bg-background px-3 py-2 text-sm" />
            <div className="flex flex-wrap gap-2"><button type="submit" disabled={busy || !captureTitle.trim()} className="inline-flex items-center gap-2 rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground disabled:opacity-50"><Save className="h-4 w-4" /> {editingCaptureId ? 'बदल जतन करा' : 'जतन करा'}</button>{editingCaptureId && <button type="button" onClick={cancelCaptureEdit} className="inline-flex items-center gap-2 rounded-lg border border-border px-4 py-2 text-sm"><X className="h-4 w-4" /> रद्द करा</button>}</div>
          </form>
          <div className="space-y-2">
            <div className="flex flex-wrap items-center justify-between gap-2"><h3 className="text-sm font-semibold">जतन केलेल्या नोंदी ({captures.length})</h3><div className="relative min-w-0 flex-1 sm:max-w-xs"><Search className="absolute left-3 top-2.5 h-4 w-4 text-muted-foreground" /><input value={captureQuery} onChange={(e) => setCaptureQuery(e.target.value)} placeholder="नोंदी शोधा..." aria-label="नोंदी शोधा" maxLength={180} className="w-full rounded-lg border border-border bg-background py-2 pl-9 pr-3 text-sm" /></div></div>
            {captures.length === 0 ? <p className="rounded-lg border border-dashed border-border p-4 text-center text-sm text-muted-foreground">अजून झटपट नोंद नाही.</p> : captures.map((item) => (
              <article key={item.id} className="flex items-start justify-between gap-3 rounded-xl border border-border p-3">
                <div className="min-w-0"><p className="text-sm font-semibold">{item.title} <span className="text-xs font-normal text-muted-foreground">· {item.category}</span></p>{item.content && <p className="mt-1 whitespace-pre-wrap text-sm text-muted-foreground">{item.content}</p>}<p className="mt-1 text-xs text-muted-foreground">{new Date(item.created_at).toLocaleString()}</p></div>
                <div className="flex shrink-0 gap-1"><button type="button" onClick={() => editCapture(item)} aria-label="नोंद संपादित करा" className="rounded-lg p-2 text-muted-foreground hover:bg-muted"><Pencil className="h-4 w-4" /></button><button type="button" onClick={() => void deleteCapture(item.id)} aria-label="नोंद हटवा" className="rounded-lg p-2 text-muted-foreground hover:bg-muted"><Trash2 className="h-4 w-4" /></button></div>
              </article>
            ))}
          </div>
        </div>
      )}

      {tab === 'reply' && (
        <div className="space-y-3">
          <form onSubmit={createReplies} className="space-y-3 rounded-xl border border-border p-4">
            <h3 className="flex items-center gap-2 text-sm font-semibold"><MessageSquareText className="h-4 w-4 text-cyan-500" /> आलेला संदेश</h3>
            <textarea value={incoming} onChange={(e) => setIncoming(e.target.value)} required maxLength={6000} rows={4} placeholder="उत्तर सुचवण्यासाठी संदेश येथे लिहा किंवा पेस्ट करा..." className="w-full rounded-lg border border-border bg-background px-3 py-2 text-sm" />
            <button type="submit" disabled={busy || !incoming.trim()} className="rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground disabled:opacity-50">उत्तर सुचवा</button>
            <p className="text-xs text-muted-foreground">स्थानिक नमुन्यांवर आधारित ३ मसुदे. कोणताही संदेश पाठवला जात नाही; पाठवण्यापूर्वी मजकूर तपासा.</p>
          </form>
          {replies.map((reply) => (
            <article key={reply.label} className="flex items-start justify-between gap-3 rounded-xl border border-border p-3">
              <div><p className="text-xs font-semibold text-cyan-600">{reply.label}</p><p className="mt-1 text-sm">{reply.text}</p></div>
              <button type="button" onClick={() => void copyReply(reply.text)} aria-label="उत्तर कॉपी करा" className="rounded-lg p-2 hover:bg-muted"><Copy className="h-4 w-4" /></button>
            </article>
          ))}
        </div>
      )}
    </section>
  );
}
