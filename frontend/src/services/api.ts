import type { Skill, ChatRequest } from '../types'

const API_BASE = '/api'

export const skillApi = {
  getSkills: async (): Promise<Skill[]> => {
    const res = await fetch(`${API_BASE}/skills`)
    return res.json()
  },

  importSkill: async (url: string, name?: string): Promise<Skill> => {
    const res = await fetch(`${API_BASE}/skills/import`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ url, name })
    })
    if (!res.ok) throw new Error('Failed to import skill')
    return res.json()
  },

  addLocalSkill: async (name: string, content: string): Promise<Skill> => {
    const res = await fetch(`${API_BASE}/skills/local`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name, content })
    })
    if (!res.ok) throw new Error('Failed to add skill')
    return res.json()
  },

  deleteSkill: async (name: string): Promise<void> => {
    const res = await fetch(`${API_BASE}/skills/${name}`, {
      method: 'DELETE'
    })
    if (!res.ok) throw new Error('Failed to delete skill')
  }
}

export interface ThoughtEvent {
  type: string
  message?: string
  content?: any
  error?: string
  area: 'thought'
}

export interface ContentEvent {
  type: 'content'
  content: string
  area: 'content'
}

export type ChatEvent = ThoughtEvent | ContentEvent

export interface Session {
  id: string
  title: string
  timestamp: number
  messages: Array<{ role: string; content: string }>
}

export interface SessionsResponse {
  sessions: Session[]
  total: number
  limit: number
  offset: number
}

export const chatApi = {
  streamChat: async (
    request: ChatRequest,
    onEvent: (event: ChatEvent) => void,
    onError: (error: string) => void
  ): Promise<void> => {
    try {
      const res = await fetch(`${API_BASE}/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(request)
      })

      if (!res.ok) {
        throw new Error('Chat request failed')
      }

      const reader = res.body?.getReader()
      if (!reader) throw new Error('No response body')

      const decoder = new TextDecoder()
      let buffer = ''

      while (true) {
        const { done, value } = await reader.read()
        if (done) break

        buffer += decoder.decode(value, { stream: true })
        const lines = buffer.split('\n')
        buffer = lines.pop() || ''

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            const data = line.slice(6)
            if (data.trim() === '[DONE]') return

            try {
              const parsed = JSON.parse(data)
              if (parsed.area) {
                onEvent(parsed as ChatEvent)
              } else if (parsed.error) {
                onError(parsed.error)
              } else if (parsed.content) {
                onEvent({
                  type: 'content',
                  content: parsed.content,
                  area: 'content'
                })
              }
            } catch (e) {
              console.error('Error parsing SSE event:', e)
            }
          }
        }
      }
    } catch (error) {
      onError(error instanceof Error ? error.message : 'Unknown error')
    }
  },

  getSessions: async (limit: number = 10, offset: number = 0): Promise<SessionsResponse> => {
    const res = await fetch(`${API_BASE}/chat/history/sessions?limit=${limit}&offset=${offset}`)
    if (!res.ok) throw new Error('Failed to get sessions')
    return res.json()
  },

  deleteSession: async (sessionId: string): Promise<void> => {
    const res = await fetch(`${API_BASE}/chat/history/${sessionId}`, {
      method: 'DELETE'
    })
    if (!res.ok) throw new Error('Failed to delete session')
  }
}