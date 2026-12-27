import { describe, expect, it } from 'vitest';
import { clipboardKindLabel, detectClipboardKind } from './clipboard-assistant';

describe('detectClipboardKind', () => {
  it('recognizes a standalone web link', () => {
    expect(detectClipboardKind('https://example.com/page')).toBe('link');
    expect(detectClipboardKind('www.example.com')).toBe('link');
  });

  it('recognizes a standalone email address', () => {
    expect(detectClipboardKind('help@example.co.in')).toBe('email');
  });

  it('recognizes Indian phone number formats', () => {
    expect(detectClipboardKind('+91 98765 43210')).toBe('phone');
    expect(detectClipboardKind('9876543210')).toBe('phone');
    expect(detectClipboardKind('09876543210')).toBe('phone');
  });

  it('recognizes code from multiple code signals', () => {
    expect(detectClipboardKind('const total = 2;\nreturn total;')).toBe('code');
  });

  it('does not label ordinary prose as code', () => {
    expect(detectClipboardKind('Please call me when you are free.')).toBe('text');
  });

  it('handles empty text safely', () => {
    expect(detectClipboardKind('  ')).toBe('text');
  });

  it('provides Marathi labels', () => {
    expect(clipboardKindLabel('email')).toBe('ईमेल पत्ता');
  });
});
