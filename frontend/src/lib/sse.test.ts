import { describe, expect, it, vi } from 'vitest'
import { streamSSE } from './sse'

function fakeResponse(frames: string[]): Response {
  const encoder = new TextEncoder()
  const stream = new ReadableStream<Uint8Array>({
    start(controller) {
      for (const frame of frames) controller.enqueue(encoder.encode(frame))
      controller.close()
    },
  })
  return new Response(stream, { status: 200 })
}

describe('streamSSE', () => {
  it('parses event/data frames split across chunks', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        fakeResponse([
          'event: token\ndata: {"text": "hi"}\n\n',
          'event: done\ndata: {"thread_id": "t1"}\n\n',
        ]),
      ),
    )

    const messages = []
    for await (const message of streamSSE('/api/brief', { foo: 'bar' })) {
      messages.push(message)
    }

    expect(messages).toEqual([
      { event: 'token', data: { text: 'hi' } },
      { event: 'done', data: { thread_id: 't1' } },
    ])
  })

  it('reassembles a frame that arrives in multiple network chunks', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        fakeResponse(['event: token\ndata: {"te', 'xt": "split"}\n\n']),
      ),
    )

    const messages = []
    for await (const message of streamSSE('/api/brief', {})) messages.push(message)

    expect(messages).toEqual([{ event: 'token', data: { text: 'split' } }])
  })

  it('throws when the response is not ok', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(new Response(null, { status: 500 })),
    )

    await expect(async () => {
      for await (const _ of streamSSE('/api/brief', {})) {
        /* drain */
      }
    }).rejects.toThrow(/500/)
  })
})
