import { act, renderHook, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { useAsk } from './useAsk'

function mockStreamResponse(frames: string[]) {
  const encoder = new TextEncoder()
  const stream = new ReadableStream({
    async start(controller) {
      for (const frame of frames) {
        // A real delay between chunks so each is observable as its own
        // state update, the same way a real network stream arrives.
        await new Promise((resolve) => setTimeout(resolve, 10))
        controller.enqueue(encoder.encode(frame))
      }
      controller.close()
    },
  })
  vi.stubGlobal(
    'fetch',
    vi.fn().mockResolvedValue({ ok: true, status: 200, body: stream }),
  )
}

describe('useAsk', () => {
  afterEach(() => vi.unstubAllGlobals())

  it('exposes the answer text as it streams in, token by token', async () => {
    mockStreamResponse([
      'event: token\ndata: {"text": "Hel"}\n\n',
      'event: token\ndata: {"text": "lo"}\n\n',
      'event: done\ndata: {"thread_id": "t1"}\n\n',
    ])

    const { result } = renderHook(() => useAsk('t1'))
    act(() => {
      result.current.ask('hi')
    })

    await waitFor(() => expect(result.current.streamingAnswer).toBe('Hel'), { timeout: 3000, interval: 10 })
    await waitFor(() => expect(result.current.streamingAnswer).toBe('Hello'), { timeout: 3000, interval: 10 })
    await waitFor(() => expect(result.current.exchanges).toEqual([{ question: 'hi', answer: 'Hello' }]), {
      timeout: 3000,
      interval: 10,
    })
    // Once committed to exchanges, the in-progress buffer is cleared so the
    // next question starts from empty rather than showing stale text.
    expect(result.current.streamingAnswer).toBe('')
  })
})
