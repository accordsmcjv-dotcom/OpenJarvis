import { useCallback, useEffect, useState } from "react";
import { addShivamTravelPlan, fetchShivamTravelPlans } from "../../lib/api";

type Mode = "car" | "bike" | "bus" | "train" | "flight" | "walk";
type Trip = {
  id: string; origin: string; destination: string; date: string;
  mode: Mode; notes: string; checklist: string[]; created_at: string;
};
const modes: { value: Mode; label: string }[] = [
  { value: "car", label: "कार" }, { value: "bike", label: "दुचाकी" },
  { value: "bus", label: "बस" }, { value: "train", label: "रेल्वे" },
  { value: "flight", label: "विमान" }, { value: "walk", label: "पायी" },
];

export function SmartTravelPlanner() {
  const [origin, setOrigin] = useState("");
  const [destination, setDestination] = useState("");
  const [date, setDate] = useState("");
  const [mode, setMode] = useState<Mode>("car");
  const [notes, setNotes] = useState("");
  const [packing, setPacking] = useState("");
  const [trips, setTrips] = useState<Trip[]>([]);
  const [status, setStatus] = useState("");
  const [busy, setBusy] = useState(false);

  const refresh = useCallback(async () => {
    try {
      const data = await fetchShivamTravelPlans();
      setTrips(data.items || []);
    } catch (e: any) {
      setStatus(e.message || "प्रवासाची माहिती मिळाली नाही.");
    }
  }, []);

  useEffect(() => { void refresh(); }, [refresh]);

  const save = async () => {
    if (!origin.trim() || !destination.trim() || !date) {
      setStatus("सुरुवात, गंतव्य आणि तारीख भरा.");
      return;
    }
    setBusy(true);
    setStatus("");
    try {
      await addShivamTravelPlan({
        origin: origin.trim(), destination: destination.trim(), date, mode,
        notes: notes.trim(),
        checklist: packing.split(/\r?\n/).map(x => x.trim()).filter(Boolean),
      });
      setOrigin(""); setDestination(""); setDate(""); setNotes(""); setPacking("");
      setMode("car");
      setStatus("प्रवासाचे नियोजन जतन झाले.");
      await refresh();
    } catch (e: any) {
      setStatus(e.message || "नोंद जतन झाली नाही.");
    } finally {
      setBusy(false);
    }
  };

  return <section className="hud-panel rounded-xl p-4 space-y-3">
    <div>
      <h2 className="text-lg font-semibold">43. Smart Travel Planner</h2>
      <p className="text-xs opacity-70">प्रवासाचे नियोजन आणि सामानाची यादी जतन करा.</p>
    </div>
    <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
      <input value={origin} onChange={e => setOrigin(e.target.value)}
        placeholder="कोठून निघणार?" className="w-full rounded-lg border bg-transparent p-2 text-sm" />
      <input value={destination} onChange={e => setDestination(e.target.value)}
        placeholder="कोठे जाणार?" className="w-full rounded-lg border bg-transparent p-2 text-sm" />
      <input type="date" value={date} onChange={e => setDate(e.target.value)}
        className="w-full rounded-lg border bg-transparent p-2 text-sm" />
      <select value={mode} onChange={e => setMode(e.target.value as Mode)}
        className="w-full rounded-lg border bg-transparent p-2 text-sm">
        {modes.map(m => <option key={m.value} value={m.value}>{m.label}</option>)}
      </select>
    </div>
    <textarea value={notes} onChange={e => setNotes(e.target.value)}
      placeholder="प्रवासाच्या टिपा..." rows={2}
      className="w-full rounded-lg border bg-transparent p-2 text-sm" />
    <textarea value={packing} onChange={e => setPacking(e.target.value)}
      placeholder={"सामानाची यादी (प्रत्येक वस्तू नवीन ओळीत)\nउदा. कपडे\nचार्जर\nऔषधे"} rows={3}
      className="w-full rounded-lg border bg-transparent p-2 text-sm" />
    <button type="button" onClick={() => void save()} disabled={busy}
      className="rounded-lg border px-4 py-2 text-sm disabled:opacity-50">
      {busy ? "जतन करत आहे..." : "प्रवास जतन करा"}
    </button>
    {status && <p className="text-xs opacity-80">{status}</p>}
    <div className="space-y-2">
      <div className="flex items-center justify-between gap-2">
        <h3 className="font-medium text-sm">जतन केलेले प्रवास ({trips.length})</h3>
        <button type="button" onClick={() => void refresh()} className="rounded-lg border px-3 py-1 text-xs">Refresh</button>
      </div>
      {trips.map(t => <article key={t.id} className="rounded-lg border p-3 space-y-1">
        <p className="font-medium text-sm break-words">{t.origin} → {t.destination}</p>
        <p className="text-xs opacity-70">{t.date} · {modes.find(m => m.value === t.mode)?.label || t.mode}</p>
        {t.notes && <p className="text-sm whitespace-pre-wrap">{t.notes}</p>}
        {t.checklist?.length > 0 && <div className="text-xs space-y-1">
          <p className="font-medium">सामानाची यादी</p>
          {t.checklist.map((item, i) => <p key={`${t.id}-${i}`}>☐ {item}</p>)}
        </div>}
      </article>)}
      {trips.length === 0 && <p className="text-xs opacity-60">अजून प्रवास जतन केलेला नाही.</p>}
    </div>
    <p className="text-xs opacity-60">ही स्थानिक नियोजन नोंद आहे. Live मार्ग आणि प्रवासाचा अंदाज येथे उपलब्ध नाही.</p>
  </section>;
}
