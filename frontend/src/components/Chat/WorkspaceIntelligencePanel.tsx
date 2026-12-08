import { useCallback, useEffect, useRef, useState, type PointerEvent, type FormEvent } from 'react';
import { toast } from 'sonner';
import {
  Brush, MapPin, Plus, RefreshCw, Save, Trash2, Check, AlertTriangle,
  CalendarClock, ClipboardList, Image as ImageIcon, Download,
} from 'lucide-react';
import { apiFetch } from '../../lib/api';

type Tab = 'drawing' | 'site' | 'priority';
type Drawing = { id: string; title: string; description: string; created_at: string };
type SiteVisit = {
  id: string; site_name: string; visited_at: string; contact: string; phone: string;
  address: string; notes: string; next_action: string; follow_up_at: string | null;
  latitude: number | null; longitude: number | null;
};
type PriorityItem = {
  id: string; title: string; details: string; due_at: string | null;
  importance: number; urgency: number; score: number; status: 'active' | 'completed';
};

function localDateTime(date = new Date()) {
  const offset = date.getTimezoneOffset() * 60000;
  return new Date(date.getTime() - offset).toISOString().slice(0, 16);
}

function priorityLabel(score: number) {
  if (score >= 85) return 'तातडीचे';
  if (score >= 65) return 'उच्च';
  if (score >= 40) return 'मध्यम';
  return 'सामान्य';
}

