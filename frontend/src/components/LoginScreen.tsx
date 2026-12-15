import { useState, type FormEvent } from 'react'

interface Props {
  onLogin: (name: string) => void
}

export function LoginScreen({ onLogin }: Props) {
  const [name, setName] = useState('')

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    const trimmed = name.trim()
    if (!trimmed) return
    onLogin(trimmed)
  }

  return (
    <main className="flex min-h-svh items-center justify-center px-4">
      <form
        onSubmit={handleSubmit}
        className="flex w-full max-w-sm flex-col gap-4 rounded-2xl border p-8 text-center shadow-[var(--shadow)]"
        style={{ borderColor: 'var(--border)', background: 'var(--surface)' }}
      >
        <div>
          <h1 className="text-xl font-semibold">Daily Brief</h1>
          <p className="mt-1 text-sm" style={{ color: 'var(--text-muted)' }}>
            What should we call you?
          </p>
        </div>

        <input
          className="field text-center"
          autoFocus
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder="Your name"
        />

        <button
          type="submit"
          disabled={!name.trim()}
          className="rounded-xl px-5 py-2.5 font-medium text-white transition disabled:cursor-not-allowed disabled:opacity-50"
          style={{ background: 'var(--accent)' }}
        >
          Continue
        </button>
      </form>
    </main>
  )
}
