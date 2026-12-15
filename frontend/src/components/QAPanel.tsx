import { useState, type FormEvent } from 'react'
import { useAsk } from '../lib/useAsk'

export function QAPanel({ threadId }: { threadId: string }) {
  const { exchanges, pending, error, ask } = useAsk(threadId)
  const [question, setQuestion] = useState('')

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    const trimmed = question.trim()
    if (!trimmed) return
    setQuestion('')
    ask(trimmed)
  }

  return (
    <div
      className="flex flex-col gap-4 rounded-2xl border p-6"
      style={{ borderColor: 'var(--border)', background: 'var(--surface)' }}
    >
      <h2 className="text-sm font-semibold" style={{ color: 'var(--text-muted)' }}>
        Ask a follow-up
      </h2>

      {exchanges.map((exchange, i) => (
        <div key={i} className="flex flex-col gap-1.5 text-sm">
          <p className="font-medium">{exchange.question}</p>
          <p style={{ color: 'var(--text-muted)' }}>{exchange.answer}</p>
        </div>
      ))}

      {error && <p style={{ color: 'var(--danger)' }}>{error}</p>}

      <form onSubmit={handleSubmit} className="flex gap-2">
        <input
          className="field"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="e.g. what's the weather tomorrow?"
          disabled={pending}
        />
        <button
          type="submit"
          disabled={pending || !question.trim()}
          className="shrink-0 rounded-xl px-4 py-2 text-sm font-medium text-white disabled:cursor-not-allowed disabled:opacity-50"
          style={{ background: 'var(--accent)' }}
        >
          {pending ? '…' : 'Ask'}
        </button>
      </form>
    </div>
  )
}