export function WorkspaceIntelligencePanel() {
  const [tab, setTab] = useState<Tab>('drawing');
  const [busy, setBusy] = useState(false);

  const canvasRef = useRef<HTMLCanvasElement>(null);
  const drawingRef = useRef(false);
  const [drawingTitle, setDrawingTitle] = useState('');
  const [drawingDescription, setDrawingDescription] = useState('');
  const [drawings, setDrawings] = useState<Drawing[]>([]);
  const [preview, setPreview] = useState<string | null>(null);

  const [siteName, setSiteName] = useState('');
  const [visitedAt, setVisitedAt] = useState(localDateTime());
  const [contact, setContact] = useState('');
  const [phone, setPhone] = useState('');
  const [address, setAddress] = useState('');
  const [notes, setNotes] = useState('');
  const [nextAction, setNextAction] = useState('');
  const [followUpAt, setFollowUpAt] = useState('');
  const [coordinates, setCoordinates] = useState<{ latitude: number; longitude: number } | null>(null);
  const [visits, setVisits] = useState<SiteVisit[]>([]);

  const [priorityTitle, setPriorityTitle] = useState('');
  const [priorityDetails, setPriorityDetails] = useState('');
  const [priorityDue, setPriorityDue] = useState('');
  const [importance, setImportance] = useState(3);
  const [urgency, setUrgency] = useState(3);
  const [priorities, setPriorities] = useState<PriorityItem[]>([]);

  const refreshDrawings = useCallback(async () => {
    const response = await apiFetch('/v1/workspace/drawings');
    if (!response.ok) throw new Error('रेखाटने मिळाली नाहीत.');
    const data = await response.json();
    setDrawings(data.items ?? []);
  }, []);

  const refreshVisits = useCallback(async () => {
    const response = await apiFetch('/v1/workspace/site-visits');
    if (!response.ok) throw new Error('भेटींची नोंद मिळाली नाही.');
    const data = await response.json();
    setVisits(data.items ?? []);
  }, []);

  const refreshPriorities = useCallback(async () => {
    const response = await apiFetch('/v1/workspace/priorities');
    if (!response.ok) throw new Error('प्राधान्य यादी मिळाली नाही.');
    const data = await response.json();
    setPriorities(data.items ?? []);
  }, []);

  useEffect(() => {
    void refreshDrawings().catch(() => undefined);
    void refreshVisits().catch(() => undefined);
    void refreshPriorities().catch(() => undefined);
  }, [refreshDrawings, refreshVisits, refreshPriorities]);

  useEffect(() => {
    const canvas = canvasRef.current;
    const context = canvas?.getContext('2d');
    if (!canvas || !context) return;
    context.fillStyle = '#ffffff';
    context.fillRect(0, 0, canvas.width, canvas.height);
    context.strokeStyle = '#0891b2';
    context.lineWidth = 4;
    context.lineCap = 'round';
    context.lineJoin = 'round';
  }, []);

  const startStroke = (event: PointerEvent<HTMLCanvasElement>) => {
    const canvas = canvasRef.current;
    const context = canvas?.getContext('2d');
    if (!canvas || !context) return;
    drawingRef.current = true;
    event.currentTarget.setPointerCapture(event.pointerId);
    const rect = canvas.getBoundingClientRect();
    context.beginPath();
    context.moveTo(
      (event.clientX - rect.left) * canvas.width / rect.width,
      (event.clientY - rect.top) * canvas.height / rect.height,
    );
  };

  const continueStroke = (event: PointerEvent<HTMLCanvasElement>) => {
    if (!drawingRef.current) return;
    const canvas = canvasRef.current;
    const context = canvas?.getContext('2d');
    if (!canvas || !context) return;
    const rect = canvas.getBoundingClientRect();
    context.lineTo(
      (event.clientX - rect.left) * canvas.width / rect.width,
      (event.clientY - rect.top) * canvas.height / rect.height,
    );
    context.stroke();
  };

  const clearCanvas = () => {
    const canvas = canvasRef.current;
    const context = canvas?.getContext('2d');
    if (!canvas || !context) return;
    context.fillStyle = '#ffffff';
    context.fillRect(0, 0, canvas.width, canvas.height);
    context.beginPath();
  };

  const saveDrawing = async (event: FormEvent) => {
    event.preventDefault();
    const canvas = canvasRef.current;
    if (!canvas || !drawingTitle.trim()) return;
    setBusy(true);
    try {
      const response = await apiFetch('/v1/workspace/drawings', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          title: drawingTitle.trim(),
          description: drawingDescription.trim(),
          image_data: canvas.toDataURL('image/png'),
        }),
      });
      if (!response.ok) {
        const data = await response.json().catch(() => ({}));
        throw new Error(data.detail ?? 'रेखाटन जतन झाले नाही.');
      }
      setDrawingTitle('');
      setDrawingDescription('');
      clearCanvas();
      await refreshDrawings();
      toast.success('रेखाटन सुरक्षितपणे जतन झाले.');
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'रेखाटन जतन करता आले नाही.');
    } finally {
      setBusy(false);
    }
  };

  const openDrawing = async (id: string) => {
    try {
      const response = await apiFetch(`/v1/workspace/drawings/${id}`);
      if (!response.ok) throw new Error('रेखाटन उघडता आले नाही.');
      const data = await response.json();
      setPreview(data.item.image_data);
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'त्रुटी आली.');
    }
  };

  const deleteDrawing = async (id: string) => {
    try {
      const response = await apiFetch(`/v1/workspace/drawings/${id}`, { method: 'DELETE' });
      if (!response.ok) throw new Error('रेखाटन हटवता आले नाही.');
      if (preview) setPreview(null);
      await refreshDrawings();
      toast.success('रेखाटन हटवले.');
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'त्रुटी आली.');
    }
  };

  const getLocation = () => {
    if (!navigator.geolocation) {
      toast.error('या ब्राउझरमध्ये लोकेशन सुविधा उपलब्ध नाही.');
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (position) => {
        setCoordinates({
          latitude: Number(position.coords.latitude.toFixed(6)),
          longitude: Number(position.coords.longitude.toFixed(6)),
        });
        toast.success('लोकेशन मिळाले. नोंद जतन करताना जोडले जाईल.');
      },
      () => toast.error('लोकेशन मिळाले नाही. परवानगी आणि GPS तपासा.'),
      { enableHighAccuracy: true, timeout: 10000, maximumAge: 60000 },
    );
  };

  const saveSiteVisit = async (event: FormEvent) => {
    event.preventDefault();
    if (!siteName.trim() || !visitedAt) return;
    setBusy(true);
    try {
      const response = await apiFetch('/v1/workspace/site-visits', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          site_name: siteName.trim(),
          visited_at: new Date(visitedAt).toISOString(),
          contact, phone, address, notes, next_action: nextAction,
          follow_up_at: followUpAt ? new Date(followUpAt).toISOString() : '',
          latitude: coordinates?.latitude ?? null,
          longitude: coordinates?.longitude ?? null,
        }),
      });
      if (!response.ok) {
        const data = await response.json().catch(() => ({}));
        throw new Error(data.detail ?? 'साइट भेट जतन झाली नाही.');
      }
      setSiteName(''); setContact(''); setPhone(''); setAddress('');
      setNotes(''); setNextAction(''); setFollowUpAt(''); setCoordinates(null);
      await refreshVisits();
      toast.success('साइट भेटीची नोंद जतन झाली.');
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'त्रुटी आली.');
    } finally {
      setBusy(false);
    }
  };

  const savePriority = async (event: FormEvent) => {
    event.preventDefault();
    if (!priorityTitle.trim()) return;
    setBusy(true);
    try {
      const response = await apiFetch('/v1/workspace/priorities', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          title: priorityTitle.trim(), details: priorityDetails,
          due_at: priorityDue ? new Date(priorityDue).toISOString() : '',
          importance, urgency,
        }),
      });
      if (!response.ok) {
        const data = await response.json().catch(() => ({}));
        throw new Error(data.detail ?? 'काम जतन झाले नाही.');
      }
      setPriorityTitle(''); setPriorityDetails(''); setPriorityDue('');
      await refreshPriorities();
      toast.success('प्राधान्य काम जतन झाले.');
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'त्रुटी आली.');
    } finally {
      setBusy(false);
    }
  };

  const completePriority = async (id: string) => {
    try {
      const response = await apiFetch(`/v1/workspace/priorities/${id}/complete`, { method: 'POST' });
      if (!response.ok) throw new Error('काम पूर्ण करता आले नाही.');
      await refreshPriorities();
      toast.success('काम पूर्ण झाले.');
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'त्रुटी आली.');
    }
  };

  const tabs: { id: Tab; label: string; icon: typeof Brush }[] = [
    { id: 'drawing', label: 'रेखाटन', icon: Brush },
    { id: 'site', label: 'साइट भेट', icon: MapPin },
    { id: 'priority', label: 'प्राधान्य', icon: ClipboardList },
  ];

  return (
    <section className="mx-auto w-full max-w-4xl space-y-4 p-4">
      <header className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold">स्मार्ट कार्यक्षेत्र</h2>
          <p className="text-xs text-muted-foreground">रेखाटने, साइट भेटी आणि कामांचे प्राधान्य — स्थानिक सर्व्हरवर सुरक्षित नोंद.</p>
        </div>
        <button type="button" onClick={() => {
          void refreshDrawings().catch((e) => toast.error(e.message));
          void refreshVisits().catch((e) => toast.error(e.message));
          void refreshPriorities().catch((e) => toast.error(e.message));
        }} className="rounded-lg p-2 hover:bg-muted" aria-label="Refresh workspace">
          <RefreshCw className="h-4 w-4" />
        </button>
      </header>

      <nav className="grid grid-cols-3 gap-2" aria-label="Workspace features">
        {tabs.map(({ id, label, icon: Icon }) => (
          <button key={id} type="button" onClick={() => setTab(id)}
            aria-pressed={tab === id}
            className={`inline-flex items-center justify-center gap-2 rounded-xl border px-3 py-3 text-sm ${tab === id ? 'border-cyan-500 bg-cyan-500/10 text-cyan-700 dark:text-cyan-300' : 'border-border hover:bg-muted'}`}>
            <Icon className="h-4 w-4" />{label}
          </button>
        ))}
      </nav>

      {tab === 'drawing' && (
        <div className="space-y-4">
          <form onSubmit={saveDrawing} className="space-y-3 rounded-xl border border-border p-4">
            <div className="flex items-center justify-between gap-2">
              <h3 className="flex items-center gap-2 text-sm font-semibold"><Brush className="h-4 w-4 text-cyan-500" /> रेखाटन तयार करा</h3>
              <button type="button" onClick={clearCanvas} className="rounded-lg border border-border px-3 py-1.5 text-xs hover:bg-muted">पुसून टाका</button>
            </div>
            <canvas ref={canvasRef} width={960} height={540}
              onPointerDown={startStroke}
              onPointerMove={continueStroke}
              onPointerUp={() => { drawingRef.current = false; }}
              onPointerCancel={() => { drawingRef.current = false; }}
              onPointerLeave={() => { drawingRef.current = false; }}
              className="w-full touch-none rounded-lg border border-border bg-white"
              aria-label="रेखाटन करण्यासाठी कॅनव्हास" />
            <input value={drawingTitle} onChange={(e) => setDrawingTitle(e.target.value)} required maxLength={160}
              placeholder="रेखाटनाचे नाव" className="w-full rounded-lg border border-border bg-background px-3 py-2 text-sm" />
            <textarea value={drawingDescription} onChange={(e) => setDrawingDescription(e.target.value)}
              maxLength={2000} placeholder="रेखाटनाबद्दल नोंद (ऐच्छिक)" rows={2}
              className="w-full rounded-lg border border-border bg-background px-3 py-2 text-sm" />
            <button type="submit" disabled={busy || !drawingTitle.trim()}
              className="inline-flex items-center gap-2 rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground disabled:opacity-50">
              <Save className="h-4 w-4" /> रेखाटन जतन करा
            </button>
          </form>
          {preview && (
            <div className="space-y-2 rounded-xl border border-border p-3">
              <div className="flex justify-between gap-2">
                <span className="text-sm font-medium">रेखाटन पूर्वदृश्य</span>
                <a href={preview} download="shivam-drawing.png" className="inline-flex items-center gap-1 text-xs text-cyan-600"><Download className="h-3.5 w-3.5" /> डाउनलोड</a>
              </div>
              <img src={preview} alt="जतन केलेले रेखाटन" className="w-full rounded-lg border border-border" />
            </div>
          )}
          <div className="space-y-2">
            <h3 className="text-sm font-semibold">जतन केलेली रेखाटने ({drawings.length})</h3>
            {drawings.length === 0 ? <p className="rounded-lg border border-dashed border-border p-4 text-center text-sm text-muted-foreground">अजून रेखाटन जतन केलेले नाही.</p> : drawings.map((item) => (
              <article key={item.id} className="flex items-center justify-between gap-3 rounded-xl border border-border p-3">
                <button type="button" onClick={() => void openDrawing(item.id)} className="min-w-0 flex-1 text-left">
                  <span className="block truncate text-sm font-medium">{item.title}</span>
                  <span className="block truncate text-xs text-muted-foreground">{item.description || new Date(item.created_at).toLocaleString()}</span>
                </button>
                <button type="button" onClick={() => void deleteDrawing(item.id)} aria-label="रेखाटन हटवा" className="rounded-lg p-2 text-muted-foreground hover:bg-muted hover:text-destructive"><Trash2 className="h-4 w-4" /></button>
              </article>
            ))}
          </div>
        </div>
      )}

      {tab === 'site' && (
        <div className="space-y-4">
          <form onSubmit={saveSiteVisit} className="grid gap-3 rounded-xl border border-border p-4 sm:grid-cols-2">
            <h3 className="sm:col-span-2 flex items-center gap-2 text-sm font-semibold"><MapPin className="h-4 w-4 text-cyan-500" /> साइट भेट नोंदवा</h3>
            <input value={siteName} onChange={(e) => setSiteName(e.target.value)} required maxLength={200} placeholder="साइट / ग्राहकाचे नाव" className="rounded-lg border border-border bg-background px-3 py-2 text-sm" />
            <input type="datetime-local" value={visitedAt} onChange={(e) => setVisitedAt(e.target.value)} required className="rounded-lg border border-border bg-background px-3 py-2 text-sm" />
            <input value={contact} onChange={(e) => setContact(e.target.value)} placeholder="संपर्क व्यक्ती" className="rounded-lg border border-border bg-background px-3 py-2 text-sm" />
            <input value={phone} onChange={(e) => setPhone(e.target.value)} placeholder="फोन नंबर" className="rounded-lg border border-border bg-background px-3 py-2 text-sm" />
            <input value={address} onChange={(e) => setAddress(e.target.value)} placeholder="पत्ता / ठिकाण" className="rounded-lg border border-border bg-background px-3 py-2 text-sm sm:col-span-2" />
            <textarea value={notes} onChange={(e) => setNotes(e.target.value)} rows={3} placeholder="भेटीतील चर्चा, निरीक्षणे, मोजमाप..." className="rounded-lg border border-border bg-background px-3 py-2 text-sm sm:col-span-2" />
            <input value={nextAction} onChange={(e) => setNextAction(e.target.value)} placeholder="पुढील कृती" className="rounded-lg border border-border bg-background px-3 py-2 text-sm" />
            <input type="datetime-local" value={followUpAt} onChange={(e) => setFollowUpAt(e.target.value)} aria-label="पुढील संपर्काची तारीख" className="rounded-lg border border-border bg-background px-3 py-2 text-sm" />
            <div className="flex flex-wrap items-center gap-2 sm:col-span-2">
              <button type="button" onClick={getLocation} className="inline-flex items-center gap-2 rounded-lg border border-border px-3 py-2 text-xs hover:bg-muted"><MapPin className="h-4 w-4" /> लोकेशन जोडा</button>
              {coordinates && <span className="text-xs text-muted-foreground">{coordinates.latitude}, {coordinates.longitude}</span>}
              <button type="submit" disabled={busy || !siteName.trim()} className="ml-auto inline-flex items-center gap-2 rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground disabled:opacity-50"><Save className="h-4 w-4" /> भेट जतन करा</button>
            </div>
          </form>
          <div className="space-y-2">
            <h3 className="text-sm font-semibold">भेटींचा इतिहास ({visits.length})</h3>
            {visits.length === 0 ? <p className="rounded-lg border border-dashed border-border p-4 text-center text-sm text-muted-foreground">अजून साइट भेट नोंदवलेली नाही.</p> : visits.map((visit) => (
              <article key={visit.id} className="space-y-1 rounded-xl border border-border p-3">
                <div className="flex flex-wrap justify-between gap-2"><span className="text-sm font-medium">{visit.site_name}</span><span className="text-xs text-muted-foreground">{new Date(visit.visited_at).toLocaleString()}</span></div>
                {visit.contact && <p className="text-xs text-muted-foreground">{visit.contact}{visit.phone ? ` · ${visit.phone}` : ''}</p>}
                {visit.address && <p className="text-xs text-muted-foreground">{visit.address}</p>}
                {visit.notes && <p className="whitespace-pre-wrap text-sm">{visit.notes}</p>}
                {visit.next_action && <p className="text-xs"><strong>पुढील कृती:</strong> {visit.next_action}</p>}
                {visit.follow_up_at && <p className="text-xs text-cyan-600">पुढील संपर्क: {new Date(visit.follow_up_at).toLocaleString()}</p>}
                {visit.latitude !== null && visit.longitude !== null && <a className="text-xs text-cyan-600 underline" href={`https://www.google.com/maps?q=${visit.latitude},${visit.longitude}`} target="_blank" rel="noreferrer">नकाशावर पाहा</a>}
              </article>
            ))}
          </div>
        </div>
      )}

      {tab === 'priority' && (
        <div className="space-y-4">
          <form onSubmit={savePriority} className="grid gap-3 rounded-xl border border-border p-4 sm:grid-cols-2">
            <h3 className="sm:col-span-2 flex items-center gap-2 text-sm font-semibold"><ClipboardList className="h-4 w-4 text-cyan-500" /> काम जोडा</h3>
            <input value={priorityTitle} onChange={(e) => setPriorityTitle(e.target.value)} required maxLength={200} placeholder="कामाचे नाव" className="rounded-lg border border-border bg-background px-3 py-2 text-sm sm:col-span-2" />
            <textarea value={priorityDetails} onChange={(e) => setPriorityDetails(e.target.value)} rows={2} placeholder="तपशील" className="rounded-lg border border-border bg-background px-3 py-2 text-sm sm:col-span-2" />
            <label className="space-y-1 text-xs text-muted-foreground">महत्त्व: {importance}/5
              <input type="range" min={1} max={5} value={importance} onChange={(e) => setImportance(Number(e.target.value))} className="block w-full" />
            </label>
            <label className="space-y-1 text-xs text-muted-foreground">तातडी: {urgency}/5
              <input type="range" min={1} max={5} value={urgency} onChange={(e) => setUrgency(Number(e.target.value))} className="block w-full" />
            </label>
            <input type="datetime-local" value={priorityDue} onChange={(e) => setPriorityDue(e.target.value)} aria-label="कामाची अंतिम तारीख" className="rounded-lg border border-border bg-background px-3 py-2 text-sm" />
            <div className="flex items-center justify-end">
              <button type="submit" disabled={busy || !priorityTitle.trim()} className="inline-flex items-center gap-2 rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground disabled:opacity-50"><Plus className="h-4 w-4" /> काम जतन करा</button>
            </div>
          </form>
          <div className="space-y-2">
            <h3 className="text-sm font-semibold">प्राधान्यक्रमानुसार कामे ({priorities.length})</h3>
            {priorities.length === 0 ? <p className="rounded-lg border border-dashed border-border p-4 text-center text-sm text-muted-foreground">अजून प्राधान्य कामे नाहीत.</p> : priorities.map((item) => (
              <article key={item.id} className="flex items-start justify-between gap-3 rounded-xl border border-border p-3">
                <div className="min-w-0 flex-1 space-y-1">
                  <div className="flex flex-wrap items-center gap-2"><span className="text-sm font-medium">{item.title}</span><span className="rounded-full bg-cyan-500/10 px-2 py-0.5 text-xs text-cyan-700 dark:text-cyan-300">{priorityLabel(item.score)} · {item.score}/100</span></div>
                  {item.details && <p className="whitespace-pre-wrap text-xs text-muted-foreground">{item.details}</p>}
                  <p className="text-xs text-muted-foreground">महत्त्व {item.importance}/5 · तातडी {item.urgency}/5{item.due_at ? ` · अंतिम तारीख ${new Date(item.due_at).toLocaleString()}` : ''}</p>
                </div>
                <button type="button" onClick={() => void completePriority(item.id)} aria-label="काम पूर्ण करा" className="inline-flex shrink-0 items-center gap-1 rounded-lg border border-border px-3 py-2 text-xs hover:bg-muted"><Check className="h-3.5 w-3.5" /> पूर्ण</button>
              </article>
            ))}
          </div>
          <p className="flex items-start gap-2 text-xs text-muted-foreground"><AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" /> प्राधान्य गुण हे महत्त्व, तातडी आणि अंतिम तारखेवर आधारित स्पष्ट नियमांनी मोजले जातात; AI ने स्वतःहून कोणतीही कृती केली जात नाही.</p>
        </div>
      )}
    </section>
  );
}
