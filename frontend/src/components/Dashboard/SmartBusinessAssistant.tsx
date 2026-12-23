import { useCallback, useEffect, useState } from "react";
import {
  fetchBusinessFollowups, createBusinessFollowup, completeBusinessFollowup,
  type BusinessFollowup,
} from "../../lib/api";

export function SmartBusinessAssistant() {
  const [items, setItems] = useState<BusinessFollowup[]>([]);
  const [client, setClient] = useState("");
  const [project, setProject] = useState("");
  const [dueDate, setDueDate] = useState("");
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const refresh = useCallback(async () => {
    try { setItems(await fetchBusinessFollowups()); }
    catch (e: any) { setError(e?.message || "माहिती मिळाली नाही."); }
  }, []);

  useEffect(() => { void refresh(); }, [refresh]);

  const add = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true); setError("");
    try {
      await createBusinessFollowup({
        client: client.trim(), project: project.trim(),
        due_date: dueDate, note: note.trim(),
      });
      setClient(""); setProject(""); setDueDate(""); setNote("");
      await refresh();
    } catch (e: any) { setError(e?.message || "जतन करता आले नाही."); }
    finally { setBusy(false); }
  };

  const complete = async (id: string) => {
    setError("");
    try { await completeBusinessFollowup(id); await refresh(); }
    catch (e: any) { setError(e?.message || "बदल करता आला नाही."); }
  };

  const pending = items.filter(x => x.status !== "completed");
  return (
    <section className="rounded-2xl border border-cyan-500/20 bg-slate-900/60 p-4 space-y-4">
      <div>
        <h2 className="text-lg font-semibold">28. Smart Business Assistant</h2>
        <p className="text-sm text-slate-400">Swachhand Architects · क्लायंट फॉलो-अप</p>
      </div>
      <form onSubmit={add} className="grid grid-cols-1 sm:grid-cols-2 gap-3">
        <input required value={client} onChange={e => setClient(e.target.value)}
          placeholder="क्लायंटचे नाव" className="rounded-lg bg-slate-800 p-3 text-sm" />
        <input required value={project} onChange={e => setProject(e.target.value)}
          placeholder="प्रकल्प / साइटचे नाव" className="rounded-lg bg-slate-800 p-3 text-sm" />
        <input type="date" value={dueDate} onChange={e => setDueDate(e.target.value)}
          className="rounded-lg bg-slate-800 p-3 text-sm" />
        <input required value={note} onChange={e => setNote(e.target.value)}
          placeholder="पुढील फॉलो-अप / काम" className="rounded-lg bg-slate-800 p-3 text-sm" />
        <button disabled={busy} className="rounded-lg bg-cyan-700 px-4 py-2 text-sm font-medium disabled:opacity-50">
          {busy ? "जतन होत आहे..." : "फॉलो-अप जतन करा"}
        </button>
      </form>
      {error && <p className="text-sm text-rose-400">{error}</p>}
      <div className="flex items-center justify-between text-sm">
        <span>बाकी फॉलो-अप: {pending.length}</span>
        <button onClick={() => void refresh()} className="text-cyan-400">Refresh</button>
      </div>
      <div className="space-y-2">
        {items.map(item => (
          <article key={item.id} className="rounded-xl bg-slate-800/80 p-3 flex gap-3 justify-between">
            <div className="min-w-0">
              <p className="font-medium">{item.client} · {item.project}</p>
              <p className="text-sm text-slate-300">{item.note}</p>
              <p className="text-xs text-slate-400">{item.due_date || "तारीख निश्चित नाही"} · {item.status === "completed" ? "पूर्ण" : "बाकी"}</p>
            </div>
            {item.status !== "completed" && (
              <button onClick={() => void complete(item.id)}
                className="shrink-0 self-center rounded-lg border border-cyan-500/40 px-3 py-2 text-xs text-cyan-300">
                पूर्ण
              </button>
            )}
          </article>
        ))}
        {!items.length && <p className="text-sm text-slate-400">अजून फॉलो-अप नोंदवलेले नाहीत.</p>}
      </div>
    </section>
  );
}
