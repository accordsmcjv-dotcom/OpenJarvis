import { useMemo, useState } from 'react';
import { ExternalLink, Search, ShieldCheck, AlertCircle, Loader2, Landmark } from 'lucide-react';
import { apiFetch } from '../lib/api';

type SchemeLink = { name: string; detail: string; url: string; tags: string };
type SchemeSource = { title: string; url: string; snippet: string; is_official: boolean };
type SearchResult = { query: string; answer: string; sources: SchemeSource[]; notice: string };

const SCHEMES: SchemeLink[] = [
  { name: 'माझी योजना (myScheme)', detail: 'केंद्र व राज्य सरकारच्या योजनांची माहिती आणि पात्रता शोधा.', url: 'https://www.myscheme.gov.in/', tags: 'केंद्र राज्य पात्रता myscheme' },
  { name: 'महाडीबीटी', detail: 'महाराष्ट्रातील शिष्यवृत्ती व विविध लाभांच्या योजना.', url: 'https://mahadbt.maharashtra.gov.in/', tags: 'महाराष्ट्र शिष्यवृत्ती महाडीबीटी' },
  { name: 'PM-KISAN', detail: 'पात्र शेतकरी कुटुंबांसाठी केंद्र सरकारची आर्थिक मदत.', url: 'https://pmkisan.gov.in/', tags: 'शेतकरी किसान pm kisan' },
  { name: 'MahaDBT Farmer', detail: 'शेती व कृषी यांत्रिकीकरणाशी संबंधित अर्ज.', url: 'https://mahadbt.maharashtra.gov.in/Farmer/', tags: 'शेतकरी कृषी यंत्र शेती' },
  { name: 'National Scholarship Portal', detail: 'केंद्र सरकारच्या शिष्यवृत्ती योजनांसाठी पोर्टल.', url: 'https://scholarships.gov.in/', tags: 'विद्यार्थी शिष्यवृत्ती शिक्षण' },
  { name: 'PMAY Urban', detail: 'शहरी भागातील घरकुल योजनांची माहिती.', url: 'https://pmay-urban.gov.in/', tags: 'घरकुल घर शहरी' },
  { name: 'PMAY Gramin', detail: 'ग्रामीण भागातील घरकुल योजनांची माहिती.', url: 'https://pmayg.nic.in/', tags: 'घरकुल ग्रामीण आवास' },
  { name: 'Ayushman Bharat PM-JAY', detail: 'पात्र कुटुंबांसाठी आरोग्य संरक्षण योजना.', url: 'https://pmjay.gov.in/', tags: 'आरोग्य आयुष्मान उपचार' },
  { name: 'e-Shram', detail: 'असंघटित क्षेत्रातील कामगारांसाठी नोंदणी पोर्टल.', url: 'https://eshram.gov.in/', tags: 'कामगार ई श्रम' },
  { name: 'National Career Service', detail: 'नोकरी, कौशल्य आणि रोजगार सेवा.', url: 'https://www.ncs.gov.in/', tags: 'नोकरी रोजगार कौशल्य' },
  { name: 'Stand-Up India', detail: 'उद्योजकतेसाठी कर्ज सहाय्याची माहिती.', url: 'https://www.standupmitra.in/', tags: 'व्यवसाय उद्योग कर्ज' },
  { name: 'NSAP Pension', detail: 'राष्ट्रीय सामाजिक सहाय्य व पेन्शन योजना.', url: 'https://nsap.nic.in/', tags: 'पेन्शन वृद्ध विधवा दिव्यांग' },
];

