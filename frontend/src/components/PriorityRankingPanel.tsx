import { useState } from 'react'
import type { RankedItem } from '../lib/types'

const CATEGORY_STYLE: Record<string, string> = {
  news: 'bg-[var(--danger-soft)] text-[var(--danger)]',
  weather: 'bg-[var(--accent-soft)] text-[var(--accent)]',
  calendar: 'bg-[var(--surface-muted)]',
}

export function PriorityRankingPanel({ items }: { items: RankedItem[] }) {
  const [open, setOpen] = useState(false)
  if (items.length === 0) return null

  const sorted = [...items].sort((a, b) => a.priority - b.priority)

  return (
    <div
      className="rounded-2xl border"
      style={{ borderColor: 'var(--border)', background: 'var(--surface)' }}
    >
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="flex w-full items-center justify-between px-5 py-3 text-left text-sm font-medium"
        style={{ color: 'var(--text-muted)' }}
      >
        <span>Why this order? ({sorted.length} items)</span>
        <span className={`transition-transform ${open ? 'rotate-180' : ''}`}>⌄</span>
      </button>

      {open && (
        <ol className="flex flex-col gap-2 px-5 pb-5">
          {sorted.map((item, i) => (
            <li
              key={`${item.category}-${i}`}
              className="flex flex-col gap-1 rounded-xl p-3 text-sm"
              style={{ background: 'var(--surface-muted)' }}
            >
              <div className="flex items-center gap-2">
                <span
                  className="rounded-full px-2 py-0.5 text-xs font-medium"
                  style={{ background: 'var(--accent-soft)', color: 'var(--accent)' }}
                >
                  #{item.priority}
                </span>
                <span
                  className={`rounded-full px-2 py-0.5 text-xs uppercase tracking-wide ${CATEGORY_STYLE[item.category] ?? ''}`}
                  style={
                    CATEGORY_STYLE[item.category]
                      ? undefined
                      : { background: 'var(--surface)', color: 'var(--text-muted)' }
                  }
                >
                  {item.category}
                </span>
              </div>
              <p className="font-medium">{item.item}</p>
              <p style={{ color: 'var(--text-muted)' }}>{item.reason}</p>
            </li>
          ))}
        </ol>
      )}
    </div>
  )
}
