import { useCallback, useEffect, useState } from 'react';
import { Search, RefreshCw } from 'lucide-react';
import { fetchTraceHistory, type TraceHistoryItem } from '../lib/trace-history-api';
const panel = { background: 'var(--color-surface)', border: '1px solid var(--color-border)' };
const muted = { color: 'var(--color-text-secondary)' };
function dateLabel(value: string | number | null | undefined) {
  if (value == null) return 'वेळ उपलब्ध नाही';
  const date = typeof value === 'number' ? new Date(value * 1000) : new Date(value);
  return Number.isNaN(date.getTime()) ? 'वेळ उपलब्ध नाही' : date.toLocaleString('mr-IN');
}
export function TraceHistoryPanel() {
  const [items, setItems] = useState<TraceHistoryItem[]>([]);
  const [query, setQuery] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const refresh = useCallback(async () => {
    setLoading(true); setError('');
    try { setItems((await fetchTraceHistory({ limit: 100, query })).items); }
    catch (err) { setError(err instanceof Error ? err.message : 'Trace History मिळवता आली नाही.'); }
    finally { setLoading(false); }
  }, [query]);
  useEffect(() => { void refresh(); }, [refresh]);
  return <section className="space-y-3">
    <form onSubmit={event => { event.preventDefault(); void refresh(); }} className="flex gap-2"><div className="flex-1 relative"><Search size={15} className="absolute left-3 top-1/2 -translate-y-1/2" style={muted}/><input value={query} onChange={event => setQuery(event.target.value)} placeholder="संवाद किंवा निकाल शोधा..." className="w-full rounded-lg pl-9 pr-3 py-2 text-sm" style={panel}/></div><button type="submit" className="rounded-lg px-4 py-2 text-sm" style={panel}>शोधा</button><button type="button" onClick={() => void refresh()} disabled={loading} aria-label="Refresh Trace History" className="rounded-lg px-3 py-2" style={panel}><RefreshCw size={14} className={loading ? 'animate-spin' : ''}/></button></form>
    {error && <p role="alert" className="rounded-lg p-3 text-sm" style={{ color: 'var(--color-error)' }}>{error}</p>}
    {items.length === 0 && !loading && <p className="rounded-xl p-5 text-sm text-center" style={{ ...panel, ...muted }}>जुळणारे Trace सापडले नाहीत.</p>}
    {items.map(item => <article key={item.id} className="rounded-xl p-4 space-y-2" style={panel}><div className="flex flex-wrap justify-between gap-2"><strong className="text-sm" style={{ color: 'var(--color-text)' }}>{item.query || 'रिकामी विनंती'}</strong><span className="text-xs" style={muted}>{item.outcome || 'unknown'}</span></div><p className="text-xs" style={muted}>{dateLabel(item.created_at)} · {item.agent || 'Agent'} · {item.model || 'Model'}</p><p className="text-sm whitespace-pre-wrap break-words" style={muted}>{item.result || 'निकाल उपलब्ध नाही'}</p></article>)}
  </section>;
}
