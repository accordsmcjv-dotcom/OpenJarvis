import { useCallback, useEffect, useState } from 'react';
import { Capacitor, registerPlugin } from '@capacitor/core';
interface WatchmanPlugin { startWatchman(): Promise<{started:boolean}>; stopWatchman(): Promise<{stopping:boolean}>; getWatchmanStatus(): Promise<{enabled:boolean}>; }
const Watchman=registerPlugin<WatchmanPlugin>('ShivamDeviceActions');
export default function SmartWatchmanPanel(){
 const [enabled,setEnabled]=useState(false),[busy,setBusy]=useState(false),[error,setError]=useState('');
 const refresh=useCallback(async()=>{try{setEnabled((await Watchman.getWatchmanStatus()).enabled===true);setError('');}catch(e){setError(e instanceof Error?e.message:'Watchman स्थिती मिळाली नाही.');}},[]);
 useEffect(()=>{if(Capacitor.isNativePlatform())void refresh();},[refresh]);
 const toggle=async()=>{setBusy(true);setError('');try{if(enabled)await Watchman.stopWatchman();else await Watchman.startWatchman();await refresh();}catch(e){setError(e instanceof Error?e.message:'Watchman बदलता आला नाही.');}finally{setBusy(false);}};
 if(!Capacitor.isNativePlatform())return null;
 return <section className="rounded-xl border p-4" style={{borderColor:'var(--color-border)',background:'var(--color-surface)'}}><h2 className="text-sm font-semibold" style={{color:'var(--color-text)'}}>SHIVAM Smart Watchman</h2><p className="text-xs mt-1" style={{color:'var(--color-text-secondary)'}}>{enabled?'स्थानिक फोन निरीक्षण सुरू आहे.':'बॅटरी, तापमान, स्टोरेज आणि नेटवर्क निरीक्षण बंद आहे.'}</p><div className="flex gap-2 mt-3"><button type="button" onClick={()=>void refresh()} disabled={busy} className="px-3 py-2 rounded-lg text-xs" style={{background:'var(--color-bg-tertiary)',color:'var(--color-text)'}}>तपासा</button><button type="button" onClick={()=>void toggle()} disabled={busy} className="px-4 py-2 rounded-lg text-xs font-semibold disabled:opacity-50" style={{background:enabled?'var(--color-bg-tertiary)':'var(--color-accent)',color:enabled?'var(--color-text)':'white'}}>{busy?'कृपया थांबा…':enabled?'निरीक्षण बंद करा':'निरीक्षण सुरू करा'}</button></div>{error&&<p role="alert" className="text-xs mt-2" style={{color:'var(--color-danger)'}}>{error}</p>}<p className="text-[10px] mt-2" style={{color:'var(--color-text-tertiary)'}}>निरीक्षण वापरकर्त्याने सुरू केल्यावरच चालते. पुनःप्रारंभावेळी पुनर्संचयित करणे Android निर्बंधांवर अवलंबून असते.</p></section>;
}
