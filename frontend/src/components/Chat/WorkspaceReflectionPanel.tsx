import { useCallback, useEffect, useState, type FormEvent } from 'react';
import { toast } from 'sonner';
import { BookOpen, Brain, Lightbulb, Moon, RefreshCw, Search, Save } from 'lucide-react';
import { apiFetch } from '../../lib/api';

type Tab = 'night' | 'recall' | 'suggestions';
type Review = { id: string; review_date: string; wins: string; pending: string; tomorrow: string; created_at: string };
type RecallItem = { id: string; kind: string; title: string; date: string; summary: string };
type Suggestion = { id: string; kind: string; title: string; reason: string; action: string; score: number };

const today = () => {
  const date = new Date();
  const offset = date.getTimezoneOffset() * 60000;
  return new Date(date.getTime() - offset).toISOString().slice(0, 10);
};

export function WorkspaceReflectionPanel() {
  const [tab, setTab] = useState<Tab>('night');
  const [busy, setBusy] = useState(false);
  const [reviewDate, setReviewDate] = useState(today());
  const [wins, setWins] = useState('');
  const [pending, setPending] = useState('');
  const [tomorrow, setTomorrow] = useState('');
  const [reviews, setReviews] = useState<Review[]>([]);
  const [query, setQuery] = useState('');
  const [recall, setRecall] = useState<RecallItem[]>([]);
  const [suggestions, setSuggestions] = useState<Suggestion[]>([]);

  const refreshReviews = useCallback(async () => {
    const response = await apiFetch('/v1/workspace/night-reviews');
    if (!response.ok) throw new Error('रात्रीचा आढावा मिळाला नाही.');
    setReviews((await response.json()).items ?? []);
  }, []);

  const refreshSuggestions = useCallback(async () => {
    const response = await apiFetch('/v1/workspace/suggestions');
    if (!response.ok) throw new Error('सूचना मिळाल्या नाहीत.');
    setSuggestions((await response.json()).items ?? []);
  }, []);

  useEffect(() => {
    void refreshReviews().catch(() => undefined);
    void refreshSuggestions().catch(() => undefined);
  }, [refreshReviews, refreshSuggestions]);

  const saveReview = async (event: FormEvent) => {
    event.preventDefault();
    setBusy(true);
    try {
      const response = await apiFetch('/v1/workspace/night-reviews', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ review_date: reviewDate, wins, pending, tomorrow }),
      });
      if (!response.ok) {
        const data = await response.json().catch(() => ({}));
        throw new Error(data.detail ?? 'आढावा जतन झाला नाही.');
      }
      setWins(''); setPending(''); setTomorrow('');
      await refreshReviews();
      toast.success('आजचा रात्रीचा आढावा जतन झाला.');
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'आढावा जतन करता आला नाही.');
    } finally {
      setBusy(false);
    }
  };

  const searchRecall = async (event: FormEvent) => {
    event.preventDefault();
    if (!query.trim()) return;
    setBusy(true);
    try {
      const response = await apiFetch(`/v1/workspace/recall?q=${encodeURIComponent(query.trim())}`);
      if (!response.ok) {
        const data = await response.json().catch(() => ({}));
        throw new Error(data.detail ?? 'स्मार्ट शोध अयशस्वी.');
      }
      setRecall((await response.json()).items ?? []);
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'शोध करता आला नाही.');
    } finally {
      setBusy(false);
    }
  };

  const tabs = [
    { id: 'night' as const, label: 'रात्रीचा आढावा', icon: Moon },
    { id: 'recall' as const, label: 'स्मार्ट आठवण', icon: Brain },
    { id: 'suggestions' as const, label: 'पुढील सूचना', icon: Lightbulb },
  ];

  return (
    <section className="mx-auto w-full max-w-4xl space-y-4 p-4">
      <header className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold">दैनिक बुद्धिमत्ता</h2>
          <p className="text-xs text-muted-foreground">दिवसाचा आढावा, जुन्या नोंदींचा शोध आणि कामांवर आधारित पुढील सूचना.</p>
        </div>
        <button type="button" onClick={() => {
          void refreshReviews().catch((e) => toast.error(e.message));
          void refreshSuggestions().catch((e) => toast.error(e.message));
        }} className="rounded-lg p-2 hover:bg-muted" aria-label="Refresh intelligence">
          <RefreshCw className="h-4 w-4" />
        </button>
      </header>

      <nav className="grid grid-cols-3 gap-2" aria-label="Daily intelligence features">
        {tabs.map(({ id, label, icon: Icon }) => (
          <button key={id} type="button" onClick={() => setTab(id)} aria-pressed={tab === id}
            className={`inline-flex items-center justify-center gap-2 rounded-xl border px-2 py-3 text-xs sm:text-sm ${tab === id ? 'border-cyan-500 bg-cyan-500/10 text-cyan-700 dark:text-cyan-300' : 'border-border hover:bg-muted'}`}>
            <Icon className="h-4 w-4" />{label}
          </button>
        ))}
      </nav>

      {tab === 'night' && (
        <div className="space-y-4">
          <form onSubmit={saveReview} className="space-y-3 rounded-xl border border-border p-4">
            <h3 className="flex items-center gap-2 text-sm font-semibold"><Moon className="h-4 w-4 text-cyan-500" /> दिवसाचा आढावा नोंदवा</h3>
            <label className="block text-xs text-muted-foreground">दिनांक
              <input type="date" required value={reviewDate} onChange={(e) => setReviewDate(e.target.value)} className="mt-1 w-full rounded-lg border border-border bg-background px-3 py-2 text-sm" />
            </label>
            <label className="block text-xs text-muted-foreground">आज काय पूर्ण केले?
              <textarea value={wins} onChange={(e) => setWins(e.target.value)} rows={2} maxLength={10000} placeholder="आजची कामे आणि यश..." className="mt-1 w-full rounded-lg border border-border bg-background px-3 py-2 text-sm" />
            </label>
            <label className="block text-xs text-muted-foreground">काय बाकी राहिले?
              <textarea value={pending} onChange={(e) => setPending(e.target.value)} rows={2} maxLength={10000} placeholder="अपूर्ण कामे किंवा अडचणी..." className="mt-1 w-full rounded-lg border border-border bg-background px-3 py-2 text-sm" />
            </label>
            <label className="block text-xs text-muted-foreground">उद्याची योजना
              <textarea value={tomorrow} onChange={(e) => setTomorrow(e.target.value)} rows={2} maxLength={10000} placeholder="उद्याची महत्त्वाची कामे..." className="mt-1 w-full rounded-lg border border-border bg-background px-3 py-2 text-sm" />
            </label>
            <button type="submit" disabled={busy} className="inline-flex items-center gap-2 rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground disabled:opacity-50">
              <Save className="h-4 w-4" /> आढावा जतन करा
            </button>
          </form>
          <div className="space-y-2">
            <h3 className="text-sm font-semibold">जतन केलेले आढावे ({reviews.length})</h3>
            {reviews.length === 0 ? <p className="rounded-lg border border-dashed border-border p-4 text-center text-sm text-muted-foreground">अजून आढावा जतन केलेला नाही.</p> : reviews.map((item) => (
              <article key={item.id} className="space-y-2 rounded-xl border border-border p-3">
                <div className="flex items-center gap-2 text-sm font-semibold"><BookOpen className="h-4 w-4 text-cyan-500" />{item.review_date}</div>
                {item.wins && <p className="text-sm"><strong>पूर्ण:</strong> {item.wins}</p>}
                {item.pending && <p className="text-sm"><strong>बाकी:</strong> {item.pending}</p>}
                {item.tomorrow && <p className="text-sm"><strong>उद्या:</strong> {item.tomorrow}</p>}
              </article>
            ))}
          </div>
        </div>
      )}

      {tab === 'recall' && (
        <div className="space-y-3">
          <form onSubmit={searchRecall} className="flex gap-2 rounded-xl border border-border p-3">
            <input value={query} onChange={(e) => setQuery(e.target.value)} required maxLength={200}
              placeholder="जुनी नोंद शोधा — उदा. Factory, estimate..." className="min-w-0 flex-1 rounded-lg border border-border bg-background px-3 py-2 text-sm" />
            <button type="submit" disabled={busy || !query.trim()} aria-label="Search memory" className="rounded-lg bg-primary px-3 text-primary-foreground disabled:opacity-50"><Search className="h-4 w-4" /></button>
          </form>
          <p className="text-xs text-muted-foreground">रेखाटने, साइट भेटी आणि प्राधान्य कामांच्या शीर्षक/नोंदींमध्ये शोध होतो. खाजगी रेखाटनाचा फोटो शोध परिणामात उघडला जात नाही.</p>
          {recall.length === 0 ? <p className="rounded-lg border border-dashed border-border p-4 text-center text-sm text-muted-foreground">शोधण्यासाठी शब्द लिहा.</p> : recall.map((item) => (
            <article key={`${item.kind}:${item.id}`} className="rounded-xl border border-border p-3">
              <div className="flex items-center justify-between gap-2"><span className="text-sm font-semibold">{item.title}</span><span className="text-xs text-muted-foreground">{item.kind === 'site_visit' ? 'साइट भेट' : item.kind === 'priority' ? 'प्राधान्य' : 'रेखाटन'}</span></div>
              {item.summary && <p className="mt-1 text-sm text-muted-foreground">{item.summary}</p>}
              <p className="mt-1 text-xs text-muted-foreground">{new Date(item.date).toLocaleString()}</p>
            </article>
          ))}
        </div>
      )}

      {tab === 'suggestions' && (
        <div className="space-y-2">
          <p className="text-xs text-muted-foreground">या सूचना तुमच्या अपूर्ण कामांच्या मुदती आणि साइट भेटींच्या पाठपुरावा तारखांवर आधारित आहेत. कोणतीही कृती आपोआप केली जात नाही.</p>
          {suggestions.length === 0 ? <p className="rounded-lg border border-dashed border-border p-4 text-center text-sm text-muted-foreground">सध्या तातडीची सूचना नाही.</p> : suggestions.map((item) => (
            <article key={item.id} className="space-y-1 rounded-xl border border-border p-3">
              <div className="flex items-center justify-between gap-2"><span className="text-sm font-semibold">{item.title}</span><span className="rounded-full bg-muted px-2 py-1 text-xs">{item.score}/100</span></div>
              <p className="text-sm">{item.reason}</p>
              <p className="text-xs text-muted-foreground">पुढील पाऊल: {item.action}</p>
            </article>
          ))}
        </div>
      )}
    </section>
  );
}
