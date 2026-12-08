import { useCallback, useEffect, useState, type FormEvent } from 'react';
import { toast } from 'sonner';
import { CheckCircle2, ClipboardCheck, Lightbulb, Save } from 'lucide-react';
import { apiFetch } from '../../lib/api';

type Decision = {
  id: string; title: string; context: string; decision: string;
  rationale: string; next_step: string; created_at: string; completed_at: string | null;
};
type NextAction = { id: string; kind: string; title: string; reason: string; action: string; score: number };

export function WorkspaceDecisionPanel() {
  const [decisions, setDecisions] = useState<Decision[]>([]);
  const [actions, setActions] = useState<NextAction[]>([]);
  const [title, setTitle] = useState('');
  const [decision, setDecision] = useState('');
  const [context, setContext] = useState('');
  const [rationale, setRationale] = useState('');
  const [nextStep, setNextStep] = useState('');
  const [busy, setBusy] = useState(false);

  const refresh = useCallback(async () => {
    const [decisionResponse, actionResponse] = await Promise.all([
      apiFetch('/v1/workspace/decisions'),
      apiFetch('/v1/workspace/suggestions'),
    ]);
    if (!decisionResponse.ok || !actionResponse.ok) throw new Error('निर्णय किंवा पुढील कृती मिळाल्या नाहीत.');
    setDecisions((await decisionResponse.json()).items ?? []);
    setActions((await actionResponse.json()).items ?? []);
  }, []);

  useEffect(() => { void refresh().catch(() => undefined); }, [refresh]);

  const saveDecision = async (event: FormEvent) => {
    event.preventDefault();
    if (!title.trim() || !decision.trim()) return;
    setBusy(true);
    try {
      const response = await apiFetch('/v1/workspace/decisions', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ title: title.trim(), decision: decision.trim(), context: context.trim(), rationale: rationale.trim(), next_step: nextStep.trim() }),
      });
      if (!response.ok) {
        const data = await response.json().catch(() => ({}));
        throw new Error(data.detail ?? 'निर्णय जतन झाला नाही.');
      }
      setTitle(''); setDecision(''); setContext(''); setRationale(''); setNextStep('');
      await refresh();
      toast.success('निर्णय स्थानिक आठवणीत जतन झाला.');
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'निर्णय जतन करता आला नाही.');
    } finally { setBusy(false); }
  };

  const completeAction = async (id: string) => {
    if (!id.startsWith('decision:')) {
      toast.info('हे काम पूर्ण करण्यासाठी प्राधान्य किंवा साइट भेट विभाग वापरा.');
      return;
    }
    try {
      const response = await apiFetch(`/v1/workspace/decisions/${encodeURIComponent(id.slice('decision:'.length))}/complete`, { method: 'POST' });
      if (!response.ok) throw new Error('निर्णयाचे पुढील पाऊल पूर्ण म्हणून नोंदवता आले नाही.');
      await refresh();
      toast.success('पुढील पाऊल पूर्ण झाले.');
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'स्थिती बदलता आली नाही.');
    }
  };

  return (
    <section className="mx-auto w-full max-w-4xl space-y-4 p-4">
      <header>
        <h2 className="flex items-center gap-2 text-lg font-semibold"><ClipboardCheck className="h-5 w-5 text-cyan-500" /> निर्णय आठवण आणि पुढील कृती</h2>
        <p className="text-xs text-muted-foreground">तुमचे निर्णय स्थानिक SQLite मध्ये जतन होतात. पुढील कृती विद्यमान निर्णय, प्राधान्य कामे आणि साइट पाठपुराव्यावरून सुचतात—काहीही आपोआप चालवले जात नाही.</p>
      </header>
      <form onSubmit={saveDecision} className="space-y-3 rounded-xl border border-border p-4">
        <h3 className="text-sm font-semibold">निर्णय नोंदवा</h3>
        <input value={title} onChange={(e) => setTitle(e.target.value)} required maxLength={180} placeholder="निर्णयाचे शीर्षक" className="w-full rounded-lg border border-border bg-background px-3 py-2 text-sm" />
        <textarea value={decision} onChange={(e) => setDecision(e.target.value)} required maxLength={5000} rows={2} placeholder="काय ठरवले?" className="w-full rounded-lg border border-border bg-background px-3 py-2 text-sm" />
        <textarea value={context} onChange={(e) => setContext(e.target.value)} maxLength={5000} rows={2} placeholder="परिस्थिती / संदर्भ (ऐच्छिक)" className="w-full rounded-lg border border-border bg-background px-3 py-2 text-sm" />
        <textarea value={rationale} onChange={(e) => setRationale(e.target.value)} maxLength={5000} rows={2} placeholder="निर्णयाचे कारण (ऐच्छिक)" className="w-full rounded-lg border border-border bg-background px-3 py-2 text-sm" />
        <input value={nextStep} onChange={(e) => setNextStep(e.target.value)} maxLength={2000} placeholder="पुढील कृती (ऐच्छिक)" className="w-full rounded-lg border border-border bg-background px-3 py-2 text-sm" />
        <button type="submit" disabled={busy || !title.trim() || !decision.trim()} className="inline-flex items-center gap-2 rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground disabled:opacity-50"><Save className="h-4 w-4" /> जतन करा</button>
      </form>

      <div className="space-y-2">
        <h3 className="text-sm font-semibold">सुचवलेल्या पुढील कृती ({actions.length})</h3>
        {actions.length === 0 ? <p className="rounded-lg border border-dashed border-border p-4 text-center text-sm text-muted-foreground">सध्या पुढील कृती सुचलेली नाही.</p> : actions.map((item) => (
          <article key={item.id} className="space-y-1 rounded-xl border border-border p-3">
            <div className="flex items-center justify-between gap-2"><span className="flex items-center gap-2 text-sm font-semibold"><Lightbulb className="h-4 w-4 text-cyan-500" />{item.title}</span><span className="rounded-full bg-muted px-2 py-1 text-xs">{item.score}/100</span></div>
            <p className="text-sm text-muted-foreground">{item.reason}</p>
            <p className="text-sm">पुढील पाऊल: {item.action}</p>
            {item.id.startsWith('decision:') && <button type="button" onClick={() => void completeAction(item.id)} className="inline-flex items-center gap-1 rounded-lg border border-border px-3 py-2 text-xs hover:bg-muted"><CheckCircle2 className="h-4 w-4" /> पूर्ण झाले</button>}
          </article>
        ))}
      </div>

      <div className="space-y-2">
        <h3 className="text-sm font-semibold">जतन केलेले निर्णय ({decisions.length})</h3>
        {decisions.length === 0 ? <p className="rounded-lg border border-dashed border-border p-4 text-center text-sm text-muted-foreground">अजून निर्णय जतन केलेला नाही.</p> : decisions.map((item) => (
          <article key={item.id} className="space-y-1 rounded-xl border border-border p-3">
            <div className="flex items-center justify-between gap-2"><p className="text-sm font-semibold">{item.title}</p>{item.completed_at && <span className="text-xs text-emerald-600">पूर्ण</span>}</div>
            <p className="text-sm">{item.decision}</p>
            {item.rationale && <p className="text-xs text-muted-foreground">कारण: {item.rationale}</p>}
            {item.next_step && <p className="text-xs text-muted-foreground">पुढील पाऊल: {item.next_step}</p>}
            <p className="text-xs text-muted-foreground">{new Date(item.created_at).toLocaleString()}</p>
          </article>
        ))}
      </div>
    </section>
  );
}
