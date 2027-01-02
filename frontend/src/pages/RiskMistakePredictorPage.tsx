import { useCallback, useEffect, useState, type FormEvent } from 'react';
import { AlertTriangle, RefreshCw, ShieldCheck, Trash2 } from 'lucide-react';
import {
  createRiskAssessment, deleteRiskAssessment, fetchRiskAssessments,
  updateRiskAssessmentStatus, type RiskAssessment,
} from '../lib/api';

const panel = { background: 'var(--color-surface)', border: '1px solid var(--color-border)' };
const muted = { color: 'var(--color-text-secondary)' };
const emptyForm = { title: '', details: '', likelihood: 3, impact: 3, owner: '', deadline: '', budget: '', dependencies: '', backup_plan: '', confirmation: '' };
const labels: Record<string, string> = { owner: 'जबाबदार व्यक्ती', deadline: 'अंतिम तारीख', budget: 'बजेट', dependencies: 'पूर्वअटी/अवलंबित्व', backup_plan: 'पर्यायी योजना', confirmation: 'पुष्टी/परवानगी' };
const levelLabel: Record<string, string> = { low: 'कमी', medium: 'मध्यम', high: 'जास्त', critical: 'अत्यंत जास्त' };

export function RiskMistakePredictorPage() {
  const [items, setItems] = useState<RiskAssessment[]>([]);
  const [form, setForm] = useState(emptyForm);
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const refresh = useCallback(async () => {
    setLoading(true); setError('');
    try { setItems(await fetchRiskAssessments()); }
    catch (e) { setError(e instanceof Error ? e.message : 'नोंदी मिळाल्या नाहीत.'); }
    finally { setLoading(false); }
  }, []);
  useEffect(() => { void refresh(); }, [refresh]);
  const save = async (event: FormEvent) => {
    event.preventDefault(); setSaving(true); setError('');
    try { await createRiskAssessment(form); setForm(emptyForm); await refresh(); }
    catch (e) { setError(e instanceof Error ? e.message : 'मूल्यांकन जतन झाले नाही.'); }
    finally { setSaving(false); }
  };
  const update = async (id: string, status: RiskAssessment['status']) => {
    try { await updateRiskAssessmentStatus(id, status); await refresh(); }
    catch (e) { setError(e instanceof Error ? e.message : 'स्थिती बदलता आली नाही.'); }
  };
  const remove = async (id: string) => {
    try { await deleteRiskAssessment(id); await refresh(); }
    catch (e) { setError(e instanceof Error ? e.message : 'नोंद हटवता आली नाही.'); }
  };
  return <div className="flex-1 min-h-0 overflow-y-auto px-4 py-6 md:px-8">
    <div className="max-w-5xl mx-auto space-y-5">
      <header className="flex flex-wrap justify-between gap-3">
        <div><h1 className="text-xl font-semibold" style={{ color: 'var(--color-text)' }}>Risk & Mistake Predictor</h1>
          <p className="text-sm mt-1" style={muted}>धोके, अपूर्ण तयारी आणि संभाव्य चुका आधीच ओळखा.</p></div>
        <button onClick={() => void refresh()} disabled={loading} className="rounded-lg px-3 py-2 text-sm" style={panel}><RefreshCw size={14} className="inline mr-2"/>पुन्हा तपासा</button>
      </header>
      <div className="rounded-xl p-4 text-sm" style={panel}>
        <p className="font-medium mb-1" style={{ color: 'var(--color-text)' }}>स्पष्ट नियमांवर आधारित तपासणी</p>
        <p style={muted}>तुम्ही दिलेल्या शक्यता (1–5) आणि परिणाम (1–5) यांचा गुणाकार करून धोका मोजला जातो. जबाबदार व्यक्ती, अंतिम तारीख, बजेट, पूर्वअटी, पर्यायी योजना आणि पुष्टी यांतील रिकाम्या बाबी दाखवल्या जातात. संवाद किंवा इतर माहिती आपोआप वाचली जात नाही; कोणतीही कृती आपोआप होत नाही.</p>
      </div>
      {error && <p role="alert" className="text-sm" style={{ color: 'var(--color-error)' }}>{error}</p>}
      <form onSubmit={save} className="rounded-xl p-4 space-y-3" style={panel}>
        <h2 className="font-medium" style={{ color: 'var(--color-text)' }}>नवीन योजना तपासा</h2>
        <label className="block text-sm" style={muted}>योजनेचे नाव<input required maxLength={160} value={form.title} onChange={e => setForm({...form,title:e.target.value})} className="mt-1 w-full rounded-lg p-2" style={panel}/></label>
        <label className="block text-sm" style={muted}>तपशील<textarea maxLength={2000} value={form.details} onChange={e => setForm({...form,details:e.target.value})} className="mt-1 w-full rounded-lg p-2" style={panel}/></label>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {(['likelihood','impact'] as const).map(key => <label key={key} className="text-sm" style={muted}>{key === 'likelihood' ? 'धोका घडण्याची शक्यता' : 'परिणामाची तीव्रता'}: {form[key]}/5<input type="range" min="1" max="5" value={form[key]} onChange={e => setForm({...form,[key]:Number(e.target.value)})} className="block w-full"/></label>)}
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {(['owner','deadline','budget','dependencies','backup_plan','confirmation'] as const).map(key => <label key={key} className="text-sm" style={muted}>{labels[key]}<input maxLength={300} value={form[key]} onChange={e => setForm({...form,[key]:e.target.value})} className="mt-1 w-full rounded-lg p-2" style={panel}/></label>)}
        </div>
        <button disabled={saving} className="rounded-lg px-4 py-2 text-sm" style={{ background: 'var(--color-accent)', color: 'white' }}>{saving ? 'तपासत आहे...' : 'धोका तपासा व जतन करा'}</button>
      </form>
      <section className="space-y-3">
        <h2 className="font-medium" style={{ color: 'var(--color-text)' }}>जोखीम नोंदी ({items.length})</h2>
        {!items.length && <p className="rounded-xl p-5 text-center text-sm" style={{...panel,...muted}}>अजून कोणतेही मूल्यांकन नाही.</p>}
        {items.map(item => <article key={item.id} className="rounded-xl p-4 space-y-3" style={panel}>
          <div className="flex flex-wrap justify-between gap-2"><div><h3 className="font-medium" style={{color:'var(--color-text)'}}>{item.title}</h3><p className="text-xs" style={muted}>{item.details}</p></div>
            <div className="text-right"><p className="font-semibold">{item.risk_score}/25</p><p className="text-xs" style={muted}>{levelLabel[item.risk_level]} धोका</p></div></div>
          <p className="text-sm" style={muted}>शक्यता {item.likelihood}/5 · परिणाम {item.impact}/5 · अपूर्ण बाबी {item.mistake_count}</p>
          {item.omissions.length > 0 ? <ul className="space-y-1 text-sm">{item.omissions.map(o => <li key={o.field} className="flex gap-2"><AlertTriangle size={14} className="shrink-0 mt-0.5" style={{color:'var(--color-warning)'}}/>{o.message}</li>)}</ul> : <p className="text-sm flex gap-2"><ShieldCheck size={15}/>तपासणी यादी पूर्ण आहे.</p>}
          <div className="flex flex-wrap gap-2"><select value={item.status} onChange={e => void update(item.id,e.target.value as RiskAssessment['status'])} className="rounded-lg p-2 text-xs" style={panel}><option value="open">उघडे</option><option value="reviewed">पाहिले</option><option value="resolved">निराकरण</option></select>
            <button onClick={() => void remove(item.id)} className="rounded-lg px-3 py-2 text-xs" style={panel}><Trash2 size={13} className="inline mr-1"/>हटवा</button></div>
        </article>)}
      </section>
    </div>
  </div>;
}
