import { useCallback, useEffect, useState } from 'react';
import { RefreshCw, Search, Trash2 } from 'lucide-react';
import { toast } from 'sonner';
import { deleteVoiceMemory, fetchVoiceMemories, type VoiceMemory } from '../../lib/api';

export function VoiceMemoryHistory() {
  const [query, setQuery] = useState('');
  const [appliedQuery, setAppliedQuery] = useState('');
  const [items, setItems] = useState<VoiceMemory[]>([]);
  const [loading, setLoading] = useState(true);
  const [deletingId, setDeletingId] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    setLoading(true);
    try {
      const result = await fetchVoiceMemories(appliedQuery, 30);
      setItems(result.items);
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'आवाजातील जतन केलेली माहिती मिळाली नाही.');
    } finally {
      setLoading(false);
    }
  }, [appliedQuery]);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  const handleSearch = (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setAppliedQuery(query.trim());
  };

  const handleDelete = async (id: string) => {
    setDeletingId(id);
    try {
      await deleteVoiceMemory(id);
      toast.success('जतन केलेली माहिती हटवली.');
      await refresh();
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'माहिती हटवता आली नाही.');
    } finally {
      setDeletingId(null);
    }
  };

  return (
    <section className="mt-3 rounded-xl p-3" style={{ border: '1px solid var(--color-border)' }} aria-label="Voice memory history">
      <div className="mb-2 flex items-center justify-between gap-2">
        <h3 className="text-xs font-semibold" style={{ color: 'var(--color-text)' }}>जतन केलेली आवाजातील माहिती</h3>
        <button
          type="button"
          onClick={() => void refresh()}
          disabled={loading}
          className="rounded-lg p-1.5 disabled:opacity-50"
          style={{ color: 'var(--color-text-tertiary)' }}
          aria-label="इतिहास पुन्हा मिळवा"
        >
          <RefreshCw size={14} className={loading ? 'animate-spin' : ''} />
        </button>
      </div>

      <form onSubmit={handleSearch} className="mb-3 flex items-center gap-2">
        <input
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          placeholder="जतन केलेली माहिती शोधा..."
          aria-label="आवाजातील माहिती शोधा"
          className="min-w-0 flex-1 rounded-lg px-2.5 py-2 text-xs outline-none"
          style={{ background: 'var(--color-input-bg)', border: '1px solid var(--color-input-border)', color: 'var(--color-text)' }}
        />
        <button
          type="submit"
          className="rounded-lg p-2"
          style={{ background: 'var(--color-bg-tertiary)', color: 'var(--color-text-secondary)' }}
          aria-label="शोधा"
        >
          <Search size={14} />
        </button>
      </form>

      {loading && items.length === 0 ? (
        <p className="text-xs" style={{ color: 'var(--color-text-tertiary)' }} role="status">माहिती मिळवत आहे...</p>
      ) : items.length === 0 ? (
        <p className="text-xs" style={{ color: 'var(--color-text-tertiary)' }}>जतन केलेली माहिती सापडली नाही.</p>
      ) : (
        <ul className="space-y-2">
          {items.map((item) => (
            <li key={item.id} className="rounded-lg p-2.5" style={{ background: 'var(--color-bg-secondary)' }}>
              <div className="flex items-start justify-between gap-2">
                <div className="min-w-0">
                  <p className="break-words text-xs font-semibold" style={{ color: 'var(--color-text)' }}>{item.title}</p>
                  <time className="mt-1 block text-[10px]" style={{ color: 'var(--color-text-tertiary)' }} dateTime={item.created_at}>
                    {new Date(item.created_at).toLocaleString('mr-IN')}
                  </time>
                </div>
                <button
                  type="button"
                  onClick={() => void handleDelete(item.id)}
                  disabled={deletingId === item.id}
                  className="shrink-0 rounded-md p-1.5 disabled:opacity-50"
                  style={{ color: 'var(--color-error)' }}
                  aria-label={`हटवा: ${item.title}`}
                  title="ही जतन केलेली माहिती हटवा"
                >
                  <Trash2 size={13} />
                </button>
              </div>
              {item.key_points.length > 0 && (
                <div className="mt-2">
                  <p className="mb-1 text-[10px] font-semibold" style={{ color: 'var(--color-text-secondary)' }}>महत्त्वाचे मुद्दे</p>
                  <ul className="list-disc space-y-0.5 pl-4 text-[11px]" style={{ color: 'var(--color-text-secondary)' }}>
                    {item.key_points.map((point, index) => <li key={index}>{point}</li>)}
                  </ul>
                </div>
              )}
              <details className="mt-2">
                <summary className="cursor-pointer text-[10px]" style={{ color: 'var(--color-accent)' }}>पूर्ण मजकूर पहा</summary>
                <p className="mt-1 whitespace-pre-wrap break-words text-xs" style={{ color: 'var(--color-text-secondary)' }}>{item.transcript}</p>
              </details>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
