import { useMemo, useState } from "react";
import { ExternalLink, Search, Landmark, ShieldCheck, Loader2 } from "lucide-react";
import { searchGovernmentSchemes, type GovernmentSchemeSearch } from "../lib/api";

const schemes = [
  ["myScheme – सरकारी योजना शोध","केंद्र व राज्य सरकारच्या योजनांचा शोध.","https://www.myscheme.gov.in/","सर्व योजना"],
  ["MahaDBT – महाराष्ट्र","महाराष्ट्रातील शिष्यवृत्ती व विविध लाभ योजना.","https://mahadbt.maharashtra.gov.in/","शिक्षण"],
  ["PM-KISAN","पात्र शेतकरी कुटुंबांसाठी उत्पन्न सहाय्य.","https://pmkisan.gov.in/","शेतकरी"],
  ["MahaDBT Farmer","महाराष्ट्रातील कृषी अनुदान योजना.","https://mahadbt.maharashtra.gov.in/Farmer/","शेतकरी"],
  ["National Scholarship Portal","केंद्र सरकारच्या शिष्यवृत्ती योजना.","https://scholarships.gov.in/","शिक्षण"],
  ["PMAY Urban","शहरी घरकुल योजनेची माहिती.","https://pmay-urban.gov.in/","घरकुल"],
  ["PMAY Gramin","ग्रामीण घरकुल योजनेची माहिती.","https://pmayg.nic.in/","घरकुल"],
  ["Ayushman Bharat PM-JAY","आरोग्य संरक्षण व रुग्णालयांची माहिती.","https://pmjay.gov.in/","आरोग्य"],
  ["e-Shram","असंघटित कामगारांसाठी नोंदणी.","https://eshram.gov.in/","कामगार"],
  ["National Career Service","नोकरी व रोजगार सेवा.","https://www.ncs.gov.in/","रोजगार"],
  ["Stand-Up India","उद्योजकांसाठी बँक कर्ज योजना.","https://www.standupmitra.in/","व्यवसाय"],
  ["NSAP","वृद्ध, विधवा व दिव्यांगांसाठी सामाजिक सहाय्य.","https://nsap.nic.in/","पेन्शन"],
];
const isOfficial = (url: string) => {
  try {
    const host = new URL(url).hostname.toLowerCase();
    return host.endsWith(".gov.in") || host.endsWith(".nic.in") || host === "myscheme.gov.in";
  } catch { return false; }
};

