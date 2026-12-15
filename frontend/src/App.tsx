import { useState } from 'react'
import { BriefForm } from './components/BriefForm'
import { BriefView } from './components/BriefView'
import { LoginScreen } from './components/LoginScreen'
import { useBriefGeneration } from './lib/useBriefGeneration'
import type { BriefRequest } from './lib/types'

const USER_NAME_KEY = 'daily-brief-user-name'

export default function App() {
  const [userName, setUserName] = useState(() => localStorage.getItem(USER_NAME_KEY))
  const { status, ranking, briefText, flagged, threadId, error, generate } = useBriefGeneration()

  if (!userName) {
    return (
      <LoginScreen
        onLogin={(name) => {
          localStorage.setItem(USER_NAME_KEY, name)
          setUserName(name)
        }}
      />
    )
  }

  function handleSubmit(request: Omit<BriefRequest, 'user_name'>) {
    generate({ ...request, user_name: userName ?? undefined })
  }

  return (
    <main className="mx-auto flex max-w-2xl flex-col gap-6 px-4 py-10 sm:py-16">
      <header className="flex flex-col gap-1">
        <h1 className="text-2xl font-semibold">Daily Brief</h1>
        <p style={{ color: 'var(--text-muted)' }}>
          Weather, news and your calendar — ranked and summarized for today.
        </p>
      </header>

      <BriefForm userName={userName} disabled={status === 'streaming'} onSubmit={handleSubmit} />
      <BriefView
        status={status}
        ranking={ranking}
        briefText={briefText}
        flagged={flagged}
        threadId={threadId}
        error={error}
      />
    </main>
  )
}
