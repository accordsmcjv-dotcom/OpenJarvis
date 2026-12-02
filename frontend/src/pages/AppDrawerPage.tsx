import { useCallback, useEffect, useMemo, useState } from "react";
import { Capacitor, registerPlugin } from "@capacitor/core";
import { AppGrid, Search, RefreshCw, Smartphone, AlertCircle, ArrowUpRight } from "lucide-react";

type DeviceApp = { name: string; packageName: string };
interface AppDrawerApi {
  getApps(): Promise<{ apps: DeviceApp[] }>;
  launchApp(options: { packageName: string }): Promise<void>;
}
const NativeAppDrawer = registerPlugin<AppDrawerApi>("ShivamAppDrawer");

export function AppDrawerPage() {
  const [apps, setApps] = useState<DeviceApp[]>([]);
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [opening, setOpening] = useState("");
  const load = useCallback(async () => {
    setLoading(true); setError("");
    try {
      if (!Capacitor.isNativePlatform()) throw new Error("फोनवरील अॅप्सची यादी पाहण्यासाठी SHIVAM Android अॅप उघडा.");
      const result = await NativeAppDrawer.getApps();
      setApps(Array.isArray(result.apps) ? result.apps.sort((a,b) => a.name.localeCompare(b.name, "mr")) : []);
    } catch (e) { setError(e instanceof Error ? e.message : "अॅप्सची यादी मिळाली नाही."); }
    finally { setLoading(false); }
  }, []);
  useEffect(() => { void load(); }, [load]);
  const filtered = useMemo(() => apps.filter(a => (a.name + " " + a.packageName).toLocaleLowerCase().includes(query.trim().toLocaleLowerCase())), [apps, query]);
  const launch = async (app: DeviceApp) => {
    setOpening(app.packageName); setError("");
    try { await NativeAppDrawer.launchApp({ packageName: app.packageName }); }
    catch (e) { setError(e instanceof Error ? e.message : app.name + " उघडता आले नाही."); }
    finally { setOpening(""); }
  };
  return <div className="h-full min-h-0 overflow-y-auto p-4 md:p-6 flex flex-col gap-5" style={{color:"var(--color-text)"}}>
    <header className="flex items-center justify-between gap-3 flex-wrap">
      <div className="flex items-center gap-3"><AppGrid size={26} style={{color:"var(--color-accent)"}}/><div><h1 className="text-xl font-semibold">Smart App Drawer</h1><p className="text-xs" style={{color:"var(--color-text-secondary)"}}>फोनवरील स्थापित अॅप्स शोधा आणि थेट उघडा.</p></div></div>
      <button onClick={() => void load()} disabled={loading} className="flex items-center gap-2 rounded-lg px-3 py-2 text-sm" style={{background:"var(--color-bg-secondary)",border:"1px solid var(--color-border)"}}><RefreshCw size={15} className={loading?"animate-spin":""}/> पुन्हा लोड</button>
    </header>
    <div className="relative"><Search size={17} className="absolute left-3 top-1/2 -translate-y-1/2" style={{color:"var(--color-text-tertiary)"}}/><input value={query} onChange={e=>setQuery(e.target.value)} placeholder="अॅपचे नाव शोधा..." className="w-full rounded-xl pl-10 pr-3 py-3 text-sm bg-transparent border" style={{borderColor:"var(--color-border)"}}/></div>
    {error && <p role="alert" className="rounded-lg p-3 text-sm flex items-center gap-2" style={{background:"var(--color-bg-secondary)",color:"var(--color-error)"}}><AlertCircle size={17}/>{error}</p>}
    <div className="flex items-center justify-between text-xs" style={{color:"var(--color-text-secondary)"}}><span>उपलब्ध अॅप्स</span><span>{loading?"लोड होत आहेत...":filtered.length+" अॅप्स"}</span></div>
    {!loading && !error && filtered.length===0 && <p className="rounded-xl p-5 text-sm text-center" style={{background:"var(--color-bg-secondary)"}}>या नावाचे अॅप सापडले नाही.</p>}
    <section className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-3">
      {filtered.map(app=><button key={app.packageName} onClick={()=>void launch(app)} disabled={!!opening} className="min-w-0 rounded-xl p-4 flex flex-col items-center gap-2 text-center border transition-colors" style={{background:"var(--color-bg-secondary)",borderColor:"var(--color-border)",opacity:opening && opening!==app.packageName?0.55:1}}>
        <span className="w-12 h-12 rounded-2xl flex items-center justify-center" style={{background:"var(--color-bg-tertiary)",color:"var(--color-accent)"}}><Smartphone size={24}/></span>
        <span className="text-sm font-medium break-words">{app.name}</span>
        <span className="text-[10px] break-all" style={{color:"var(--color-text-tertiary)"}}>{app.packageName}</span>
        <span className="text-[11px] flex items-center gap-1" style={{color:"var(--color-accent)"}}>{opening===app.packageName?"उघडत आहे...":<>उघडा <ArrowUpRight size={12}/></>}</span>
      </button>)}
    </section>
    <p className="text-[11px]" style={{color:"var(--color-text-tertiary)"}}>Android च्या परवानगी-नियमांनुसार Launcher मध्ये दिसणारी अॅप्सच येथे दाखवली जातात. SHIVAM स्वतःला वगळून इतर अॅप्स उघडतो.</p>
  </div>;
}
