import { useRef, useState, type PointerEvent } from 'react';
import { ImagePlus, MapPin, MessageCircle, Paperclip, Phone, Send, Trash2, Users, CheckCircle2, X } from 'lucide-react';
import { toast } from 'sonner';

type ShareKind = 'text' | 'media' | 'location' | 'drawing';
type ShareChannel = 'whatsapp' | 'sms';
type ContactEntry = { name: string; phone: string };

function normalizePhone(value: string) {
  return value.replace(/[^\d+]/g, '').replace(/(?!^)\+/g, '');
}

function parseContacts(value: string): ContactEntry[] {
  return value.split('\n').map((line) => {
    const [name = '', phone = ''] = line.split('|');
    return { name: name.trim(), phone: normalizePhone(phone.trim()) };
  }).filter((entry) => entry.phone.length >= 7);
}

function openWhatsAppText(text: string, phones: string[]) {
  const unique = [...new Set(phones.map((phone) => phone.replace(/\D/g, '')).filter(Boolean))];
  // WhatsApp click-to-chat supports one preselected recipient. For multiple recipients,
  // open a prepared message and let the user choose recipients inside WhatsApp.
  const recipient = unique.length === 1 ? unique[0] : '';
  const url = recipient
    ? `https://wa.me/${recipient}?text=${encodeURIComponent(text)}`
    : `https://wa.me/?text=${encodeURIComponent(text)}`;
  window.open(url, '_blank', 'noopener,noreferrer');
}

function openSmsComposer(text: string, phones: string[]) {
  const recipients = [...new Set(phones.map((phone) => phone.replace(/[^\d+]/g, '')).filter(Boolean))];
  const address = recipients.join(',');
  const separator = /iPhone|iPad|iPod/i.test(navigator.userAgent) ? '&' : '?';
  window.location.href = `sms:${address}${separator}body=${encodeURIComponent(text)}`;
}

