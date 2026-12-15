import { useCallback, useState } from 'react'
import { streamSSE } from './sse'
import type { BriefRequest, DonePayload, RankedItem } from './types'

export type BriefStatus = 'idle' | 'streaming' | 'done' | 'error'

export function useBriefGeneration() {
  const [status, setStatus] = useState<BriefStatus>('idle')
  const [ranking, setRanking] = useState<RankedItem[]>([])
  const [briefText, setBriefText] = useState('')
  const [flagged, setFlagged] = useState<string | null>(null)
  const [threadId, setThreadId] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  const generate = useCallback(async (request: BriefRequest) => {
    setStatus('streaming')
    setRanking([])
    setBriefText('')
    setFlagged(null)
    setError(null)

    try {
      for await (const message of streamSSE('/api/brief', request)) {
        if (message.event === 'ranking') {
          const data = message.data as { ranking: { ranking: RankedItem[] } }
          setRanking(data.ranking.ranking)
        } else if (message.event === 'token') {
          const data = message.data as { text: string }
          setBriefText((prev) => prev + data.text)
        } else if (message.event === 'flagged') {
          setFlagged((message.data as { text: string }).text)
        } else if (message.event === 'done') {
          const data = message.data as DonePayload
          setThreadId(data.thread_id)
          if (data.brief) setBriefText(data.brief)
          setStatus('done')
        } else if (message.event === 'error') {
          setError((message.data as { text: string }).text)
          setStatus('error')
        }
      }
    } catch {
      setError('Could not reach the server. Is the backend running?')
      setStatus('error')
    }
  }, [])

  return { status, ranking, briefText, flagged, threadId, error, generate }
}
