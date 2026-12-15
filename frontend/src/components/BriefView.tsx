import type { RankedItem } from '../lib/types'
import { PriorityRankingPanel } from './PriorityRankingPanel'
import { QAPanel } from './QAPanel'

interface Props {
  status: 'idle' | 'streaming' | 'done' | 'error'
  ranking: RankedItem[]
  briefText: string
  flagged: string | null
  threadId: string | null
  error: string | null
}

function ProgressStep({ label }: { label: string }) {
  return (
    <p className="flex items-center gap-2 text-sm" style={{ color: 'var(--text-muted)' }}>
      <span
        className="h-2 w-2 animate-pulse rounded-full"
        style={{ background: 'var(--accent)' }}
      />
      {label}
    </p>
  )
}

export function BriefView({ status, ranking, briefText, flagged, threadId, error }: Props) {
  if (status === 'idle') return null

  const waitingOnRanking = status === 'streaming' && ranking.length === 0
  const rankedButNotWritingYet = status === 'streaming' && ranking.length > 0 && !briefText

  return (
    <div className="flex flex-col gap-4">
      <PriorityRankingPanel items={ranking} />

      <div
        className="rounded-2xl border p-6 shadow-[var(--shadow)]"
        style={{ borderColor: 'var(--border)', background: 'var(--surface)' }}
      >
        {waitingOnRanking && <ProgressStep label="Fetching weather, news & calendar…" />}
        {rankedButNotWritingYet && <ProgressStep label="Ranking priorities, writing your brief…" />}

        {!waitingOnRanking &&
          !rankedButNotWritingYet &&
          (flagged ? (
            <p style={{ color: 'var(--danger)' }}>{flagged}</p>
          ) : (
            <p className="whitespace-pre-wrap leading-relaxed">
              {briefText}
              {status === 'streaming' && <span className="animate-pulse">▍</span>}
            </p>
          ))}
      </div>

      {error && (
        <p className="rounded-xl p-3 text-sm" style={{ background: 'var(--danger-soft)', color: 'var(--danger)' }}>
          {error}
        </p>
      )}

      {status === 'done' && threadId && <QAPanel threadId={threadId} />}
    </div>
  )
}
