import { afterEach, describe, expect, it, vi } from 'vitest';
import { streamChat } from './sse';

afterEach(() => vi.unstubAllGlobals());

function responseFromChunks(chunks: string[], status = 200): Response {
  const encoder = new TextEncoder();
  const body = new ReadableStream<Uint8Array>({
    start(controller) {
      for (const chunk of chunks) controller.enqueue(encoder.encode(chunk));
      controller.close();
    },
  });
  return new Response(body, { status, headers: { 'Content-Type': 'text/event-stream' } });
}

describe('chat streaming (SSE)', () => {
  it('decodes split chunks and keeps named events with multiline data', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(responseFromChunks([
      'event: message\r\ndata: {"choices":',
      '[{"delta":{"content":"नम"}}]}\r\n\r\nevent: inference_start\ndata: first\ndata: second\n\n',
      'data: [DONE]\n\n',
    ])));
    const events = [];
    for await (const event of streamChat({ model: 'test', messages: [], stream: true })) events.push(event);
    expect(events).toEqual([
      { event: 'message', data: '{"choices":[{"delta":{"content":"नम"}}]}' },
      { event: 'inference_start', data: 'first\nsecond' },
    ]);
  });

  it('throws a useful error for non-success responses', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response('no', { status: 503 })));
    await expect(async () => {
      for await (const _event of streamChat({ model: 'test', messages: [], stream: true })) { /* consume */ }
    }).rejects.toThrow('Chat request failed: 503');
  });

  it('rejects a response without a readable body', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(null, { status: 200 })));
    await expect(async () => {
      for await (const _event of streamChat({ model: 'test', messages: [], stream: true })) { /* consume */ }
    }).rejects.toThrow('Chat response has no readable stream');
  });
});
