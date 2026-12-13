import { useCallback, useEffect, useState, type FormEvent } from 'react';
import { Activity, Clock3, Plus, RefreshCw, Trash2, TrendingUp } from 'lucide-react';
import {
  addPredictiveSignal,
  clearPredictiveSignals,
  deletePredictiveSignal,
  fetchPredictiveSignals,
  fetchPredictiveSuggestions,
  type PredictiveSignal,
  type PredictiveSuggestion,
} from '../lib/api';

const panel = { background: 'var(--color-surface)', border: '1px solid var(--color-border)' };
const muted = { color: 'var(--color-text-secondary)' };
const button = { background: 'var(--color-bg-secondary)', color: 'var(--color-text)', border: '1px solid var(--color-border)' };

function dateLabel(value: number | null | undefined): string {
  if (value == null) return 'वेळ उपलब्ध नाही';
  const date = new Date(value * 1000);
  return Number.isNaN(date.getTime()) ? 'वेळ उपलब्ध नाही' : date.toLocaleString('mr-IN');
}

function confidenceLabel(value: number): string {
  return `${Math.round(value * 100)}% विश्वास`;
}

export function PredictiveIntelligencePage() {
  const [signals, setSignals] = useState<PredictiveSignal[]>([]);
  const [suggestions, setSuggestions] = useState<PredictiveSuggestion[]>([]);
  const [category, setCategory] = useState('दिनक्रम');
  const [detail, setDetail] = useState('');
  const [confidence, setConfidence] = useState(0.7);
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  const refresh = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [nextSignals, nextSuggestions] = await Promise.all([
        fetchPredictiveSignals(100),
        fetchPredictiveSuggestions(20),
      ]);
      setSignals(nextSignals);
      setSuggestions(nextSuggestions);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'अंदाज मिळवता आले नाहीत.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { void refresh(); }, [refresh]);

  const save = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!category.trim() || !detail.trim()) {
      setError('विभाग आणि नोंद दोन्ही भरा.');
      return;
    }
    setSaving(true);
    setError('');
    setNotice('');
    try {
      await addPredictiveSignal({ category: category.trim(), detail: detail.trim(), confidence });
      setDetail('');
      setNotice('नोंद जतन केली. पुरेशा पुनरावृत्तीनंतर अंदाज दिसेल.');
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'नोंद जतन करता आली नाही.');
    } finally {
      setSaving(false);
    }
  };

  const remove = async (id: string) => {
    setError('');
    try {
      await deletePredictiveSignal(id);
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'नोंद हटवता आली नाही.');
    }
  };

  const clearAll = async () => {
    if (!signals.length || !window.confirm('सर्व Predictive Intelligence नोंदी हटवायच्या आहेत का?')) return;
    setError('');
    try {
      await clearPredictiveSignals();
      setNotice('सर्व नोंदी हटवल्या.');
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'नोंदी हटवता आल्या नाहीत.');
    }
  };

  return (
    <div className="flex-1 min-h-0 overflow-y-auto px-4 py-6 md:px-8">
      <div className="max-w-5xl mx-auto space-y-5">
        <header className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <h1 className="text-xl font-semibold" style={{ color: 'var(--color-text)' }}>Predictive Intelligence</h1>
            <p className="text-sm mt-1" style={muted}>तुम्ही जतन केलेल्या पुनरावृत्तीच्या नोंदींवरून पुढील संभाव्य वेळेचा अंदाज.</p>
          </div>
          <button onClick={() => void refresh()} disabled={loading} className="inline-flex items-center gap-2 rounded-lg px-3 py-2 text-sm disabled:opacity-50" style={button}>
            <RefreshCw size={14} className={loading ? 'animate-spin' : ''}/> पुन्हा तपासा
          </button>
        </header>

        <div className="rounded-xl p-4 text-sm space-y-1" style={panel}>
          <p className="font-medium" style={{ color: 'var(--color-text)' }}>गोपनीयता आणि नियंत्रण</p>
          <p style={muted}>ही प्रणाली फक्त तुम्ही येथे स्वतःहून जतन केलेल्या नोंदी वापरते. संवाद, स्थान किंवा इतर हालचाली आपोआप गोळा होत नाहीत. अंदाज सांख्यिकीय आहेत; कोणतीही कृती आपोआप केली जात नाही.</p>
        </div>

        {error && <div role="alert" className="rounded-lg px-3 py-2 text-sm" style={{ background: 'color-mix(in srgb, var(--color-error) 10%, transparent)', color: 'var(--color-error)' }}>{error}</div>}
        {notice && <div role="status" className="rounded-lg px-3 py-2 text-sm" style={{ background: 'var(--color-accent-subtle)', color: 'var(--color-text)' }}>{notice}</div>}

        <section className="rounded-xl p-4 space-y-3" style={panel}>
          <div>
            <h2 className="font-medium" style={{ color: 'var(--color-text)' }}>नवीन निरीक्षण नोंदवा</h2>
            <p className="text-xs mt-1" style={muted}>उदा. दर आठवड्याला प्रवास, ठराविक दिवशी बिल भरणे किंवा नियमित काम.</p>
          </div>
          <form onSubmit={save} className="space-y-3">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              <label className="text-sm space-y-1" style={muted}>विभाग
                <input value={category} onChange={event => setCategory(event.target.value)} maxLength={80} className="w-full rounded-lg px-3 py-2" style={panel} placeholder="उदा. प्रवास"/>
              </label>
              <label className="text-sm space-y-1" style={muted}>नोंद
                <input value={detail} onChange={event => setDetail(event.target.value)} maxLength={1000} className="w-full rounded-lg px-3 py-2" style={panel} placeholder="उदा. दर शुक्रवारी बाजाराला जातो"/>
              </label>
            </div>
            <label className="block text-sm" style={muted}>नोंदीवरील तुमचा विश्वास: {confidenceLabel(confidence)}
              <input type="range" min="0" max="1" step="0.05" value={confidence} onChange={event => setConfidence(Number(event.target.value))} className="w-full mt-2"/>
            </label>
            <button type="submit" disabled={saving} className="inline-flex items-center gap-2 rounded-lg px-4 py-2 text-sm disabled:opacity-50" style={{ background: 'var(--color-accent)', color: 'white' }}>
              <Plus size={15}/>{saving ? 'जतन करत आहे...' : 'नोंद जतन करा'}
            </button>
          </form>
        </section>

        <section className="space-y-3">
          <div className="flex items-center justify-between gap-2">
            <h2 className="font-medium" style={{ color: 'var(--color-text)' }}>संभाव्य अंदाज ({suggestions.length})</h2>
          </div>
          {suggestions.length === 0 && <p className="rounded-xl p-5 text-sm text-center" style={{ ...panel, ...muted }}>अजून पुरेशा पुनरावृत्तीच्या नोंदी नाहीत. एका विभागात किमान दोन नोंदी जतन केल्यावर अंदाज तयार होईल.</p>}
          {suggestions.map(item => (
            <article key={item.category} className="rounded-xl p-4 space-y-3" style={panel}>
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div className="flex items-center gap-2">
                  <TrendingUp size={18} style={{ color: 'var(--color-accent)' }}/>
                  <strong style={{ color: 'var(--color-text)' }}>{item.category}</strong>
                </div>
                <span className="text-xs rounded-full px-2 py-1" style={{ background: 'var(--color-bg-secondary)', ...muted }}>{confidenceLabel(item.confidence)}</span>
              </div>
              <p className="text-sm" style={muted}>{item.suggestion}</p>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-sm">
                <div><p className="text-xs" style={muted}>पुढील अपेक्षित वेळ</p><p className="font-medium mt-1" style={{ color: 'var(--color-text)' }}>{dateLabel(item.next_expected_at)}</p></div>
                <div><p className="text-xs" style={muted}>अंदाजित अंतर</p><p className="font-medium mt-1" style={{ color: 'var(--color-text)' }}>{item.cadence_days} दिवस</p></div>
                <div><p className="text-xs" style={muted}>पुनरावृत्ती</p><p className="font-medium mt-1" style={{ color: 'var(--color-text)' }}>{item.occurrences} नोंदी</p></div>
                <div><p className="text-xs" style={muted}>नियमितपणा</p><p className="font-medium mt-1" style={{ color: 'var(--color-text)' }}>{Math.round(item.regularity * 100)}%</p></div>
              </div>
              <p className="text-xs flex items-center gap-2" style={muted}><Clock3 size={13}/> अपेक्षित कालावधी: {dateLabel(item.window_start)} ते {dateLabel(item.window_end)}</p>
              <p className="text-xs" style={muted}>शेवटची नोंद: {dateLabel(item.last_seen)} · प्रवाह: {item.trend === 'increasing' ? 'अधिक वारंवार' : item.trend === 'decreasing' ? 'कमी वारंवार' : 'स्थिर'}</p>
              {item.recent_details.length > 0 && <div className="text-xs space-y-1" style={muted}><p>अलीकडील निरीक्षणे</p><ul className="list-disc pl-5">{item.recent_details.map((text, index) => <li key={index}>{text}</li>)}</ul></div>}
            </article>
          ))}
        </section>

        <section className="space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="font-medium" style={{ color: 'var(--color-text)' }}>नोंदवलेली निरीक्षणे ({signals.length})</h2>
            {signals.length > 0 && <button onClick={() => void clearAll()} className="inline-flex items-center gap-2 rounded-lg px-3 py-2 text-xs" style={button}><Trash2 size={13}/> सर्व नोंदी हटवा</button>}
          </div>
          {signals.length === 0 && <p className="rounded-xl p-5 text-sm text-center" style={{ ...panel, ...muted }}>अजून निरीक्षण नोंदवलेले नाही.</p>}
          {signals.map(signal => (
            <article key={signal.id} className="rounded-xl p-3 flex items-start gap-3" style={panel}>
              <Activity size={16} className="mt-1 shrink-0" style={{ color: 'var(--color-accent)' }}/>
              <div className="flex-1 min-w-0"><div className="flex flex-wrap gap-2"><strong className="text-sm" style={{ color: 'var(--color-text)' }}>{signal.category}</strong><span className="text-xs" style={muted}>{confidenceLabel(signal.confidence)}</span></div><p className="text-sm mt-1 break-words" style={muted}>{signal.detail}</p><p className="text-xs mt-1" style={muted}>{dateLabel(signal.created_at)}</p></div>
              <button aria-label="नोंद हटवा" title="नोंद हटवा" onClick={() => void remove(signal.id)} className="p-2 rounded-lg" style={button}><Trash2 size={14}/></button>
            </article>
          ))}
        </section>
      </div>
    </div>
  );
}
