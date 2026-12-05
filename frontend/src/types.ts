export type Source = { title: string; url: string | null }

export type ChatResponse = {
  request_id: string | null
  answer: string
  sources: Source[]
  confidence: number
  should_handoff: boolean
  handoff_reason: string | null
  handoff_summary: Record<string, string> | null
}
