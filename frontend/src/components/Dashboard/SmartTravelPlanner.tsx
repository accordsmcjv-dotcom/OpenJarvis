import { useCallback, useEffect, useState } from "react";
import { addShivamTravelPlan, fetchShivamTravelPlans, runDeepResearch } from "../../lib/api";
import { registerPlugin, Capacitor } from "@capacitor/core";

interface ShivamNavigationBridge { startNavigation(options: { origin?: string; destination: string; mode: string }): Promise<void>; }
const ShivamNavigation = registerPlugin<ShivamNavigationBridge>("ShivamNavigation");

type Mode = "car" | "bike" | "bus" | "train" | "flight" | "walk";
type Trip = {
  id: string; origin: string; destination: string; date: string;
  mode: Mode; notes: string; checklist: string[]; created_at: string;
  return_date?: string; budget?: number; accommodation?: string; stops?: string[]; companions?: string;
};
type Place = { name: string; latitude: number; longitude: number };
type RouteInfo = { distance_km: number; duration_minutes: number; alternatives: number; provider: string; legs: { distance_km: number; duration_minutes: number }[]; via: string[] };
type WeatherInfo = { temperature: number; apparent_temperature: number; precipitation: number; wind_speed: number; weather_code: number; time: string };

const modes: { value: Mode; label: string }[] = [
  { value: "car", label: "कार" }, { value: "bike", label: "दुचाकी" }, { value: "bus", label: "बस" },
  { value: "train", label: "रेल्वे" }, { value: "flight", label: "विमान" }, { value: "walk", label: "पायी" },
];
const weatherLabel = (code: number) => code === 0 ? "निरभ्र आकाश" : code <= 3 ? "ढगाळ" : code <= 48 ? "धुके" : code <= 67 ? "पाऊस" : code <= 77 ? "हिमवृष्टी" : code <= 82 ? "पावसाच्या सरी" : code <= 86 ? "हिमवृष्टी" : "वादळी हवामान";

