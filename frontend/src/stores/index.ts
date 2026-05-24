import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import type { ChatMessage } from '../types'

export interface ChatSession {
  id: string
  title: string
  timestamp: number
  messages: ChatMessage[]
}

interface ChatState {
  messages: ChatMessage[]
  currentSessionId: string | null
  addMessage: (message: ChatMessage) => void
  clearMessages: () => void
  setCurrentSession: (sessionId: string | null) => void
  loadSession: (session: ChatSession) => void
}

interface HistoryState {
  sessions: ChatSession[]
  addSession: (session: Omit<ChatSession, 'id' | 'timestamp'>) => void
  deleteSession: (sessionId: string) => void
  updateSession: (sessionId: string, updates: Partial<ChatSession>) => void
  clearAllSessions: () => void
}

export const useChatStore = create<ChatState>((set) => ({
  messages: [],
  currentSessionId: null,
  addMessage: (message) =>
    set((state) => ({
      messages: [...state.messages, message]
    })),
  clearMessages: () => set({ messages: [] }),
  setCurrentSession: (sessionId) => set({ currentSessionId: sessionId }),
  loadSession: (session) =>
    set({
      messages: session.messages,
      currentSessionId: session.id
    })
}))

export const useHistoryStore = create<HistoryState>()(
  persist(
    (set) => ({
      sessions: [],
      addSession: (sessionData) =>
        set((state) => {
          const newSession: ChatSession = {
            ...sessionData,
            id: Date.now().toString(),
            timestamp: Date.now()
          }
          const updatedSessions = [newSession, ...state.sessions].slice(0, 100)
          return { sessions: updatedSessions }
        }),
      deleteSession: (sessionId) =>
        set((state) => ({
          sessions: state.sessions.filter((s) => s.id !== sessionId)
        })),
      updateSession: (sessionId, updates) =>
        set((state) => ({
          sessions: state.sessions.map((s) =>
            s.id === sessionId ? { ...s, ...updates, timestamp: Date.now() } : s
          )
        })),
      clearAllSessions: () => set({ sessions: [] })
    }),
    {
      name: 'ai-partner-history',
      partialize: (state) => ({ sessions: state.sessions })
    }
  )
)
