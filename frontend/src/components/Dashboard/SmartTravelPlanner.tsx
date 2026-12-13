import { useCallback, useEffect, useState } from "react";
import { addShivamTravelPlan, fetchShivamTravelPlans } from "../../lib/api";
import { registerPlugin, Capacitor } from "@capacitor/core";

interface ShivamNavigationBridge { startNavigation(options: { origin?: string; destination: string; mode: string }): Promise<void>; }
const ShivamNavigation = registerPlugin<ShivamNavigationBridge>("ShivamNavigation");

type Mode = "car" | "bike" | "bus" | "train" | "flight" | "walk";
type Trip = {
  id: string; origin: string; destination: string; date: string;
  mode: Mode; notes: string; checklist: string[]; created_at: string;
  return_date?: string; budget?: number; accommodation?: string; stops?: string[]; companions?: string;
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
  const [returnDate, setReturnDate] = useState("");
  const [budget, setBudget] = useState("");
  const [accommodation, setAccommodation] = useState("");
  const [stops, setStops] = useState("");
  const [companions, setCompanions] = useState("");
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

  const navigate = async (place: string, travelMode: Mode) => {
    if (!place.trim()) { setStatus("जाण्याचे ठिकाण भरा."); return; }
    try {
      if (Capacitor.isNativePlatform()) {
        await ShivamNavigation.startNavigation({ origin: origin.trim(), destination: place.trim(), mode: travelMode });
      } else {
        const modes: Record<Mode, string> = { car: "driving", bike: "bicycling", bus: "transit", train: "transit", flight: "transit", walk: "walking" };
        const url = `https://www.google.com/maps/dir/?api=1${origin.trim() ? `&origin=${encodeURIComponent(origin.trim())}` : ""}&destination=${encodeURIComponent(place.trim())}${travelMode === "flight" ? "" : `&travelmode=${modes[travelMode]}`}`;
        window.open(url, "_blank", "noopener,noreferrer");
      }
    } catch (e: any) { setStatus(e.message || "Navigation सुरू करता आले नाही."); }
  };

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
        notes: notes.trim(), return_date: returnDate, budget: budget ? Number(budget) : 0,
        accommodation: accommodation.trim(), stops: stops.split(/\r?\n/).map(x => x.trim()).filter(Boolean),
        companions: companions.trim(),
        checklist: packing.split(/\r?\n/).map(x => x.trim()).filter(Boolean),
      });
      setOrigin(""); setDestination(""); setDate(""); setReturnDate(""); setBudget(""); setAccommodation(""); setStops(""); setCompanions(""); setNotes(""); setPacking("");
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
      <p className="text-xs opacity-70">ठिकाण शोधा आणि Google Maps मध्ये प्रत्यक्ष मार्गदर्शन सुरू करा.</p>
    </div>
    <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
      <input value={origin} onChange={e => setOrigin(e.target.value)}
        placeholder="कोठून निघणार?" className="w-full rounded-lg border bg-transparent p-2 text-sm" />
      <input value={destination} onChange={e => setDestination(e.target.value)}
        placeholder="कोठे जाणार?" className="w-full rounded-lg border bg-transparent p-2 text-sm" />
      <input type="date" value={date} onChange={e => setDate(e.target.value)}
        className="w-full rounded-lg border bg-transparent p-2 text-sm" />
      <input type="date" value={returnDate} min={date || undefined} onChange={e => setReturnDate(e.target.value)}
        className="w-full rounded-lg border bg-transparent p-2 text-sm" aria-label="परतीची तारीख" />
      <input type="number" min="0" max="100000000" value={budget} onChange={e => setBudget(e.target.value)}
        placeholder="अंदाजे बजेट (₹)" className="w-full rounded-lg border bg-transparent p-2 text-sm" />
      <input value={accommodation} onChange={e => setAccommodation(e.target.value)}
        placeholder="हॉटेल / राहण्याचे ठिकाण" className="w-full rounded-lg border bg-transparent p-2 text-sm" />
      <input value={companions} onChange={e => setCompanions(e.target.value)}
        placeholder="सोबत येणारे प्रवासी" className="w-full rounded-lg border bg-transparent p-2 text-sm" />
      <select value={mode} onChange={e => setMode(e.target.value as Mode)}
        className="w-full rounded-lg border bg-transparent p-2 text-sm">
        {modes.map(m => <option key={m.value} value={m.value}>{m.label}</option>)}
      </select>
    </div>
    <textarea value={stops} onChange={e => setStops(e.target.value)} placeholder={"मधली ठिकाणे (प्रत्येक नवीन ओळीत)"} rows={2} className="w-full rounded-lg border bg-transparent p-2 text-sm" />
    <textarea value={notes} onChange={e => setNotes(e.target.value)}
      placeholder="प्रवासाच्या टिपा..." rows={2}
      className="w-full rounded-lg border bg-transparent p-2 text-sm" />
    <textarea value={packing} onChange={e => setPacking(e.target.value)}
      placeholder={"सामानाची यादी (प्रत्येक वस्तू नवीन ओळीत)\nउदा. कपडे\nचार्जर\nऔषधे"} rows={3}
      className="w-full rounded-lg border bg-transparent p-2 text-sm" />
    <div className="flex flex-wrap gap-2">
      <button type="button" onClick={() => void navigate(destination, mode)} disabled={!destination.trim()}
        className="rounded-lg border border-cyan-400/50 px-4 py-2 text-sm disabled:opacity-40">मार्ग दाखवा / Navigation सुरू करा</button>
      <button type="button" onClick={() => void save()} disabled={busy}
        className="rounded-lg border px-4 py-2 text-sm disabled:opacity-50">
        {busy ? "जतन करत आहे..." : "प्रवास जतन करा"}
      </button>
    </div>
    {status && <p className="text-xs opacity-80">{status}</p>}
    <div className="space-y-2">
      <div className="flex items-center justify-between gap-2">
        <h3 className="font-medium text-sm">जतन केलेले प्रवास ({trips.length})</h3>
        <button type="button" onClick={() => void refresh()} className="rounded-lg border px-3 py-1 text-xs">Refresh</button>
      </div>
      {trips.map(t => <article key={t.id} className="rounded-lg border p-3 space-y-1">
        <p className="font-medium text-sm break-words">{t.origin} → {t.destination}</p>
        <p className="text-xs opacity-70">{t.date}{t.return_date ? ` ते ${t.return_date}` : ""} · {modes.find(m => m.value === t.mode)?.label || t.mode}{t.budget ? ` · बजेट ₹${Number(t.budget).toLocaleString("en-IN")}` : ""}</p>
        {t.notes && <p className="text-sm whitespace-pre-wrap">{t.notes}</p>}
        {t.accommodation && <p className="text-xs opacity-75">राहण्याचे ठिकाण: {t.accommodation}</p>}
        {t.companions && <p className="text-xs opacity-75">प्रवासी: {t.companions}</p>}
        {(t.stops?.length ?? 0) > 0 && <p className="text-xs opacity-75">मधली ठिकाणे: {(t.stops ?? []).join(" → ")}</p>}
        <button type="button" onClick={() => void navigate(t.destination, t.mode)} className="mt-2 rounded-lg border border-cyan-400/50 px-3 py-1.5 text-xs">या ठिकाणी Navigation सुरू करा</button>
        {t.checklist?.length > 0 && <div className="text-xs space-y-1">
          <p className="font-medium">सामानाची यादी</p>
          {t.checklist.map((item, i) => <p key={`${t.id}-${i}`}>☐ {item}</p>)}
        </div>}
      </article>)}
      {trips.length === 0 && <p className="text-xs opacity-60">अजून प्रवास जतन केलेला नाही.</p>}
    </div>
    <p className="text-xs opacity-60">प्रत्यक्ष मार्ग आणि वळणावळणाचे दिशादर्शन Google Maps किंवा फोनमधील उपलब्ध नकाशा अॅपमध्ये चालेल. इंटरनेट आणि Location सुरू असणे आवश्यक आहे.</p>
  </section>;
}
