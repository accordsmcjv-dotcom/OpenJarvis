import { useCallback, useEffect, useMemo, useState } from "react";
import {
  fetchBusinessFollowups, createBusinessFollowup, completeBusinessFollowup, updateBusinessFollowup,
  type BusinessFollowup,
} from "../../lib/api";

type FollowupStatus = BusinessFollowup["status"];
type FollowupPriority = NonNullable<BusinessFollowup["priority"]>;

const localDate = () => {
  const now = new Date();
  return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}-${String(now.getDate()).padStart(2, "0")}`;
};

const dueLabel = (date: string) => {
  if (!date) return "तारीख निश्चित नाही";
  const today = localDate();
  if (date < today) return "मुदत संपली";
  if (date === today) return "आज";
  return date;
};

export function SmartBusinessAssistant() {
  const [items, setItems] = useState<BusinessFollowup[]>([]);
  const [client, setClient] = useState("");
  const [project, setProject] = useState("");
  const [dueDate, setDueDate] = useState("");
  const [note, setNote] = useState("");
  const [phone, setPhone] = useState("");
  const [email, setEmail] = useState("");
  const [category, setCategory] = useState("सामान्य");
  const [priority, setPriority] = useState<FollowupPriority>("normal");
  const [query, setQuery] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const refresh = useCallback(async () => {
    try { setItems(await fetchBusinessFollowups()); }
    catch (e: unknown) { setError(e instanceof Error ? e.message : "माहिती मिळाली नाही."); }
  }, []);

  useEffect(() => { void refresh(); }, [refresh]);

  const add = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true); setError("");
    try {
      await createBusinessFollowup({
        client: client.trim(), project: project.trim(),
        due_date: dueDate, note: note.trim(), phone: phone.trim(),
        email: email.trim(), category: category.trim(), priority,
      });
      setClient(""); setProject(""); setDueDate(""); setNote("");
      setPhone(""); setEmail(""); setCategory("सामान्य"); setPriority("normal");
      await refresh();
    } catch (e: unknown) { setError(e instanceof Error ? e.message : "जतन करता आले नाही."); }
    finally { setBusy(false); }
  };

  const update = async (id: string, values: {status?: FollowupStatus; priority?: FollowupPriority}) => {
    setError("");
    try {
      await updateBusinessFollowup({ id, ...values });
      await refresh();
    } catch (e: unknown) { setError(e instanceof Error ? e.message : "फॉलो-अप अद्ययावत करता आला नाही."); }
  };

  const complete = async (id: string) => {
    setError("");
    try { await completeBusinessFollowup(id); await refresh(); }
    catch (e: unknown) { setError(e instanceof Error ? e.message : "बदल करता आला नाही."); }
  };

  const today = localDate();
  const activeItems = items.filter(x => x.status !== "completed");
  const overdue = activeItems.filter(x => x.due_date && x.due_date < today).length;
  const dueToday = activeItems.filter(x => x.due_date === today).length;
  const upcoming = activeItems.filter(x => x.due_date > today).length;
  const visibleItems = useMemo(() => items
    .filter(item => `${item.client} ${item.project} ${item.note} ${item.phone || ""} ${item.email || ""}`
      .toLocaleLowerCase().includes(query.trim().toLocaleLowerCase()))
    .sort((a, b) => {
      if (a.status === "completed" && b.status !== "completed") return 1;
      if (b.status === "completed" && a.status !== "completed") return -1;
      if (!a.due_date) return 1;
      if (!b.due_date) return -1;
      return a.due_date.localeCompare(b.due_date);
    }), [items, query]);

  return (
    <section className="rounded-2xl border border-cyan-500/20 bg-slate-900/60 p-4 space-y-4">
      <div>
        <h2 className="text-lg font-semibold">Smart Business Assistant</h2>
        <p className="text-sm text-slate-400">Swachhand Architects · क्लायंट फॉलो-अप व्यवस्थापन</p>
      </div>
      <form onSubmit={add} className="grid grid-cols-1 sm:grid-cols-2 gap-3">
        <input required maxLength={160} value={client} onChange={e => setClient(e.target.value)}
          placeholder="क्लायंटचे नाव" className="rounded-lg bg-slate-800 p-3 text-sm" />
        <input required maxLength={180} value={project} onChange={e => setProject(e.target.value)}
          placeholder="प्रकल्प / साइटचे नाव" className="rounded-lg bg-slate-800 p-3 text-sm" />
        <input type="date" min={today} value={dueDate} onChange={e => setDueDate(e.target.value)}
          aria-label="फॉलो-अप तारीख" className="rounded-lg bg-slate-800 p-3 text-sm" />
        <input required maxLength={3000} value={note} onChange={e => setNote(e.target.value)}
          placeholder="पुढील फॉलो-अप / काम" className="rounded-lg bg-slate-800 p-3 text-sm" />
        <input maxLength={40} value={phone} onChange={e => setPhone(e.target.value)} placeholder="फोन (ऐच्छिक)" className="rounded-lg bg-slate-800 p-3 text-sm" />
        <input type="email" maxLength={160} value={email} onChange={e => setEmail(e.target.value)} placeholder="ईमेल (ऐच्छिक)" className="rounded-lg bg-slate-800 p-3 text-sm" />
        <input maxLength={80} value={category} onChange={e => setCategory(e.target.value)} placeholder="व्यवसाय प्रकार" className="rounded-lg bg-slate-800 p-3 text-sm" />
        <select value={priority} onChange={e => setPriority(e.target.value as FollowupPriority)} className="rounded-lg bg-slate-800 p-3 text-sm">
          <option value="low">कमी प्राधान्य</option><option value="normal">सामान्य</option><option value="high">तातडीचे</option>
        </select>
        <button disabled={busy} className="rounded-lg bg-cyan-700 px-4 py-2 text-sm font-medium disabled:opacity-50">
          {busy ? "जतन होत आहे..." : "फॉलो-अप जतन करा"}
        </button>
      </form>
      {error && <p role="alert" className="text-sm text-rose-400">{error}</p>}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-sm">
        <div className="rounded-lg bg-slate-800 p-3"><p className="text-slate-400">एकूण बाकी</p><strong>{activeItems.length}</strong></div>
        <div className="rounded-lg bg-slate-800 p-3"><p className="text-rose-300">मुदत संपली</p><strong>{overdue}</strong></div>
        <div className="rounded-lg bg-slate-800 p-3"><p className="text-amber-300">आजचे</p><strong>{dueToday}</strong></div>
        <div className="rounded-lg bg-slate-800 p-3"><p className="text-cyan-300">पुढील</p><strong>{upcoming}</strong></div>
      </div>
      <div className="flex gap-2">
        <input value={query} onChange={e => setQuery(e.target.value)} placeholder="क्लायंट / प्रकल्प शोधा"
          aria-label="फॉलो-अप शोधा" className="min-w-0 flex-1 rounded-lg bg-slate-800 p-3 text-sm" />
        <button type="button" onClick={() => void refresh()} className="rounded-lg border border-cyan-500/40 px-3 text-sm text-cyan-300">Refresh</button>
      </div>
      <div className="space-y-2">
        {visibleItems.map(item => (
          <article key={item.id} className="rounded-xl bg-slate-800/80 p-3 space-y-2">
            <div className="flex flex-wrap items-start justify-between gap-2">
              <div className="min-w-0">
                <p className="font-medium break-words">{item.client} · {item.project}</p>
                <p className="text-sm text-slate-300 whitespace-pre-wrap">{item.note}</p>
                {(item.phone || item.email) && <p className="text-xs text-slate-400">{[item.phone, item.email].filter(Boolean).join(" · ")}</p>}
                <p className="text-xs text-slate-400">{item.category || "सामान्य"} · {dueLabel(item.due_date)} · {item.status === "completed" ? "पूर्ण" : item.status === "in_progress" ? "काम सुरू" : "बाकी"}</p>
              </div>
              <span className={item.priority === "high" ? "text-xs text-rose-300" : "text-xs text-cyan-300"}>
                {item.priority === "high" ? "तातडीचे" : item.priority === "low" ? "कमी प्राधान्य" : "सामान्य"}
              </span>
            </div>
            {item.status !== "completed" && (
              <div className="flex flex-wrap items-center gap-2">
                <select aria-label={`${item.client} स्थिती`} value={item.status}
                  onChange={e => void update(item.id, {status: e.target.value as FollowupStatus})}
                  className="rounded-lg border border-slate-600 bg-slate-900 px-2 py-2 text-xs">
                  <option value="pending">बाकी</option><option value="in_progress">काम सुरू</option>
                </select>
                <select aria-label={`${item.client} प्राधान्य`} value={item.priority || "normal"}
                  onChange={e => void update(item.id, {priority: e.target.value as FollowupPriority})}
                  className="rounded-lg border border-slate-600 bg-slate-900 px-2 py-2 text-xs">
                  <option value="low">कमी</option><option value="normal">सामान्य</option><option value="high">तातडीचे</option>
                </select>
                <button type="button" onClick={() => void complete(item.id)}
                  className="rounded-lg border border-cyan-500/40 px-3 py-2 text-xs text-cyan-300">पूर्ण करा</button>
              </div>
            )}
          </article>
        ))}
        {!visibleItems.length && <p className="text-sm text-slate-400">{items.length ? "शोधाशी जुळणारा फॉलो-अप नाही." : "अजून फॉलो-अप नोंदवलेले नाहीत."}</p>}
      </div>
    </section>
  );
}
