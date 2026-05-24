export interface ChatMessage {
  role: 'user' | 'assistant' | 'system'
  content: string
}

export interface Skill {
  name: string
  description: string
  enabled: boolean
}

export interface ChatRequest {
  messages: ChatMessage[]
  user_input: string
  model?: string
  temperature?: number
  max_tokens?: number
  sessionId?: string
}