export function WhatsAppSharePanel() {
  const [kind, setKind] = useState<ShareKind>('text');
  const [channel, setChannel] = useState<ShareChannel>('whatsapp');
  const [recipientPhones, setRecipientPhones] = useState('');
  const [contactsText, setContactsText] = useState('');
  const [ownPhone, setOwnPhone] = useState('');
  const [numberToShare, setNumberToShare] = useState('');
  const [nameToShare, setNameToShare] = useState('');
  const [message, setMessage] = useState('');
  const [files, setFiles] = useState<File[]>([]);
  const [locationText, setLocationText] = useState('');
  const [busy, setBusy] = useState(false);
  const [reviewOpen, setReviewOpen] = useState(false);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const drawingRef = useRef(false);

  const contacts = parseContacts(contactsText);
  const recipients = [
    ...recipientPhones.split(/[\n,;]+/).map(normalizePhone).filter((phone) => phone.length >= 7),
    ...contacts.map((contact) => contact.phone),
  ];
  const uniqueRecipients = [...new Set(recipients)];
  const sharedNumber = numberToShare.trim() || ownPhone.trim();
  const sharedName = nameToShare.trim();
  const contactBlock = contacts.map(({ name, phone }) => `${name ? name + ': ' : ''}${phone}`).join('\n');
  const shareText = [
    message.trim(),
    sharedNumber ? `${sharedName ? sharedName + ' — ' : ''}मोबाईल नंबर: ${sharedNumber}` : '',
    contactBlock ? `संपर्क क्रमांक:\n${contactBlock}` : '',
    kind === 'location' ? locationText : '',
  ].filter(Boolean).join('\n\n');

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

  const getDrawingFile = async (): Promise<File | null> => {
    const canvas = canvasRef.current;
    if (!canvas) return null;
    return new Promise((resolve) => canvas.toBlob((blob) => {
      resolve(blob ? new File([blob], 'shivam-drawing.png', { type: 'image/png' }) : null);
    }, 'image/png'));
  };

  const prepareReview = () => {
    if (channel === 'sms' && !shareText && !files.length && kind !== 'drawing') {
      toast.error('पाठवण्यासाठी संदेश किंवा नंबर द्या.');
      return;
    }
    if (kind === 'media' && files.length === 0) {
      toast.error('फोटो किंवा व्हिडिओ निवडा.');
      return;
    }
    if (kind === 'location' && !locationText) {
      toast.error('आधी लोकेशन मिळवा.');
      return;
    }
    if (kind === 'drawing' && !canvasRef.current) {
      toast.error('Drawing तयार करता आले नाही.');
      return;
    }
    if (!shareText && !files.length && kind !== 'drawing') {
      toast.error('संदेश किंवा नंबर लिहा.');
      return;
    }
    setReviewOpen(true);
  };

  const confirmShare = async () => {
    setBusy(true);
    try {
      let shareFiles = files;
      if (kind === 'drawing') {
        const drawing = await getDrawingFile();
        if (!drawing) throw new Error('Drawing तयार करता आले नाही.');
        shareFiles = [drawing];
      }

      if (shareFiles.length || kind === 'drawing') {
        if (!navigator.share || !navigator.canShare?.({ files: shareFiles })) {
          throw new Error('या फोनमध्ये फाइल शेअरिंग उपलब्ध नाही. Android Share सुविधा आवश्यक आहे.');
        }
        await navigator.share({ title: 'SHIVAM', text: shareText, files: shareFiles });
        toast.success('शेअर मेन्यू उघडला. पाठवण्यापूर्वी प्राप्तकर्ता तपासा.');
      } else if (channel === 'sms') {
        openSmsComposer(shareText, uniqueRecipients);
      } else {
        openWhatsAppText(shareText, uniqueRecipients);
      }
      setReviewOpen(false);
    } catch (error) {
      if (error instanceof Error && error.name === 'AbortError') return;
      toast.error(error instanceof Error ? error.message : 'शेअर करता आले नाही.');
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

  const inputClass = 'w-full rounded-lg border border-border bg-background px-3 py-2';
  const labelClass = 'block space-y-1 text-sm';

  return (
    <section className="mx-auto w-full max-w-3xl space-y-3 p-4">
      <header className="flex items-center gap-2">
        <MessageCircle className="h-5 w-5 text-green-500" />
        <h2 className="text-lg font-semibold">Smart Phone Actions · शेअर</h2>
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

      <div className="flex flex-wrap gap-2" role="group" aria-label="शेअर माध्यम">
        <button type="button" onClick={() => setChannel('whatsapp')} aria-pressed={channel === 'whatsapp'}
          className={`rounded-lg border px-3 py-2 text-sm ${channel === 'whatsapp' ? 'border-primary bg-primary/10' : 'border-border'}`}>WhatsApp</button>
        <button type="button" onClick={() => setChannel('sms')} aria-pressed={channel === 'sms'}
          className={`rounded-lg border px-3 py-2 text-sm ${channel === 'sms' ? 'border-primary bg-primary/10' : 'border-border'}`}>SMS</button>
      </div>

      <label className={labelClass}>
        <span className="inline-flex items-center gap-2"><Users className="h-4 w-4" /> प्राप्तकर्त्यांचे नंबर (प्रत्येक ओळीत एक; अनेक नंबर चालतील)</span>
        <textarea value={recipientPhones} onChange={(event) => setRecipientPhones(event.target.value)} rows={2}
          placeholder={'उदा. 919876543210\n919812345678'} className={inputClass} />
      </label>

      <label className={labelClass}>
        <span>नावासह सेव्ह केलेले नंबर (प्रत्येक ओळ: नाव | नंबर)</span>
        <textarea value={contactsText} onChange={(event) => setContactsText(event.target.value)} rows={3}
          placeholder={'उदा. राहुल | 919876543210\nअमोल | 919812345678'} className={inputClass} />
      </label>

      <div className="grid gap-3 sm:grid-cols-2">
        <label className={labelClass}>
          <span>स्वतःचा मोबाईल नंबर (ऐच्छिक)</span>
          <input value={ownPhone} onChange={(event) => setOwnPhone(event.target.value)} inputMode="tel" placeholder="तुमचा नंबर" className={inputClass} />
        </label>
        <label className={labelClass}>
          <span>पाठवायच्या व्यक्तीचे नाव</span>
          <input value={nameToShare} onChange={(event) => setNameToShare(event.target.value)} placeholder="उदा. शेखर" className={inputClass} />
        </label>
      </div>

      <label className={labelClass}>
        <span>पाठवायचा मोबाईल नंबर (रिकामा ठेवल्यास स्वतःचा नंबर जाईल)</span>
        <input value={numberToShare} onChange={(event) => setNumberToShare(event.target.value)} inputMode="tel"
          placeholder="ज्याचा नंबर पाठवायचा आहे" className={inputClass} />
      </label>

      <label className={labelClass}>
        <span>संदेश / कॅप्शन</span>
        <textarea value={message} onChange={(event) => setMessage(event.target.value)} rows={3} maxLength={4000}
          placeholder="काय पाठवायचे ते लिहा..." className={inputClass} />
      </label>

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
            onPointerUp={(event) => { drawingRef.current = false; try { event.currentTarget.releasePointerCapture(event.pointerId); } catch { /* capture may already be released */ } }}
            onPointerCancel={() => { drawingRef.current = false; }}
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

      <button type="button" onClick={prepareReview} disabled={busy}
        className="inline-flex items-center gap-2 rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground disabled:opacity-50">
        <Send className="h-4 w-4" /> पाठवण्यापूर्वी तपासा
      </button>
      <p className="text-xs text-muted-foreground">SHIVAM स्वतःहून संदेश पाठवत नाही. आधी येथे तपासणी होईल; नंतर SMS/WhatsApp अॅपमध्ये अंतिम Send तुम्हीच दाबाल.</p>

      {reviewOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4" role="dialog" aria-modal="true" aria-labelledby="share-review-title">
          <div className="max-h-[85vh] w-full max-w-lg space-y-3 overflow-y-auto rounded-xl border border-border bg-background p-4 shadow-xl">
            <div className="flex items-center justify-between">
              <h3 id="share-review-title" className="text-lg font-semibold">पाठवण्यापूर्वी अंतिम तपासणी</h3>
              <button type="button" onClick={() => setReviewOpen(false)} aria-label="बंद करा" className="rounded p-2 hover:bg-muted"><X className="h-4 w-4" /></button>
            </div>
            <p className="text-sm"><strong>माध्यम:</strong> {channel === 'sms' ? 'SMS' : 'WhatsApp'}</p>
            <p className="text-sm"><strong>प्राप्तकर्ते:</strong> {uniqueRecipients.length ? uniqueRecipients.join(', ') : 'अॅपमध्ये स्वतः निवडायचे'}</p>
            <p className="text-sm"><strong>फाइल:</strong> {kind === 'drawing' ? 'Drawing' : files.length ? files.map((file) => file.name).join(', ') : 'नाही'}</p>
            <div className="whitespace-pre-wrap break-words rounded-lg bg-muted p-3 text-sm">{shareText || 'फक्त निवडलेली फाइल शेअर होईल.'}</div>
            {channel === 'whatsapp' && uniqueRecipients.length > 1 && <p className="text-xs text-muted-foreground">WhatsApp मध्ये एकाच वेळी अनेक प्राप्तकर्ते preselect करता येत नाहीत. तयार संदेश उघडेल; प्राप्तकर्ते WhatsApp मध्ये निवडा.</p>}
            <p className="text-xs text-muted-foreground">पुढे गेल्यावर संबंधित अॅप उघडेल. अंतिम पाठवण्यापूर्वी तिथे पुन्हा तपासा.</p>
            <div className="flex flex-wrap justify-end gap-2">
              <button type="button" onClick={() => setReviewOpen(false)} className="rounded-lg border border-border px-3 py-2 text-sm">रद्द करा</button>
              <button type="button" onClick={() => void confirmShare()} disabled={busy}
                className="inline-flex items-center gap-2 rounded-lg bg-primary px-3 py-2 text-sm font-medium text-primary-foreground disabled:opacity-50">
                <CheckCircle2 className="h-4 w-4" /> {busy ? 'उघडत आहे...' : 'माझी परवानगी आहे'}
              </button>
            </div>
          </div>
        </div>
      )}
    </section>
  );
}
