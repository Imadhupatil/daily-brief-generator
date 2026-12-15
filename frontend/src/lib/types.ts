export interface BriefRequest {
  user_name?: string
  location: { city: string } | { lat: number; lon: number }
  timezone?: string
  interests: string[]
  tone: string
  calendar_events?: Array<Record<string, unknown>>
}

export interface RankedItem {
  category: string
  item: string
  priority: number
  reason: string
}

export interface RankingEventData {
  ranking: { ranking: RankedItem[] }
}

export interface DonePayload {
  thread_id: string
  brief?: string
  answer?: string
}

export interface FlaggedPayload {
  text: string
}

export interface ErrorPayload {
  text: string
}

export interface QAExchange {
  question: string
  answer: string
}