export function GovernmentSchemesPage() {
  const [query,setQuery] = useState("");
  const [liveQuery,setLiveQuery] = useState("");
  const [result,setResult] = useState<GovernmentSchemeSearch|null>(null);
  const [loading,setLoading] = useState(false);
  const [error,setError] = useState("");
  const filtered = useMemo(() => schemes.filter(x => x.join(" ").toLowerCase().includes(query.trim().toLowerCase())),[query]);

  const searchLive = async () => {
    if (!liveQuery.trim()) { setError("योजनेबद्दल प्रश्न लिहा."); return; }
    setLoading(true); setError(""); setResult(null);
    try { setResult(await searchGovernmentSchemes(liveQuery.trim())); }
    catch(e) { setError(e instanceof Error ? e.message : "शोध करता आला नाही."); }
    finally { setLoading(false); }
  };

  return <div className="h-full min-h-0 overflow-y-auto p-4 md:p-6 flex flex-col gap-5" style={{color:"var(--color-text)"}}>
    <header className="flex items-center gap-3"><Landmark size={27} style={{color:"var(--color-accent)"}}/><div><h1 className="text-xl font-semibold">Government Schemes Assistant</h1><p className="text-xs">केंद्र सरकार आणि महाराष्ट्र शासनाच्या योजना</p></div></header>
    <section className="rounded-xl p-4 flex flex-col gap-3" style={{background:"var(--color-bg-secondary)",border:"1px solid var(--color-border)"}}>
      <div className="flex items-center gap-2 font-medium"><Search size={17}/> योजनेबद्दल प्रश्न विचारा</div>
      <textarea value={liveQuery} onChange={e=>setLiveQuery(e.target.value)} rows={3} maxLength={500} placeholder="उदा. महाराष्ट्रातील शेतकऱ्यांसाठी ठिबक सिंचन अनुदानाची पात्रता, कागदपत्रे आणि अर्ज प्रक्रिया काय आहे?" className="w-full rounded-lg px-3 py-2 text-sm bg-transparent border resize-y" style={{borderColor:"var(--color-border)"}}/>
      <div className="flex justify-end"><button onClick={()=>void searchLive()} disabled={loading} className="rounded-lg px-4 py-2 text-sm flex items-center gap-2" style={{background:"var(--color-accent)",color:"var(--color-on-accent)",opacity:loading?0.6:1}}>{loading?<Loader2 size={15} className="animate-spin"/>:<Search size={15}/>} {loading?"शोध सुरू आहे...":"योजना शोधा"}</button></div>
      {error && <p role="alert" className="text-sm" style={{color:"var(--color-error)"}}>{error}</p>}
      {result && <div className="flex flex-col gap-3 border-t pt-3" style={{borderColor:"var(--color-border)"}}>
        <h2 className="font-semibold text-sm">शोधाचा निकाल</h2>
        {result.answer && <p className="text-sm whitespace-pre-wrap">{result.answer}</p>}
        {result.sources.map((source,i)=><article key={source.url+i} className="rounded-lg p-3 flex flex-col gap-1" style={{background:"var(--color-bg-tertiary)"}}>
          <div className="flex justify-between gap-2"><p className="text-sm font-medium">{source.title||"स्रोत"}</p><span className="text-[10px]">{isOfficial(source.url)?"सरकारी डोमेन":"पडताळणी आवश्यक"}</span></div>
          <p className="text-xs whitespace-pre-wrap">{source.content}</p>
          <a href={source.url} target="_blank" rel="noopener noreferrer" className="text-xs inline-flex items-center gap-1" style={{color:"var(--color-accent)"}}>मूळ स्रोत उघडा <ExternalLink size={12}/></a>
        </article>)}
        <p className="text-xs">{result.notice}</p>
      </div>}
    </section>
    <section className="rounded-xl p-4 flex flex-col gap-2" style={{background:"var(--color-bg-secondary)",border:"1px solid var(--color-border)"}}>
      <div className="flex items-center gap-2 font-medium"><ShieldCheck size={17}/> अधिकृत माहिती तपासा</div>
      <p className="text-sm">शोधातील प्रत्येक निकाल सरकारी असेलच असे नाही. पात्रता, लाभ, कागदपत्रे, अंतिम तारीख आणि अर्जाची स्थिती अधिकृत पोर्टलवरून पडताळा.</p>
      <a href="https://www.myscheme.gov.in/" target="_blank" rel="noreferrer" className="text-sm" style={{color:"var(--color-accent)"}}>myScheme वर सर्व योजना शोधा <ExternalLink size={14}/></a>
    </section>
    <div className="relative"><Search size={17} className="absolute left-3 top-1/2 -translate-y-1/2"/><input value={query} onChange={e=>setQuery(e.target.value)} placeholder="योजनेचे नाव किंवा विषय शोधा..." className="w-full rounded-lg pl-10 pr-3 py-3 text-sm bg-transparent border" style={{borderColor:"var(--color-border)"}}/></div>
    <section className="grid grid-cols-1 md:grid-cols-2 gap-3">
      {filtered.map(x=><article key={x[2]} className="rounded-xl p-4 flex flex-col gap-2" style={{background:"var(--color-bg-secondary)",border:"1px solid var(--color-border)"}}>
        <h2 className="font-semibold text-sm">{x[0]}</h2><p className="text-xs">{x[1]}</p>
        <a href={x[2]} target="_blank" rel="noreferrer" className="text-xs inline-flex items-center gap-2" style={{color:"var(--color-accent)"}}>अधिकृत वेबसाइट उघडा <ExternalLink size={13}/></a>
      </article>)}
      {filtered.length===0 && <p className="text-sm">या शोधासाठी योजना सापडली नाही.</p>}
    </section>
  </div>;
}
