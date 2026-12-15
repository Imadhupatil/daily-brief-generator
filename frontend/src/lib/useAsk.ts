import { useCallback, useState } from 'react'
import { streamSSE } from './sse'
import type { DonePayload, QAExchange } from './types'

export function useAsk(threadId: string | null) {
  const [exchanges, setExchanges] = useState<QAExchange[]>([])
  const [streamingAnswer, setStreamingAnswer] = useState('')
  const [pending, setPending] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const ask = useCallback(
    async (question: string) => {
      if (!threadId) return
      setPending(true)
      setError(null)
      setStreamingAnswer('')
      let answer = ''

      try {
        for await (const message of streamSSE('/api/ask', { thread_id: threadId, question })) {
          if (message.event === 'token') {
            answer += (message.data as { text: string }).text
            setStreamingAnswer(answer)
          } else if (message.event === 'flagged') {
            answer = (message.data as { text: string }).text
            setStreamingAnswer(answer)
          } else if (message.event === 'done') {
            const data = message.data as DonePayload
            if (data.answer) answer = data.answer
          } else if (message.event === 'error') {
            setError((message.data as { text: string }).text)
          }
        }
        setExchanges((prev) => [...prev, { question, answer }])
      } catch {
        setError('Could not reach the server. Is the backend running?')
      } finally {
        setStreamingAnswer('')
        setPending(false)
      }
    },
    [threadId],
  )

  return { exchanges, streamingAnswer, pending, error, ask }
}
