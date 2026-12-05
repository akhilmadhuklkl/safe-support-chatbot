import type { ChatResponse } from './types'

const API_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'

export async function sendMessage(message: string, conversationId: string): Promise<ChatResponse> {
  const response = await fetch(`${API_URL}/chat`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message, conversation_id: conversationId }),
  })
  if (!response.ok) throw new Error('The support service returned an error.')
  return response.json() as Promise<ChatResponse>
}

export async function getHealth(): Promise<boolean> {
  try { return (await fetch(`${API_URL}/health`)).ok } catch { return false }
}
