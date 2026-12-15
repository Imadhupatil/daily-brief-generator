import { useEffect, useMemo, useRef, useState } from 'react'
import { ChatComposer } from './components/ChatComposer'
import { ChatThread, type ChatMessage } from './components/ChatThread'
import { LoginScreen } from './components/LoginScreen'
import { DEFAULT_CITY, SettingsBar, type Settings } from './components/SettingsBar'
import { useAsk } from './lib/useAsk'
import { useBriefGeneration } from './lib/useBriefGeneration'
import { useGeolocation } from './lib/useGeolocation'

const USER_NAME_KEY = 'daily-brief-user-name'

export default function App() {
  const [userName, setUserName] = useState(() => localStorage.getItem(USER_NAME_KEY))
  const [settings, setSettings] = useState<Settings>({
    city: DEFAULT_CITY,
    interests: 'technology, business',
    tone: 'professional',
  })
  const { coords, status: geoStatus } = useGeolocation()
  const brief = useBriefGeneration()
  const qa = useAsk(brief.threadId)
  const [lastQuestion, setLastQuestion] = useState('')

  const messages = useMemo(() => buildMessages(brief, qa, lastQuestion), [brief, qa, lastQuestion])

  const threadEndRef = useRef<HTMLDivElement>(null)
  useEffect(() => {
    threadEndRef.current?.scrollIntoView({ block: 'end' })
  }, [messages])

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

  function handleGenerate() {
    const location = geoStatus === 'granted' && coords ? coords : { city: settings.city.trim() }
    brief.generate({
      location,
      timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
      interests: settings.interests
        .split(',')
        .map((i) => i.trim())
        .filter(Boolean),
      tone: settings.tone,
      user_name: userName ?? undefined,
    })
  }

  function handleAsk(question: string) {
    setLastQuestion(question)
    qa.ask(question)
  }

  const settingsLocked = brief.status !== 'idle' && brief.status !== 'error'

  return (
    <main className="mx-auto flex h-screen max-w-2xl flex-col gap-4 px-4 py-6 sm:py-10">
      <header className="flex flex-col gap-1">
        <h1 className="text-2xl font-semibold">Daily Brief</h1>
        <p style={{ color: 'var(--text-muted)' }}>Weather, news and your calendar — ranked and summarized for today.</p>
      </header>

      <SettingsBar settings={settings} onChange={setSettings} coords={coords} disabled={settingsLocked} />

      {messages.length > 0 && (
        <div
          data-testid="chat-thread-panel"
          className="flex-1 overflow-y-auto rounded-2xl border p-4"
          style={{ borderColor: 'var(--border)' }}
        >
          <ChatThread messages={messages} />
          <div ref={threadEndRef} />
        </div>
      )}

      {messages.length === 0 && (
        <p className="flex-1 text-sm" style={{ color: 'var(--text-muted)' }}>
          Hey {userName} — check your settings above, then hit "Generate my brief" below to get started.
        </p>
      )}

      <ChatComposer
        mode={brief.threadId ? 'ask' : 'generate'}
        disabled={brief.threadId ? qa.pending : brief.status === 'streaming'}
        onGenerate={handleGenerate}
        onAsk={handleAsk}
      />
    </main>
  )
}

function buildMessages(
  brief: ReturnType<typeof useBriefGeneration>,
  qa: ReturnType<typeof useAsk>,
  lastQuestion: string,
): ChatMessage[] {
  const messages: ChatMessage[] = []

  if (brief.status === 'idle') return messages

  messages.push({ id: 'brief-request', role: 'user', content: 'Generate my brief for today.' })

  const waitingOnRanking = brief.status === 'streaming' && brief.ranking.length === 0
  const rankedButNotWritingYet = brief.status === 'streaming' && brief.ranking.length > 0 && !brief.briefText

  let briefContent = brief.briefText
  if (waitingOnRanking) briefContent = 'Fetching weather, news & calendar…'
  else if (rankedButNotWritingYet) briefContent = 'Ranking priorities, writing your brief…'
  else if (brief.flagged) briefContent = brief.flagged
  else if (brief.error) briefContent = brief.error

  messages.push({
    id: 'brief-response',
    role: 'assistant',
    content: briefContent,
    pending: brief.status === 'streaming',
    isError: Boolean(brief.flagged || brief.error),
  })

  qa.exchanges.forEach((exchange, i) => {
    messages.push({ id: `qa-${i}-q`, role: 'user', content: exchange.question })
    messages.push({ id: `qa-${i}-a`, role: 'assistant', content: exchange.answer })
  })

  if (qa.pending) {
    messages.push({ id: 'qa-pending-q', role: 'user', content: lastQuestion })
    messages.push({
      id: 'qa-pending-a',
      role: 'assistant',
      content: qa.error ?? qa.streamingAnswer,
      pending: true,
      isError: Boolean(qa.error),
    })
  }

  return messages
}