export function GovernmentSchemesPage() {
  const [filter, setFilter] = useState('');
  const [question, setQuestion] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState<SearchResult | null>(null);
  const visibleSchemes = useMemo(() => {
    const q = filter.trim().toLocaleLowerCase();
    if (!q) return SCHEMES;
    return SCHEMES.filter((scheme) => `${scheme.name} ${scheme.detail} ${scheme.tags}`.toLocaleLowerCase().includes(q));
  }, [filter]);

  const search = async () => {
    const query = question.trim();
    if (!query || loading) return;
    setLoading(true);
    setError('');
    setResult(null);
    try {
      const response = await apiFetch('/v1/government-schemes/search', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query }),
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(data.detail || `शोध अयशस्वी (HTTP ${response.status})`);
      setResult(data as SearchResult);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'शोध करताना त्रुटी आली.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex-1 min-h-0 overflow-y-auto px-4 py-5 md:px-8">
      <div className="mx-auto max-w-5xl space-y-6">
        <header className="flex items-start gap-3">
          <div className="rounded-xl p-3" style={{ background: 'var(--color-accent-subtle)', color: 'var(--color-accent)' }}><Landmark size={24} /></div>
          <div>
            <h1 className="text-xl font-semibold" style={{ color: 'var(--color-text)' }}>सरकारी योजना सहाय्यक</h1>
            <p className="mt-1 text-sm" style={{ color: 'var(--color-text-secondary)' }}>केंद्र आणि महाराष्ट्र शासनाच्या योजनांची माहिती, पात्रता, लाभ आणि अर्ज प्रक्रिया शोधा.</p>
          </div>
        </header>

        <section className="rounded-2xl border p-4 md:p-5 space-y-3" style={{ borderColor: 'var(--color-border)', background: 'var(--color-bg-secondary)' }}>
          <label htmlFor="scheme-question" className="text-sm font-medium" style={{ color: 'var(--color-text)' }}>आपला प्रश्न लिहा</label>
          <textarea id="scheme-question" value={question} onChange={(e) => setQuestion(e.target.value.slice(0, 500))} maxLength={500} rows={3} placeholder="उदा. महाराष्ट्रातील शेतकरी अनुदानासाठी कोणत्या योजना आहेत? पात्रता आणि कागदपत्रे कोणती?" className="w-full rounded-xl border bg-transparent p-3 text-sm outline-none focus:ring-2" style={{ borderColor: 'var(--color-border)', color: 'var(--color-text)' }} />
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="text-xs" style={{ color: 'var(--color-text-tertiary)' }}>{question.length}/500</span>
            <button onClick={search} disabled={!question.trim() || loading} className="inline-flex items-center gap-2 rounded-xl px-4 py-2 text-sm font-medium disabled:opacity-50" style={{ background: 'var(--color-accent)', color: 'white' }}>
              {loading ? <Loader2 size={16} className="animate-spin" /> : <Search size={16} />} योजना शोधा
            </button>
          </div>
          {error && <div role="alert" className="flex gap-2 rounded-lg p-3 text-sm" style={{ color: 'var(--color-error)', background: 'color-mix(in srgb, var(--color-error) 8%, transparent)' }}><AlertCircle size={17} className="shrink-0" /><span>{error}</span></div>}
          {result && <div className="space-y-3 border-t pt-4" style={{ borderColor: 'var(--color-border)' }}>
            <h2 className="font-semibold" style={{ color: 'var(--color-text)' }}>शोधाचा निष्कर्ष</h2>
            {result.answer ? <p className="whitespace-pre-wrap text-sm leading-6" style={{ color: 'var(--color-text)' }}>{result.answer}</p> : <p className="text-sm" style={{ color: 'var(--color-text-secondary)' }}>सारांश उपलब्ध नाही. खालील स्रोत तपासा.</p>}
            {result.sources.length > 0 && <div className="space-y-2">
              <h3 className="text-sm font-medium" style={{ color: 'var(--color-text)' }}>माहितीचे स्रोत</h3>
              {result.sources.map((source) => <a key={source.url} href={source.url} target="_blank" rel="noopener noreferrer" className="block rounded-xl border p-3 hover:bg-black/5" style={{ borderColor: 'var(--color-border)' }}>
                <span className="flex items-center gap-2 text-sm font-medium" style={{ color: 'var(--color-accent)' }}>{source.is_official && <ShieldCheck size={15} />} {source.title} <ExternalLink size={13} /></span>
                {source.snippet && <span className="mt-1 block text-xs leading-5" style={{ color: 'var(--color-text-secondary)' }}>{source.snippet}</span>}
                <span className="mt-1 block break-all text-[11px]" style={{ color: 'var(--color-text-tertiary)' }}>{source.url}</span>
                <span className="mt-1 block text-[11px]" style={{ color: source.is_official ? 'var(--color-success)' : 'var(--color-text-tertiary)' }}>{source.is_official ? 'शासकीय / अधिकृत स्रोत' : 'इतर स्रोत — स्वतंत्र पडताळणी आवश्यक'}</span>
              </a>)}
            </div>}
            <p className="rounded-lg p-3 text-xs leading-5" style={{ background: 'var(--color-bg-tertiary)', color: 'var(--color-text-secondary)' }}>{result.notice}</p>
          </div>}
        </section>

        <section className="space-y-3">
          <div className="flex flex-wrap items-end justify-between gap-2">
            <div><h2 className="font-semibold" style={{ color: 'var(--color-text)' }}>महत्त्वाची योजना पोर्टल</h2><p className="text-xs" style={{ color: 'var(--color-text-secondary)' }}>थेट अधिकृत संकेतस्थळे</p></div>
            <div className="flex items-center gap-2 rounded-lg border px-3 py-2" style={{ borderColor: 'var(--color-border)' }}><Search size={14} style={{ color: 'var(--color-text-tertiary)' }} /><input value={filter} onChange={(e) => setFilter(e.target.value)} placeholder="योजना शोधा..." className="w-36 bg-transparent text-sm outline-none" style={{ color: 'var(--color-text)' }} /></div>
          </div>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {visibleSchemes.map((scheme) => <a key={scheme.url} href={scheme.url} target="_blank" rel="noopener noreferrer" className="group rounded-xl border p-4 transition-colors hover:bg-black/5" style={{ borderColor: 'var(--color-border)', background: 'var(--color-bg-secondary)' }}>
              <span className="flex items-center justify-between gap-2 text-sm font-semibold" style={{ color: 'var(--color-text)' }}>{scheme.name}<ExternalLink size={14} style={{ color: 'var(--color-accent)' }} /></span>
              <span className="mt-2 block text-xs leading-5" style={{ color: 'var(--color-text-secondary)' }}>{scheme.detail}</span>
            </a>)}
            {visibleSchemes.length === 0 && <p className="text-sm" style={{ color: 'var(--color-text-secondary)' }}>या शोधासाठी योजना सापडली नाही.</p>}
          </div>
        </section>
      </div>
    </div>
  );
}