async function geocodePlace(name: string): Promise<Place> {
  const url = "https://geocoding-api.open-meteo.com/v1/search?count=1&language=mr&format=json&name=" + encodeURIComponent(name);
  const response = await fetch(url);
  if (!response.ok) throw new Error("ठिकाण शोध सेवा उपलब्ध नाही.");
  const data = await response.json();
  const place = data.results?.[0];
  if (!place) throw new Error("ठिकाण सापडले नाही. शहर व देशासह नाव लिहा.");
  return { name: [place.name, place.admin1, place.country].filter(Boolean).join(", "), latitude: place.latitude, longitude: place.longitude };
}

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
  const [liveBusy, setLiveBusy] = useState(false);
  const [searchBusy, setSearchBusy] = useState(false);
  const [routeInfo, setRouteInfo] = useState<RouteInfo | null>(null);
  const [weather, setWeather] = useState<{ place: string; info: WeatherInfo } | null>(null);
  const [liveFindings, setLiveFindings] = useState<{ title: string; summary: string; url: string }[]>([]);
  const [liveSummary, setLiveSummary] = useState("");
  const [researchUpdatedAt, setResearchUpdatedAt] = useState("");
  const [tripForecast, setTripForecast] = useState<{ date: string; min: number; max: number; rain: number; code: number } | null>(null);

  const refresh = useCallback(async () => {
    try {
      const data = await fetchShivamTravelPlans();
      setTrips(data.items || []);
    } catch (e: any) { setStatus(e.message || "प्रवासाची माहिती मिळाली नाही."); }
  }, []);
  useEffect(() => { void refresh(); }, [refresh]);

  const navigate = async (place: string, travelMode: Mode, start: string = origin, via: string[] = []) => {
    if (!place.trim()) { setStatus("जाण्याचे ठिकाण भरा."); return; }
    try {
      if (Capacitor.isNativePlatform()) {
        await ShivamNavigation.startNavigation({ origin: start.trim(), destination: place.trim(), mode: travelMode });
      } else {
        const mapModes: Record<Mode, string> = { car: "driving", bike: "bicycling", bus: "transit", train: "transit", flight: "transit", walk: "walking" };
        const url = `https://www.google.com/maps/dir/?api=1${start.trim() ? `&origin=${encodeURIComponent(start.trim())}` : ""}&destination=${encodeURIComponent(place.trim())}${via.length ? `&waypoints=${encodeURIComponent(via.join("|"))}` : ""}${travelMode === "flight" ? "" : `&travelmode=${mapModes[travelMode]}`}`;
        window.open(url, "_blank", "noopener,noreferrer");
        return;
        window.open(url, "_blank", "noopener,noreferrer");
      }
    } catch (e: any) { setStatus(e.message || "Navigation सुरू करता आले नाही."); }
  };

  const loadLiveRouteAndWeather = async () => {
    if (!origin.trim() || !destination.trim()) { setStatus("Live मार्गासाठी सुरुवात आणि गंतव्य भरा."); return; }
    if (returnDate && date && returnDate < date) { setStatus("परतीची तारीख प्रवासाच्या तारखेपूर्वी असू शकत नाही."); return; }
    setLiveBusy(true); setRouteInfo(null); setWeather(null); setTripForecast(null); setStatus("");
    try {
      const stopNames = stops.split(/\\r?\\n/).map(x => x.trim()).filter(Boolean).slice(0, 8);
      const places = await Promise.all([origin.trim(), ...stopNames, destination.trim()].map(geocodePlace));
      const from = places[0];
      const to = places[places.length - 1];
      if (mode === "car") {
        try {
          const coordinates = places.map(p => `${p.longitude},${p.latitude}`).join(";");
          const routeUrl = `https://router.project-osrm.org/route/v1/driving/${coordinates}?overview=false&alternatives=true&steps=false`;
          const routeResponse = await fetch(routeUrl);
          if (routeResponse.ok) {
            const routeData = await routeResponse.json();
            if (routeData.code === "Ok" && routeData.routes?.[0]) {
              const selected = routeData.routes[0];
              setRouteInfo({
                distance_km: selected.distance / 1000,
                duration_minutes: selected.duration / 60,
                alternatives: Math.max(0, routeData.routes.length - 1),
                provider: "OpenStreetMap / OSRM",
                legs: (selected.legs || []).map((leg: any) => ({ distance_km: (leg.distance || 0) / 1000, duration_minutes: (leg.duration || 0) / 60 })),
                via: stopNames,
              });
            }
          }
        } catch { /* Route estimate is optional; weather is still useful. */ }
      }
      const forecastUrl = `https://api.open-meteo.com/v1/forecast?latitude=${to.latitude}&longitude=${to.longitude}&current=temperature_2m,apparent_temperature,precipitation,wind_speed_10m,weather_code&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max&forecast_days=16&timezone=auto`;
      const forecastResponse = await fetch(forecastUrl);
      if (!forecastResponse.ok) throw new Error("हवामानाची माहिती मिळाली नाही.");
      const forecast = await forecastResponse.json();
      const current = forecast.current;
      if (current) setWeather({ place: to.name, info: { temperature: current.temperature_2m, apparent_temperature: current.apparent_temperature, precipitation: current.precipitation ?? 0, wind_speed: current.wind_speed_10m, weather_code: current.weather_code, time: current.time } });
      const daily = forecast.daily;
      if (date && Array.isArray(daily?.time)) {
        const dayIndex = daily.time.indexOf(date);
        if (dayIndex >= 0) setTripForecast({
          date,
          min: daily.temperature_2m_min?.[dayIndex],
          max: daily.temperature_2m_max?.[dayIndex],
          rain: daily.precipitation_probability_max?.[dayIndex] ?? 0,
          code: daily.weather_code?.[dayIndex] ?? 0,
        });
        else setStatus("प्रवासाची तारीख पुढील १६ दिवसांच्या हवामान अंदाजाबाहेर आहे; सध्याचे हवामान दाखवले आहे.");
      }
      if (mode !== "car") setStatus("या प्रवासप्रकारासाठी OSRM मार्गाचा अंदाज उपलब्ध नाही. अधिकृत वेळापत्रक शोधा किंवा नकाशा अॅपमध्ये Navigation उघडा.");
    } catch (e: any) { setStatus(e.message || "Live माहिती मिळवता आली नाही."); }
    finally { setLiveBusy(false); }
  };

  const searchTravelServices = async () => {
    if (!origin.trim() || !destination.trim() || !date) { setStatus("वाहतूक / हॉटेल शोधण्यासाठी सुरुवात, गंतव्य आणि प्रवासाची तारीख भरा."); return; }
    if (returnDate && returnDate < date) { setStatus("परतीची तारीख प्रवासाच्या तारखेपूर्वी असू शकत नाही."); return; }
    setSearchBusy(true); setLiveFindings([]); setLiveSummary(""); setStatus("");
    try {
      const query = `India travel ${origin.trim()} to ${destination.trim()}, date ${date}, return ${returnDate || "one way"}: official bus train flight schedules and booking pages; hotels near destination with published prices; budget INR ${budget || "unspecified"}. State source date and do not claim live seat or room availability unless verified by the provider.`.slice(0, 500);
      const result = await runDeepResearch(query, true);
      setLiveSummary(result.summary || "");
      setLiveFindings((result.findings || []).filter(item => item.url && /^https?:\/\//i.test(item.url)));
      if (!result.findings?.length) setStatus("विश्वसनीय Live निकाल मिळाले नाहीत. तारीख व ठिकाण तपासा.");
    } catch (e: any) { setStatus(e.message || "Live प्रवास शोध अयशस्वी. Tavily API Key तपासा."); }
    finally { setSearchBusy(false); }
  };

  const save = async () => {
    if (!origin.trim() || !destination.trim() || !date) { setStatus("सुरुवात, गंतव्य आणि तारीख भरा."); return; }
    setBusy(true); setStatus("");
    try {
      await addShivamTravelPlan({
        origin: origin.trim(), destination: destination.trim(), date, mode, notes: notes.trim(),
        return_date: returnDate, budget: budget ? Number(budget) : 0, accommodation: accommodation.trim(),
        stops: stops.split(/\r?\n/).map(x => x.trim()).filter(Boolean), companions: companions.trim(),
        checklist: packing.split(/\r?\n/).map(x => x.trim()).filter(Boolean),
      });
      setOrigin(""); setDestination(""); setDate(""); setReturnDate(""); setBudget(""); setAccommodation(""); setStops(""); setCompanions(""); setNotes(""); setPacking(""); setMode("car");
      setRouteInfo(null); setWeather(null); setTripForecast(null); setLiveFindings([]); setLiveSummary(""); setResearchUpdatedAt("");
      setStatus("प्रवासाचे नियोजन जतन झाले."); await refresh();
    } catch (e: any) { setStatus(e.message || "नोंद जतन झाली नाही."); }
    finally { setBusy(false); }
  };

  return <section className="hud-panel rounded-xl p-4 space-y-3">
    <div>
      <h2 className="text-lg font-semibold">43. Smart Travel Planner</h2>
      <p className="text-xs opacity-70">Live नकाशा मार्ग, गंतव्याचे हवामान आणि ताजे वाहतूक / हॉटेल शोध.</p>
    </div>
    <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
      <input value={origin} onChange={e => setOrigin(e.target.value)} placeholder="कोठून निघणार? (शहर)" className="w-full rounded-lg border bg-transparent p-2 text-sm" />
      <input value={destination} onChange={e => setDestination(e.target.value)} placeholder="कोठे जाणार? (शहर)" className="w-full rounded-lg border bg-transparent p-2 text-sm" />
      <input type="date" value={date} onChange={e => setDate(e.target.value)} className="w-full rounded-lg border bg-transparent p-2 text-sm" />
      <input type="date" value={returnDate} min={date || undefined} onChange={e => setReturnDate(e.target.value)} className="w-full rounded-lg border bg-transparent p-2 text-sm" aria-label="परतीची तारीख" />
      <input type="number" min="0" max="100000000" value={budget} onChange={e => setBudget(e.target.value)} placeholder="अंदाजे बजेट (₹)" className="w-full rounded-lg border bg-transparent p-2 text-sm" />
      <input value={accommodation} onChange={e => setAccommodation(e.target.value)} placeholder="हॉटेल / राहण्याचे ठिकाण" className="w-full rounded-lg border bg-transparent p-2 text-sm" />
      <input value={companions} onChange={e => setCompanions(e.target.value)} placeholder="सोबत येणारे प्रवासी" className="w-full rounded-lg border bg-transparent p-2 text-sm" />
      <select value={mode} onChange={e => setMode(e.target.value as Mode)} className="w-full rounded-lg border bg-transparent p-2 text-sm">
        {modes.map(m => <option key={m.value} value={m.value}>{m.label}</option>)}
      </select>
    </div>
    <textarea value={stops} onChange={e => setStops(e.target.value)} placeholder="मधली ठिकाणे (प्रत्येक नवीन ओळीत)" rows={2} className="w-full rounded-lg border bg-transparent p-2 text-sm" />
    <textarea value={notes} onChange={e => setNotes(e.target.value)} placeholder="प्रवासाच्या टिपा..." rows={2} className="w-full rounded-lg border bg-transparent p-2 text-sm" />
    <textarea value={packing} onChange={e => setPacking(e.target.value)} placeholder={"सामानाची यादी (प्रत्येक वस्तू नवीन ओळीत)\nउदा. कपडे\nचार्जर\nऔषधे"} rows={3} className="w-full rounded-lg border bg-transparent p-2 text-sm" />
    <div className="flex flex-wrap gap-2">
      <button type="button" onClick={() => void loadLiveRouteAndWeather()} disabled={liveBusy} className="rounded-lg border border-cyan-400/50 px-4 py-2 text-sm disabled:opacity-40">{liveBusy ? "Live माहिती घेत आहे..." : "Live मार्ग व हवामान"}</button>
      <button type="button" onClick={() => void searchTravelServices()} disabled={searchBusy} className="rounded-lg border border-cyan-400/50 px-4 py-2 text-sm disabled:opacity-40">{searchBusy ? "शोध सुरू आहे..." : "बस / रेल्वे / विमान / हॉटेल शोधा"}</button>
      <button type="button" onClick={() => void navigate(destination, mode)} disabled={!destination.trim()} className="rounded-lg border border-cyan-400/50 px-4 py-2 text-sm disabled:opacity-40">Google Maps Navigation</button>
      <button type="button" onClick={() => void save()} disabled={busy} className="rounded-lg border px-4 py-2 text-sm disabled:opacity-50">{busy ? "जतन करत आहे..." : "प्रवास जतन करा"}</button>
    </div>
    {status && <p role="status" className="text-xs opacity-80">{status}</p>}
    {routeInfo && <div className="rounded-lg border border-cyan-400/30 p-3 space-y-1">
      <p className="font-medium text-sm">मार्गाचा अंदाज · {routeInfo.provider}</p>
      <p className="text-sm">{routeInfo.distance_km.toFixed(1)} किमी · अंदाजे {Math.round(routeInfo.duration_minutes)} मिनिटे · पर्यायी मार्ग: {routeInfo.alternatives}</p>
      <p className="text-xs opacity-70">हा रस्त्यावरील अंतर / वेळेचा अंदाज आहे; Live traffic समाविष्ट नाही. प्रत्यक्ष वाहतूक वळणांसाठी Google Maps उघडा.</p>
      {routeInfo.legs.map((leg, i) => <p key={i} className="text-xs opacity-70">टप्पा {i + 1}: {leg.distance_km.toFixed(1)} किमी · {Math.round(leg.duration_minutes)} मिनिटे</p>)}
      {routeInfo.via.length > 0 && <p className="text-xs opacity-70">मधली ठिकाणे: {routeInfo.via.join(" → ")}</p>}
    </div>}
    {weather && <div className="rounded-lg border p-3 space-y-1">
      <p className="font-medium text-sm">गंतव्याचे सध्याचे हवामान · {weather.place}</p>
      <p className="text-sm">{weatherLabel(weather.info.weather_code)} · {weather.info.temperature}°C · जाणवणारे {weather.info.apparent_temperature}°C</p>
      <p className="text-xs opacity-75">सध्याचा पाऊस {weather.info.precipitation} मिमी · वारा {weather.info.wind_speed} किमी/तास</p>
      <p className="text-xs opacity-60">अद्ययावत: {weather.info.time} (स्थानिक वेळ)</p>
    </div>}
    {tripForecast && <div className="rounded-lg border p-3 space-y-1"><p className="font-medium text-sm">प्रवासाच्या दिवशीचा अंदाज · {tripForecast.date}</p><p className="text-sm">{weatherLabel(tripForecast.code)} · {tripForecast.min}°C ते {tripForecast.max}°C</p><p className="text-xs opacity-75">पावसाची शक्यता {tripForecast.rain}%</p><p className="text-xs opacity-60">Open-Meteo · उपलब्ध १६-दिवसीय अंदाज</p></div>}
    {(liveSummary || liveFindings.length > 0) && <div className="rounded-lg border p-3 space-y-2">
      <h3 className="font-medium text-sm">ताजे प्रवास शोध</h3>
      {liveSummary && <p className="text-sm whitespace-pre-wrap">{liveSummary}</p>}
      {researchUpdatedAt && <p className="text-xs opacity-60">शोध वेळ: {researchUpdatedAt}</p>}
      {liveFindings.map((item, i) => <article key={item.url + i} className="border-t pt-2 space-y-1">
        <a href={item.url} target="_blank" rel="noreferrer" className="text-sm text-cyan-500 underline">{item.title || item.url}</a>
        <p className="text-xs opacity-75">{item.summary}</p>
      </article>)}
      <p className="text-xs opacity-70">वेबवरील वेळापत्रक / प्रकाशित किंमत ही हमखास सीट किंवा खोली उपलब्धता नाही. अंतिम उपलब्धता व बुकिंग संबंधित अधिकृत सेवा पृष्ठावर तपासा.</p>
    </div>}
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
        <button type="button" onClick={() => void navigate(t.destination, t.mode, t.origin, t.stops || [])} className="mt-2 rounded-lg border border-cyan-400/50 px-3 py-1.5 text-xs">या ठिकाणी Navigation सुरू करा</button>
        {t.checklist?.length > 0 && <div className="text-xs space-y-1"><p className="font-medium">सामानाची यादी</p>{t.checklist.map((item, i) => <p key={`${t.id}-${i}`}>☐ {item}</p>)}</div>}
      </article>)}
      {trips.length === 0 && <p className="text-xs opacity-60">अजून प्रवास जतन केलेला नाही.</p>}
    </div>
    <p className="text-xs opacity-60">हवामान: Open-Meteo. रस्त्याचा अंदाज: OpenStreetMap / OSRM. बस / रेल्वे / विमान / हॉटेलसाठी Tavily वेब शोध. Live traffic व प्रत्यक्ष बुकिंग उपलब्धता स्वतंत्र अधिकृत सेवा ठरवते.</p>
  </section>;
}
