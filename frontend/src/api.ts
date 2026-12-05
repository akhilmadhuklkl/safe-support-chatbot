import type { ChatResponse } from './types'

const API_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'

export async function sendMessage(message: string, conversationId: string): Promise<ChatResponse> {
  const response = await fetch(`${API_URL}/chat/stream`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message, conversation_id: conversationId }),
  })
  if (!response.ok) throw new Error('The support service returned an error.')
  if (!response.body) throw new Error('Streaming is not available.')
  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  let payload = ''
  while (true) {
    const { value, done } = await reader.read()
    buffer += decoder.decode(value ?? new Uint8Array(), { stream: !done })
    const events = buffer.split('\n\n')
    buffer = events.pop() ?? ''
    for (const event of events) {
      const line = event.split('\n').find(item => item.startsWith('data: '))
      if (line) {
        const data = line.slice(6)
        if (data === '[DONE]') continue
        payload += data
      }
    }
    if (done) break
  }
  return JSON.parse(payload) as ChatResponse
}

export async function sendFeedback(requestId: string, rating: 1 | -1): Promise<void> {
  await fetch(`${API_URL}/feedback`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ request_id: requestId, rating }) })
}

export async function getHealth(): Promise<boolean> {
  try { return (await fetch(`${API_URL}/health`)).ok } catch { return false }
}
