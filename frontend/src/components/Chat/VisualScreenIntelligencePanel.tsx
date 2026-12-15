import { useEffect, useRef, useState } from 'react';
import { Eye, ImagePlus, LoaderCircle, Send, Trash2 } from 'lucide-react';
import { toast } from 'sonner';
import { apiFetch } from '../../lib/api';
import { useAppStore } from '../../lib/store';

const MAX_IMAGE_BYTES = 8 * 1024 * 1024;
const MAX_PDF_BYTES = 12 * 1024 * 1024;
const ACCEPTED_TYPES = new Set(['image/png', 'image/jpeg', 'image/webp', 'application/pdf']);

function readAsDataUrl(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => typeof reader.result === 'string'
      ? resolve(reader.result)
      : reject(new Error('प्रतिमा वाचता आली नाही.'));
    reader.onerror = () => reject(new Error('प्रतिमा वाचताना त्रुटी आली.'));
    reader.readAsDataURL(file);
  });
}

export function VisualScreenIntelligencePanel() {
  const selectedModel = useAppStore((state) => state.selectedModel);
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState('');
  const [question, setQuestion] = useState('या स्क्रीनवर काय दिसत आहे? महत्त्वाचा मजकूर आणि पुढील पायऱ्या समजावून सांगा.');
  const [answer, setAnswer] = useState('');
  const [busy, setBusy] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (!file) {
      setPreview('');
      return;
    }
    const url = URL.createObjectURL(file);
    setPreview(url);
    return () => URL.revokeObjectURL(url);
  }, [file]);

  const chooseFile = (candidate?: File) => {
    if (!candidate) return;
    if (!ACCEPTED_TYPES.has(candidate.type)) {
      toast.error('PNG, JPG, WebP किंवा PDF फाइल निवडा.');
      return;
    }
    const isPdf = candidate.type === 'application/pdf';
    if (candidate.size > (isPdf ? MAX_PDF_BYTES : MAX_IMAGE_BYTES)) {
      toast.error(isPdf ? 'PDF 12 MB पेक्षा लहान असावी.' : 'प्रतिमा 8 MB पेक्षा लहान असावी.');
      return;
    }
    setFile(candidate);
    setAnswer('');
  };

  const analyze = async () => {
    if (!file || busy) return;
    if (!selectedModel) {
      toast.error('आधी Chat साठी AI मॉडेल निवडा.');
      return;
    }
    setBusy(true);
    setAnswer('');
    try {
      let multimodalContent: Array<Record<string, unknown>>;
      if (file.type === 'application/pdf') {
        const form = new FormData();
        form.append('file', file);
        const pdfResponse = await apiFetch('/v1/connectors/upload/analyze-pdf', {
          method: 'POST',
          body: form,
        });
        const pdf = await pdfResponse.json().catch(() => ({}));
        if (!pdfResponse.ok) {
          const detail = pdf?.detail ?? pdf?.message;
          throw new Error(typeof detail === 'string' ? detail : 'PDF वाचता आला नाही.');
        }
        const pageImages = Array.isArray(pdf.pages) ? pdf.pages : [];
        if (!pageImages.length) throw new Error('PDF मधील पाने render करता आली नाहीत.');
        const extractedText = typeof pdf.extracted_text === 'string' ? pdf.extracted_text : '';
        multimodalContent = [{
          type: 'text',
          text: [
            question.trim() || 'या PDF चे सविस्तर विश्लेषण करा.',
            `PDF: ${pdf.filename || file.name} (${pdf.total_pages || pageImages.length} पाने)`,
            extractedText ? `मजकूर काढणी:\n${extractedText}` : 'PDF मधून निवडण्याजोगा मजकूर मिळाला नाही; पानांच्या प्रतिमा तपासा.',
            'खालील प्रत्येक प्रतिमा PDF मधील त्याच क्रमांकाच्या पानाची आहे. मजकूर, तक्ते, आकृत्या आणि दृश्य माहिती एकत्र समजावून सांगा.',
          ].join('\n\n'),
        }, ...pageImages.map((page: { page: number; image_url: string }) => ({
          type: 'image_url',
          image_url: { url: page.image_url, detail: 'high' },
        }))];
      } else {
        const imageUrl = await readAsDataUrl(file);
        multimodalContent = [
          { type: 'text', text: question.trim() || 'या प्रतिमेचे वर्णन करा आणि दिसणारा मजकूर वाचा.' },
          { type: 'image_url', image_url: { url: imageUrl, detail: 'high' } },
        ];
      }
      const response = await apiFetch('/v1/chat/completions', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          model: selectedModel,
          stream: false,
          messages: [{ role: 'user', content: multimodalContent }],
        }),
      });
      const payload = await response.json().catch(() => ({}));
      if (!response.ok) {
        const detail = payload?.detail ?? payload?.error?.message ?? payload?.message;
        throw new Error(typeof detail === 'string' ? detail : 'या मॉडेलकडून प्रतिमा विश्लेषण उपलब्ध नाही.');
      }
      const result = payload?.choices?.[0]?.message?.content;
      const text = typeof result === 'string'
        ? result
        : Array.isArray(result)
          ? result.map((part: { text?: string }) => part.text ?? '').join('\n')
          : '';
      if (!text.trim()) throw new Error('मॉडेलने विश्लेषणाचा मजकूर दिला नाही. Vision समर्थित मॉडेल वापरून पाहा.');
      setAnswer(text);
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'प्रतिमा विश्लेषण अयशस्वी.');
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="mx-auto my-3 w-full max-w-4xl rounded-xl border p-4"
      style={{ borderColor: 'var(--color-border)', background: 'var(--color-panel, var(--color-bg-secondary))' }}
      aria-labelledby="visual-screen-title">
      <div className="mb-3 flex items-center gap-2">
        <Eye size={18} aria-hidden="true" />
        <h2 id="visual-screen-title" className="font-semibold">Visual Screen Intelligence</h2>
        <span className="ml-auto text-xs opacity-70">प्रतिमा विश्लेषण</span>
      </div>
      <p className="mb-3 text-sm opacity-75">
        प्रतिमा / PDF निवडा. प्रतिमा निवडल्यानंतरच ती विश्लेषणासाठी तुमच्या OpenJarvis सर्व्हरकडे पाठवली जाईल.
        प्रतिमा या पॅनेलमध्ये कायमस्वरूपी साठवली जात नाही.
      </p>
      <input
        ref={inputRef}
        type="file"
        accept="image/png,image/jpeg,image/webp,application/pdf,.pdf"
        className="hidden"
        onChange={(event) => chooseFile(event.target.files?.[0])}
      />
      <div className="flex flex-wrap gap-2">
        <button type="button" onClick={() => inputRef.current?.click()}
          className="inline-flex items-center gap-2 rounded-lg border px-3 py-2 text-sm"
          style={{ borderColor: 'var(--color-border)' }}>
          <ImagePlus size={16} /> प्रतिमा / PDF निवडा
        </button>
        {file && <button type="button" onClick={() => { setFile(null); setAnswer(''); if (inputRef.current) inputRef.current.value = ''; }}
          className="inline-flex items-center gap-2 rounded-lg border px-3 py-2 text-sm"
          style={{ borderColor: 'var(--color-border)' }}>
          <Trash2 size={16} /> काढून टाका
        </button>}
      </div>
      {preview && (
        <div className="mt-3">
          {file?.type === 'application/pdf' ? (
            <div className="rounded-lg border p-4 text-sm" style={{ borderColor: 'var(--color-border)' }}>
              PDF दस्तऐवज निवडला आहे — प्रत्येक पानाचा मजकूर आणि प्रतिमा विश्लेषित केली जाईल.
            </div>
          ) : (
            <img src={preview} alt="विश्लेषणासाठी निवडलेला स्क्रीनशॉट" className="max-h-72 max-w-full rounded-lg border object-contain"
              style={{ borderColor: 'var(--color-border)' }} />
          )}
          <p className="mt-1 text-xs opacity-65">{file?.name} · {Math.ceil((file?.size ?? 0) / 1024)} KB</p>
        </div>
      )}
      <label htmlFor="visual-screen-question" className="mt-3 block text-sm font-medium">काय समजून घ्यायचे आहे?</label>
      <textarea id="visual-screen-question" value={question} onChange={(event) => setQuestion(event.target.value)}
        rows={2} maxLength={2000} className="mt-1 w-full rounded-lg border bg-transparent p-2 text-sm"
        style={{ borderColor: 'var(--color-border)' }} />
      <button type="button" disabled={!file || busy} onClick={() => void analyze()}
        className="mt-3 inline-flex items-center gap-2 rounded-lg px-4 py-2 text-sm font-medium disabled:cursor-not-allowed disabled:opacity-50"
        style={{ background: 'var(--color-accent)', color: 'white' }}>
        {busy ? <LoaderCircle size={16} className="animate-spin" /> : <Send size={16} />}
        {busy ? 'विश्लेषण सुरू आहे…' : 'प्रतिमा समजून घ्या'}
      </button>
      {answer && <div className="mt-4 whitespace-pre-wrap rounded-lg border p-3 text-sm"
        style={{ borderColor: 'var(--color-border)' }} aria-live="polite">{answer}</div>}
    </section>
  );
}
