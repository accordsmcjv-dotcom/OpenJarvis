import { useCallback, useEffect, useState } from "react";
import {
  fetchBusinessFollowups, createBusinessFollowup, completeBusinessFollowup, updateBusinessFollowup,
  type BusinessFollowup,
} from "../../lib/api";

export function SmartBusinessAssistant() {
  const [items, setItems] = useState<BusinessFollowup[]>([]);
  const [client, setClient] = useState("");
  const [project, setProject] = useState("");
  const [dueDate, setDueDate] = useState("");
  const [note, setNote] = useState("");
  const [phone, setPhone] = useState("");
  const [email, setEmail] = useState("");
  const [category, setCategory] = useState("सामान्य");
  const [priority, setPriority] = useState<"low" | "normal" | "high">("normal");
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
        due_date: dueDate, note: note.trim(), phone: phone.trim(),
        email: email.trim(), category, priority,
      });
      setClient(""); setProject(""); setDueDate(""); setNote("");
      setPhone(""); setEmail(""); setCategory("सामान्य"); setPriority("normal");
      await refresh();
    } catch (e: any) { setError(e?.message || "जतन करता आले नाही."); }
    finally { setBusy(false); }
  };

  const start = async (id: string) => {
    setError("");
    try { await updateBusinessFollowup({ id, status: "in_progress", priority: "normal" }); await refresh(); }
    catch (e: any) { setError(e?.message || "फॉलो-अप सुरू करता आला नाही."); }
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
        <h2 className="text-lg font-semibold">Smart Business Assistant</h2>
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
        <input value={phone} onChange={e => setPhone(e.target.value)} placeholder="फोन (ऐच्छिक)" className="rounded-lg bg-slate-800 p-3 text-sm" />
        <input type="email" value={email} onChange={e => setEmail(e.target.value)} placeholder="ईमेल (ऐच्छिक)" className="rounded-lg bg-slate-800 p-3 text-sm" />
        <input value={category} onChange={e => setCategory(e.target.value)} placeholder="व्यवसाय प्रकार" className="rounded-lg bg-slate-800 p-3 text-sm" />
        <select value={priority} onChange={e => setPriority(e.target.value as typeof priority)} className="rounded-lg bg-slate-800 p-3 text-sm">
          <option value="low">कमी प्राधान्य</option><option value="normal">सामान्य</option><option value="high">तातडीचे</option>
        </select>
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
              {(item.phone || item.email) && <p className="text-xs text-slate-400">{[item.phone, item.email].filter(Boolean).join(" · ")}</p>}
              <p className="text-xs text-cyan-300">{item.category || "सामान्य"} · {item.priority === "high" ? "तातडीचे" : item.priority === "low" ? "कमी" : "सामान्य"}</p>
              <p className="text-xs text-slate-400">{item.due_date || "तारीख निश्चित नाही"} · {item.status === "completed" ? "पूर्ण" : item.status === "in_progress" ? "काम सुरू" : "बाकी"}</p>
            </div>
            {item.status === "pending" && <button onClick={() => void start(item.id)}
              className="shrink-0 self-center rounded-lg border border-amber-500/40 px-3 py-2 text-xs text-amber-300">काम सुरू</button>}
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
