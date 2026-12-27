export type ClipboardKind = 'link' | 'email' | 'phone' | 'code' | 'text';

export function detectClipboardKind(value: string): ClipboardKind {
  const text = value.trim();
  if (!text) return 'text';

  if (/^(https?:\/\/|www\.)[^\s]+$/i.test(text)) return 'link';
  if (/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(text)) return 'email';

  const digits = text.replace(/[^\d]/g, '');
  if (
    digits.length >= 10 &&
    digits.length <= 13 &&
    /^[+\d\s().-]+$/.test(text) &&
    (digits.length === 10 ||
      (digits.length === 11 && digits.startsWith('0')) ||
      (digits.length === 12 && digits.startsWith('91')) ||
      (digits.length === 13 && digits.startsWith('91')))
  ) return 'phone';

  const codeSignals = [
    /```[\s\S]*```/.test(text),
    /\b(const|let|var|function|class|import|export|return|def|async|await)\b/.test(text),
    /[=;{}()[\]]/.test(text),
    /^\s*(?:#include|package\s+\w+|SELECT\s+.+\s+FROM)\b/im.test(text),
  ].filter(Boolean).length;
  if (codeSignals >= 2) return 'code';

  return 'text';
}

export function clipboardKindLabel(kind: ClipboardKind): string {
  switch (kind) {
    case 'link': return 'वेब लिंक';
    case 'email': return 'ईमेल पत्ता';
    case 'phone': return 'फोन नंबर';
    case 'code': return 'कोड';
    default: return 'सामान्य मजकूर';
  }
}
