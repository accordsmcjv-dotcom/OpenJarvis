import { useRef, useState, type PointerEvent } from 'react';
import { ImagePlus, MapPin, MessageCircle, Paperclip, Phone, Send, Trash2 } from 'lucide-react';
import { toast } from 'sonner';

type ShareKind = 'text' | 'media' | 'location' | 'drawing';

function openWhatsAppText(text: string, phone: string) {
  const digits = phone.replace(/[^\\d]/g, '');
  const url = digits
    ? `https://wa.me/${digits}?text=${encodeURIComponent(text)}`
    : `https://wa.me/?text=${encodeURIComponent(text)}`;
  window.open(url, '_blank', 'noopener,noreferrer');
}

export function WhatsAppSharePanel() {
  const [kind, setKind] = useState<ShareKind>('text');
  const [phone, setPhone] = useState('');
  const [numberToShare, setNumberToShare] = useState('');
  const [message, setMessage] = useState('');
  const [files, setFiles] = useState<File[]>([]);
  const [locationText, setLocationText] = useState('');
  const [busy, setBusy] = useState(false);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const drawingRef = useRef(false);

  const startDrawing = (event: PointerEvent<HTMLCanvasElement>) => {
    const canvas = canvasRef.current;
    const context = canvas?.getContext('2d');
    if (!canvas || !context) return;
    drawingRef.current = true;
    canvas.setPointerCapture(event.pointerId);
    const rect = canvas.getBoundingClientRect();
    context.beginPath();
    context.moveTo((event.clientX - rect.left) * canvas.width / rect.width, (event.clientY - rect.top) * canvas.height / rect.height);
  };

  const draw = (event: PointerEvent<HTMLCanvasElement>) => {
    if (!drawingRef.current) return;
    const canvas = canvasRef.current;
    const context = canvas?.getContext('2d');
    if (!canvas || !context) return;
    const rect = canvas.getBoundingClientRect();
    context.lineWidth = 4;
    context.lineCap = 'round';
    context.lineJoin = 'round';
    context.strokeStyle = '#0891b2';
    context.lineTo((event.clientX - rect.left) * canvas.width / rect.width, (event.clientY - rect.top) * canvas.height / rect.height);
    context.stroke();
  };

  const stopDrawing = () => { drawingRef.current = false; };

  const getDrawingFile = async (): Promise<File | null> => {
    const canvas = canvasRef.current;
    if (!canvas) return null;
    return new Promise((resolve) => canvas.toBlob((blob) => {
      resolve(blob ? new File([blob], 'shivam-drawing.png', { type: 'image/png' }) : null);
    }, 'image/png'));
  };

  const share = async () => {
    setBusy(true);
    try {
      let shareFiles = files;
      let shareText = [message.trim(), numberToShare.trim() ? 'मोबाईल नंबर: ' + numberToShare.trim() : ''].filter(Boolean).join('\n');
      if (kind === 'drawing') {
        const drawing = await getDrawingFile();
        if (!drawing) throw new Error('Drawing तयार करता आले नाही.');
        shareFiles = [drawing];
      }
      if (kind === 'location') {
        if (!locationText) throw new Error('आधी लोकेशन मिळवा.');
        shareText = [shareText, locationText].filter(Boolean).join('\n');
      }

      if (shareFiles.length) {
        if (!navigator.share || !navigator.canShare?.({ files: shareFiles })) {
          throw new Error('या फोनमध्ये फाइल शेअरिंग उपलब्ध नाही. Android Share सुविधा आवश्यक आहे.');
        }
        await navigator.share({ title: 'SHIVAM', text: shareText, files: shareFiles });
        toast.success('शेअर मेन्यू उघडला. WhatsApp निवडा.');
        return;
      }

      if (!shareText) throw new Error('संदेश लिहा.');
      openWhatsAppText(shareText, phone);
    } catch (error) {
      if (error instanceof Error && error.name === 'AbortError') return;
      toast.error(error instanceof Error ? error.message : 'WhatsApp शेअर करता आले नाही.');
    } finally {
      setBusy(false);
    }
  };

  const getLocation = () => {
    if (!navigator.geolocation) {
      toast.error('या डिव्हाइसवर लोकेशन उपलब्ध नाही.');
      return;
    }
    setBusy(true);
    navigator.geolocation.getCurrentPosition(
      ({ coords }) => {
        const url = `https://www.google.com/maps?q=${coords.latitude},${coords.longitude}`;
        setLocationText(`माझे लोकेशन: ${url}`);
        setBusy(false);
        toast.success('लोकेशन तयार झाले.');
      },
      () => {
        setBusy(false);
        toast.error('लोकेशन मिळाले नाही. लोकेशन परवानगी तपासा.');
      },
      { enableHighAccuracy: true, timeout: 15000, maximumAge: 30000 },
    );
  };

  const clearDrawing = () => {
    const canvas = canvasRef.current;
    const context = canvas?.getContext('2d');
    if (canvas && context) context.clearRect(0, 0, canvas.width, canvas.height);
  };

  return (
    <section className="mx-auto w-full max-w-3xl space-y-3 p-4">
      <header className="flex items-center gap-2">
        <MessageCircle className="h-5 w-5 text-green-500" />
        <h2 className="text-lg font-semibold">WhatsApp शेअर</h2>
      </header>
      <div className="flex flex-wrap gap-2" role="group" aria-label="शेअर प्रकार">
        {([
          ['text', 'संदेश', MessageCircle],
          ['media', 'फोटो / व्हिडिओ', ImagePlus],
          ['drawing', 'Drawing', Paperclip],
          ['location', 'लोकेशन', MapPin],
        ] as const).map(([value, label, Icon]) => (
          <button key={value} type="button" onClick={() => setKind(value)} aria-pressed={kind === value}
            className={`inline-flex items-center gap-2 rounded-lg border px-3 py-2 text-sm ${kind === value ? 'border-primary bg-primary/10' : 'border-border hover:bg-muted'}`}>
            <Icon className="h-4 w-4" />{label}
          </button>
        ))}
      </div>

      <label className="block space-y-1 text-sm">
        <span className="inline-flex items-center gap-2"><Phone className="h-4 w-4" /> प्राप्तकर्त्याचा नंबर (ऐच्छिक, देश कोडसह)</span>
        <input value={phone} onChange={(event) => setPhone(event.target.value)} inputMode="tel" placeholder="उदा. 919876543210"
          className="w-full rounded-lg border border-border bg-background px-3 py-2" />
      </label>

      <label className="block space-y-1 text-sm">
        <span>पाठवायचा मोबाईल नंबर (ऐच्छिक)</span>
        <input value={numberToShare} onChange={(event) => setNumberToShare(event.target.value)} inputMode="tel" placeholder="ज्याचा नंबर पाठवायचा आहे तो नंबर" className="w-full rounded-lg border border-border bg-background px-3 py-2" />
      </label>

      {(kind === 'text' || kind === 'location' || kind === 'media' || kind === 'drawing') && (
        <label className="block space-y-1 text-sm">
          <span>संदेश / कॅप्शन</span>
          <textarea value={message} onChange={(event) => setMessage(event.target.value)} rows={3} maxLength={4000}
            placeholder="काय पाठवायचे ते लिहा..." className="w-full resize-y rounded-lg border border-border bg-background px-3 py-2" />
        </label>
      )}

      {kind === 'media' && (
        <label className="flex cursor-pointer items-center gap-2 rounded-lg border border-dashed border-border p-4 text-sm hover:bg-muted">
          <input className="sr-only" type="file" accept="image/*,video/*" multiple onChange={(event) => setFiles(Array.from(event.target.files ?? []))} />
          <ImagePlus className="h-5 w-5" /> फोटो किंवा व्हिडिओ निवडा
          {files.length > 0 && <span className="text-muted-foreground">{files.length} फाइल निवडल्या</span>}
        </label>
      )}

      {kind === 'drawing' && (
        <div className="space-y-2">
          <canvas ref={canvasRef} width={640} height={280} onPointerDown={startDrawing} onPointerMove={draw}
            onPointerUp={stopDrawing} onPointerCancel={stopDrawing}
            className="w-full touch-none rounded-lg border border-border bg-white" aria-label="Drawing काढण्याची जागा" />
          <button type="button" onClick={clearDrawing} className="inline-flex items-center gap-2 rounded-lg border border-border px-3 py-2 text-sm">
            <Trash2 className="h-4 w-4" /> पुसून टाका
          </button>
        </div>
      )}

      {kind === 'location' && (
        <div className="space-y-2">
          <button type="button" onClick={getLocation} disabled={busy} className="inline-flex items-center gap-2 rounded-lg border border-border px-3 py-2 text-sm disabled:opacity-50">
            <MapPin className="h-4 w-4" /> सध्याचे लोकेशन मिळवा
          </button>
          {locationText && <p className="break-all text-xs text-muted-foreground">{locationText}</p>}
        </div>
      )}

      <button type="button" onClick={() => void share()} disabled={busy || (kind === 'media' && files.length === 0)}
        className="inline-flex items-center gap-2 rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground disabled:opacity-50">
        <Send className="h-4 w-4" /> {busy ? 'तयार करत आहे...' : 'WhatsApp वर शेअर करा'}
      </button>
      <p className="text-xs text-muted-foreground">फोटो, व्हिडिओ आणि Drawing साठी Android Share मेन्यू उघडेल; त्यात WhatsApp निवडा. पाठवण्यापूर्वी WhatsApp मध्ये तपासणी करा.</p>
    </section>
  );
}
