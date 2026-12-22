import {useCallback,useEffect,useState} from "react";
import {fetchShivamFileManager,manageShivamFile,type ShivamFileManagerItem} from "../../lib/api";

export function SmartFileManager(){
  const [items,setItems]=useState<ShivamFileManagerItem[]>([]);
  const [query,setQuery]=useState("");
  const [type,setType]=useState("all");
  const [destinationPath,setDestinationPath]=useState("");
  const [destinationCategory,setDestinationCategory]=useState<"documents"|"backups">("documents");
  const [status,setStatus]=useState("");
  const [busy,setBusy]=useState(false);
  const refresh=useCallback(async()=>{
    setBusy(true);
    try{
      const data=await fetchShivamFileManager(query,type);
      setItems(data.items||[]);
      setStatus(data.message||"फाइल माहिती उपलब्ध.");
    }catch(e:unknown){setStatus(e instanceof Error?e.message:"फाइल माहिती मिळाली नाही.");}
    finally{setBusy(false);}
  },[query,type]);
  useEffect(()=>{void refresh();},[refresh]);
  const size=(n:number)=>n<1024?`${n} B`:n<1048576?`${(n/1024).toFixed(1)} KB`:`${(n/1048576).toFixed(2)} MB`;
  const run=async(input:Parameters<typeof manageShivamFile>[0])=>{
    if(busy)return;
    setBusy(true);
    try{const result=await manageShivamFile(input);setStatus(result.message);await refresh();}
    catch(e:unknown){setStatus(e instanceof Error?e.message:"कृती पूर्ण झाली नाही.");}
    finally{setBusy(false);}
  };
  const createFolder=()=>{
    if(type!=="documents"&&type!=="backups"){setStatus("आधी कागदपत्रे किंवा बॅकअप निवडा.");return;}
    const name=window.prompt("नवीन फोल्डरचे नाव");
    if(!name?.trim())return;
    if(!window.confirm(`“${name.trim()}” फोल्डर तयार करायचा आहे का?`))return;
    void run({action:"create_folder",category:type, name:name.trim(),parent_path:"",confirm:true});
  };
  const manageFile=(item:ShivamFileManagerItem,action:"rename"|"copy"|"move"|"delete")=>{
    if(item.category==="वैयक्तिक डेटा"||(item.is_dir&&action==="copy"))return;
    const category=item.category==="बॅकअप"?"backups":"documents";
    if(action==="delete"){
      if(!window.confirm(`“${item.name}” कायमची हटवायची आहे का? ही कृती परत करता येणार नाही.`))return;
      void run({action,category,path:item.path,confirm:true});return;
    }
    if(action==="rename"){
      const name=window.prompt("नवीन फाइल नाव",item.name);
      if(!name?.trim()||name.trim()===item.name)return;
      if(!window.confirm(`“${item.name}” चे नाव “${name.trim()}” करायचे का?`))return;
      void run({action,category,path:item.path,new_name:name.trim(),confirm:true});return;
    }
    const folder=window.prompt("गंतव्य फोल्डरचा मार्ग (मुख्य फोल्डरसाठी रिकामे ठेवा)",destinationPath);
    if(folder===null)return;
    const newName=action==="copy"?window.prompt("प्रतिचे नाव",item.name):item.name;
    if(!newName?.trim())return;
    if(!window.confirm(action==="copy"?"या फाइलची प्रत तयार करायची का?":"ही फाइल निवडलेल्या फोल्डरमध्ये हलवायची का?"))return;
    void run({action,category,path:item.path,destination_path:folder.trim(),destination_category:destinationCategory,new_name:newName.trim(),confirm:true});
  };
  return <section className="hud-panel rounded-xl p-4 space-y-3">
    <div className="flex flex-wrap items-center justify-between gap-2">
      <div><h2 className="text-lg font-semibold">44. Intelligent File Manager</h2>
      <p className="text-xs opacity-70">कागदपत्रे आणि बॅकअप व्यवस्थापन. वैयक्तिक डेटा फक्त वाचता येतो.</p></div>
      <span className="text-xs rounded-lg border px-2 py-1">🔒 सुरक्षित</span>
    </div>
    <input value={query} onChange={e=>setQuery(e.target.value)} placeholder="फाइल किंवा फोल्डर शोधा..." className="w-full rounded-lg border bg-transparent p-2 text-sm"/>
    <div className="flex flex-wrap gap-2">
      <select value={type} onChange={e=>setType(e.target.value)} className="flex-1 rounded-lg border bg-transparent p-2 text-sm">
        <option value="all">सर्व फाइल्स</option><option value="documents">कागदपत्रे</option>
        <option value="backups">बॅकअप</option><option value="data">वैयक्तिक डेटा (फक्त वाचन)</option>
      </select>
      <button type="button" onClick={()=>void refresh()} disabled={busy} className="rounded-lg border px-3 py-2 text-sm">{busy?"थांबा...":"Refresh"}</button>
      <button type="button" onClick={createFolder} disabled={busy||!(type==="documents"||type==="backups")} className="rounded-lg border px-3 py-2 text-sm">+ फोल्डर</button>
    </div>
    <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
      <label className="text-xs opacity-80">कॉपी / हलवण्याचा गंतव्य फोल्डर
        <input value={destinationPath} onChange={e=>setDestinationPath(e.target.value)} placeholder="मुख्य फोल्डर: रिकामे" className="mt-1 w-full rounded-lg border bg-transparent p-2 text-sm"/>
      </label>
      <label className="text-xs opacity-80">गंतव्य प्रकार
        <select value={destinationCategory} onChange={e=>setDestinationCategory(e.target.value as "documents"|"backups")} className="mt-1 w-full rounded-lg border bg-transparent p-2 text-sm">
          <option value="documents">कागदपत्रे</option><option value="backups">बॅकअप</option>
        </select>
      </label>
    </div>
    <p className="text-xs opacity-70">एकूण: {items.length} नोंदी</p>
    <div className="max-h-96 overflow-auto space-y-2">
      {items.map((f,i)=><article key={`${f.category}-${f.path}-${i}`} className="rounded-lg border p-3">
        <p className="text-sm font-medium break-all">{f.is_dir?"📁":"📄"} {f.name}</p>
        <p className="mt-1 text-xs opacity-60 break-all">{f.path}</p>
        <div className="mt-1 flex flex-wrap justify-between gap-2 text-xs opacity-70"><span>{f.category}</span><span>{f.is_dir?"फोल्डर":size(f.size)}</span></div>
        <p className="mt-1 text-xs opacity-60">{new Date(f.modified).toLocaleString("mr-IN")}</p>
        {f.category!=="वैयक्तिक डेटा"&&<div className="mt-2 flex flex-wrap gap-2">
          <button type="button" disabled={busy} onClick={()=>manageFile(f,"rename")} className="rounded border px-2 py-1 text-xs">नाव बदला</button>
          {!f.is_dir&&<button type="button" disabled={busy} onClick={()=>manageFile(f,"copy")} className="rounded border px-2 py-1 text-xs">प्रत करा</button>}
          <button type="button" disabled={busy} onClick={()=>manageFile(f,"move")} className="rounded border px-2 py-1 text-xs">हलवा</button>
          <button type="button" disabled={busy} onClick={()=>manageFile(f,"delete")} className="rounded border px-2 py-1 text-xs text-red-500">{f.is_dir?"रिकामा फोल्डर हटवा":"हटवा"}</button>
        </div>}
      </article>)}
      {!busy&&items.length===0&&<p className="text-sm opacity-70">या शोधात फाइल सापडली नाही.</p>}
    </div>
    {status&&<p role="status" className="text-xs opacity-70">{status}</p>}
    <p className="text-xs opacity-60">सुरक्षेसाठी फक्त SHIVAM कागदपत्रे व बॅकअपमध्ये बदल होतात. वैयक्तिक डेटा बदलता किंवा हटवता येत नाही. प्रत्येक बदलापूर्वी पुष्टी विचारली जाते; आधीची फाइल overwrite होत नाही.</p>
  </section>;
}
