import { useCallback, useEffect, useState } from 'react';
import { RefreshCw } from 'lucide-react';
import { fetchLearningRunLog, type LearningRun } from '../lib/learning-log-api';
const panel = { background: 'var(--color-surface)', border: '1px solid var(--color-border)' };
const muted = { color: 'var(--color-text-secondary)' };
function dateLabel(value: string | number | null | undefined) {
  if (value == null) return 'वेळ उपलब्ध नाही';
  const date = typeof value === 'number' ? new Date(value * 1000) : new Date(value);
  return Number.isNaN(date.getTime()) ? 'वेळ उपलब्ध नाही' : date.toLocaleString('mr-IN');
}
export function LearningLogPanel() {
  const [runs, setRuns] = useState<LearningRun[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const refresh = useCallback(async () => {
    setLoading(true); setError('');
    try { setRuns((await fetchLearningRunLog()).runs); }
    catch (err) { setError(err instanceof Error ? err.message : 'Learning Log मिळवता आली नाही.'); }
    finally { setLoading(false); }
  }, []);
  useEffect(() => { void refresh(); }, [refresh]);
  return <section className="space-y-3">
    <div className="flex justify-between items-center gap-3"><div><h2 className="font-medium" style={{ color: 'var(--color-text)' }}>Learning cycles</h2><p className="text-xs mt-1" style={muted}>प्रत्येक Learning Cycle चा निकाल स्वतंत्रपणे नोंदवला जातो. कच्चे संवाद किंवा मूळ प्रशिक्षण डेटा येथे साठवला जात नाही.</p></div><button onClick={() => void refresh()} disabled={loading} className="inline-flex items-center gap-2 rounded-lg px-3 py-2 text-sm disabled:opacity-50" style={{ ...panel, color: 'var(--color-text)' }}><RefreshCw size={14} className={loading ? 'animate-spin' : ''}/> Refresh</button></div>
    {error && <p role="alert" className="rounded-lg p-3 text-sm" style={{ color: 'var(--color-error)' }}>{error}</p>}
    {runs.length === 0 && !loading && <p className="rounded-xl p-5 text-sm text-center" style={{ ...panel, ...muted }}>अजून Learning Cycle नोंदलेली नाही.</p>}
    {runs.map(run => <article key={run.id} className="rounded-xl p-4 space-y-2" style={panel}><div className="flex flex-wrap justify-between gap-2"><strong className="text-sm" style={{ color: 'var(--color-text)' }}>{run.summary || 'Learning cycle'}</strong><span className="text-xs rounded-full px-2 py-1" style={{ background: 'var(--color-bg-secondary)', ...muted }}>{run.status}</span></div><p className="text-xs" style={muted}>{dateLabel(run.created_at)}</p><pre className="text-xs whitespace-pre-wrap break-words overflow-x-auto" style={muted}>{JSON.stringify(run.details, null, 2)}</pre></article>)}
  </section>;
}
