import { useState, type FormEvent } from 'react'

interface Props {
  mode: 'generate' | 'ask'
  disabled?: boolean
  onGenerate: () => void
  onAsk: (question: string) => void
}

export function ChatComposer({ mode, disabled, onGenerate, onAsk }: Props) {
  const [question, setQuestion] = useState('')

  if (mode === 'generate') {
    return (
      <button
        type="button"
        onClick={onGenerate}
        disabled={disabled}
        className="rounded-xl px-5 py-3 font-medium text-white transition disabled:cursor-not-allowed disabled:opacity-50"
        style={{ background: 'var(--accent)' }}
      >
        {disabled ? 'Generating…' : '✦ Generate my brief'}
      </button>
    )
  }

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    const trimmed = question.trim()
    if (!trimmed) return
    setQuestion('')
    onAsk(trimmed)
  }

  return (
    <form onSubmit={handleSubmit} className="flex gap-2">
      <input
        className="field"
        value={question}
        onChange={(e) => setQuestion(e.target.value)}
        placeholder="Ask a follow-up — e.g. what's the weather tomorrow?"
        disabled={disabled}
      />
      <button
        type="submit"
        disabled={disabled || !question.trim()}
        className="shrink-0 rounded-xl px-4 py-2 text-sm font-medium text-white disabled:cursor-not-allowed disabled:opacity-50"
        style={{ background: 'var(--accent)' }}
      >
        Send
      </button>
    </form>
  )
}
