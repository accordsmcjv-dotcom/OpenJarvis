import {useCallback,useEffect,useState} from "react";
import {fetchShivamFileManager} from "../../lib/api";

type FileItem={name:string;category:string;size:number;modified:string};
export function SmartFileManager(){
  const [items,setItems]=useState<FileItem[]>([]);
  const [query,setQuery]=useState("");
  const [type,setType]=useState("all");
  const [status,setStatus]=useState("");
  const [busy,setBusy]=useState(false);
  const refresh=useCallback(async()=>{
    setBusy(true);
    try{
      const data=await fetchShivamFileManager(query,type);
      setItems(data.items||[]);
      setStatus(data.message||"फाइल माहिती उपलब्ध.");
    }catch(e:any){setStatus(e.message||"फाइल माहिती मिळाली नाही.");}
    finally{setBusy(false);}
  },[query,type]);
  useEffect(()=>{void refresh();},[refresh]);
  const size=(n:number)=>n<1024?`${n} B`:n<1048576?`${(n/1024).toFixed(1)} KB`:`${(n/1048576).toFixed(2)} MB`;
  return <section className="hud-panel rounded-xl p-4 space-y-3">
    <div className="flex flex-wrap items-center justify-between gap-2">
      <div><h2 className="text-lg font-semibold">33. Intelligent File Manager</h2>
      <p className="text-xs opacity-70">फाइल शोधा आणि माहिती पाहा. हा विभाग Read-only आहे.</p></div>
      <span className="text-xs rounded-lg border px-2 py-1">🔒 सुरक्षित</span>
    </div>
    <input value={query} onChange={e=>setQuery(e.target.value)} placeholder="फाइलच्या नावाने शोधा..." className="w-full rounded-lg border bg-transparent p-2 text-sm"/>
    <div className="flex flex-wrap gap-2">
      <select value={type} onChange={e=>setType(e.target.value)} className="flex-1 rounded-lg border bg-transparent p-2 text-sm">
        <option value="all">सर्व फाइल्स</option>
        <option value="documents">कागदपत्रे</option>
        <option value="backups">बॅकअप</option>
        <option value="data">वैयक्तिक डेटा</option>
      </select>
      <button type="button" onClick={()=>void refresh()} disabled={busy} className="rounded-lg border px-3 py-2 text-sm">{busy?"शोधत आहे...":"Refresh"}</button>
    </div>
    <p className="text-xs opacity-70">एकूण फाइल्स: {items.length}</p>
    <div className="max-h-80 overflow-auto space-y-2">
      {items.map((f,i)=><article key={`${f.category}-${f.name}-${i}`} className="rounded-lg border p-3">
        <p className="text-sm font-medium break-all">{f.name}</p>
        <div className="mt-1 flex flex-wrap justify-between gap-2 text-xs opacity-70">
          <span>{f.category}</span><span>{size(f.size)}</span>
        </div>
        <p className="mt-1 text-xs opacity-60">{new Date(f.modified).toLocaleString("mr-IN")}</p>
      </article>)}
      {!busy&&items.length===0&&<p className="text-sm opacity-70">या शोधात फाइल सापडली नाही.</p>}
    </div>
    {status&&<p className="text-xs opacity-70">{status}</p>}
    <p className="text-xs opacity-60">फाइल उघडणे, हलवणे किंवा हटवणे येथे उपलब्ध नाही. कोणतीही फाइल बदलली जात नाही.</p>
  </section>;
}
