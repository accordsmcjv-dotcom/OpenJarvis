import { useMemo, useState } from "react";
import { Delete, RotateCcw } from "lucide-react";

type Token = { type: "number" | "name" | "op" | "paren" | "comma"; value: string };
function tokenize(input: string): Token[] {
  const out: Token[] = [];
  const re = /\s*(?:(\d+(?:\.\d*)?|\.\d+)(?:([eE][+-]?\d+))?|([A-Za-z]+)|(\+|\-|\*|\/|\^|%|!|\(|\))|(,))/gy;
  let pos = 0;
  while (pos < input.length) {
    re.lastIndex = pos;
    const m = re.exec(input);
    if (!m) throw new Error("अवैध गणिती चिन्ह.");
    pos = re.lastIndex;
    if (m[1]) out.push({type:"number",value:m[1]+(m[2]||"")});
    else if (m[3]) out.push({type:"name",value:m[3].toLowerCase()});
    else if (m[4] === "(" || m[4] === ")") out.push({type:"paren",value:m[4]});
    else if (m[4]) out.push({type:"op",value:m[4]});
    else if (m[5]) out.push({type:"comma",value:","});
  }
  return out;
}
function calculate(source: string, degrees: boolean): number {
  const tokens=tokenize(source); let i=0;
  const peek=()=>tokens[i]; const take=()=>tokens[i++];
  const factorial=(n:number)=>{if(n<0||n>170||!Number.isInteger(n))throw new Error("Factorial साठी 0 ते 170 मधील पूर्णांक द्या.");let v=1;for(let k=2;k<=n;k++)v*=k;return v;};
  const primary=():number=>{
    const t=take(); if(!t)throw new Error("अपूर्ण गणित.");
    if(t.type==="number")return Number(t.value);
    if(t.type==="op"&&(t.value==="+"||t.value==="-")){const v=primary();return t.value==="-"?-v:v;}
    if(t.type==="paren"&&t.value==="("){const v=expr();if(take()?.value!==")")throw new Error(") कंस राहिला आहे.");return v;}
    if(t.type==="name"){
      if(t.value==="pi")return Math.PI;if(t.value==="e")return Math.E;
      if(peek()?.value!=="(")throw new Error("अज्ञात स्थिरांक: "+t.value);
      take();const a=expr();if(take()?.value!==")")throw new Error(") कंस राहिला आहे.");
      const angle=degrees?a*Math.PI/180:a;
      const f:Record<string,(x:number)=>number>={sin:x=>Math.sin(angle),cos:x=>Math.cos(angle),tan:x=>Math.tan(angle),asin:x=>Math.asin(x)*(degrees?180/Math.PI:1),acos:x=>Math.acos(x)*(degrees?180/Math.PI:1),atan:x=>Math.atan(x)*(degrees?180/Math.PI:1),sqrt:Math.sqrt,abs:Math.abs,log:Math.log10,ln:Math.log,log2:Math.log2,exp:Math.exp,floor:Math.floor,ceil:Math.ceil,round:Math.round};
      if(!f[t.value])throw new Error("हे function उपलब्ध नाही: "+t.value);
      return f[t.value](a);
    }
    throw new Error("गणिती मांडणी तपासा.");
  };
  const postfix=()=>{let v=primary();while(peek()?.value==="!"||peek()?.value==="%"){const op=take()!.value;v=op==="!"?factorial(v):v/100;}return v;};
  const power=()=>{let v=postfix();if(peek()?.value==="^"){take();v=Math.pow(v,unary());}return v;};
  const unary=():number=>{if(peek()?.value==="+"){take();return unary();}if(peek()?.value==="-"){take();return -unary();}return power();};
  const term=()=>{let v=unary();while(peek()?.value==="*"||peek()?.value==="/"){const op=take()!.value;const b=unary();v=op==="*"?v*b:v/b;}return v;};
  const expr=()=>{let v=term();while(peek()?.value==="+"||peek()?.value==="-"){const op=take()!.value;const b=term();v=op==="+"?v+b:v-b;}return v;};
  if(!tokens.length)throw new Error("आधी गणित लिहा.");const result=expr();if(i!==tokens.length)throw new Error("गणिती मांडणी तपासा.");
  if(!Number.isFinite(result))throw new Error("या गणिताचे उत्तर काढता येत नाही.");return result;
}
const keys=["7","8","9","÷","4","5","6","×","1","2","3","−","(", "0", ".", "+"," )","%","^","="];
export function SmartCalculatorPage(){
 const [expression,setExpression]=useState("");const [answer,setAnswer]=useState("");const [error,setError]=useState("");const [degrees,setDegrees]=useState(true);const [history,setHistory]=useState<Array<{q:string,a:string}>>([]);
 const formatted=useMemo(()=>answer?Number(answer).toLocaleString("en-IN",{maximumFractionDigits:12}):"0",[answer]);
 const insert=(v:string)=>{if(v==="="){solve();return;}setExpression(s=>s+({"÷":"/","×":"*","−":"-"}[v]||v));setError("");};
 const solve=()=>{try{const n=calculate(expression,degrees);const a=String(Number(n.toPrecision(12)));setAnswer(a);setHistory(h=>[{q:expression,a},...h].slice(0,12));setError("");}catch(e){setError(e instanceof Error?e.message:"हिशोब करता आला नाही.");}};
 const clear=()=>{setExpression("");setAnswer("");setError("");};
 return <div className="flex-1 min-h-0 overflow-y-auto p-3 sm:p-6"><div className="mx-auto max-w-2xl space-y-4">
  <header><p className="text-xs tracking-[.25em] opacity-60">SHIVAM · SMART TOOLS</p><h1 className="text-2xl font-bold">Smart Calculator</h1><p className="text-sm opacity-65">साधे आणि वैज्ञानिक गणित एका ठिकाणी.</p></header>
  <section className="hud-panel rounded-2xl border p-4 space-y-3">
   <div className="flex justify-between items-center"><span className="text-xs opacity-60">CALCULATION</span><button className="rounded-lg border px-3 py-1 text-xs" onClick={()=>setDegrees(v=>!v)}>{degrees?"DEG":"RAD"}</button></div>
   <input aria-label="गणित" value={expression} onChange={e=>setExpression(e.target.value)} onKeyDown={e=>{if(e.key==="Enter")solve();if(e.key==="Escape")clear();}} placeholder="उदा. (25 + 5) × 2" className="w-full bg-transparent text-right text-2xl outline-none py-3" />
   <div className="min-h-12 text-right"><p className="text-xs opacity-60">उत्तर</p><p className="text-3xl font-semibold break-all">{formatted}</p></div>
   {error&&<p role="alert" className="text-sm text-red-400">{error}</p>}
   <div className="grid grid-cols-4 gap-2">
    {["sin(","cos(","tan(","sqrt(","log(","ln(","π","e","7","8","9","÷","4","5","6","×","1","2","3","−","(", "0", ".", "+",")","%","^","!"].map((k,idx)=><button key={idx} onClick={()=>insert(k==="π"?"pi":k)} className="rounded-xl border p-3 text-base active:scale-95 hover:bg-white/10">{k}</button>)}
    <button onClick={()=>setExpression(s=>s.slice(0,-1))} aria-label="एक अक्षर पुसा" className="rounded-xl border p-3"><Delete className="mx-auto" size={18}/></button>
    <button onClick={clear} className="rounded-xl border p-3">AC</button>
    <button onClick={solve} className="col-span-2 rounded-xl border p-3 font-semibold" style={{background:"var(--color-accent-subtle)"}}>= उत्तर</button>
   </div>
   <p className="text-[11px] opacity-55">उपलब्ध: + − × ÷, टक्केवारी, घात, वर्गमूळ, factorial, sin/cos/tan, log, ln. DEG/RAD बदलता येईल.</p>
  </section>
  <section className="hud-panel rounded-2xl border p-4"><div className="flex items-center justify-between mb-3"><h2 className="font-semibold">अलीकडील हिशोब</h2><button onClick={()=>setHistory([])} className="text-xs opacity-60 flex items-center gap-1"><RotateCcw size={13}/> पुसा</button></div>
   {history.length?history.map((h,i)=><button key={i} onClick={()=>{setExpression(h.q);setAnswer(h.a);setError("");}} className="w-full flex justify-between gap-3 border-t py-2 text-sm text-left"><span className="opacity-70">{h.q}</span><b>{h.a}</b></button>):<p className="text-sm opacity-55">अजून हिशोब केलेला नाही.</p>}
  </section>
 </div></div>;
}
