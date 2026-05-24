import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { useChatStore } from '../../stores'
import { chatApi, type Session } from '../../services/api'

export function HistoryPage() {
  const navigate = useNavigate()
  const [searchTerm, setSearchTerm] = useState('')
  const [sessions, setSessions] = useState<Session[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [pagination, setPagination] = useState({
    limit: 10,
    offset: 0,
    total: 0
  })
  const { loadSession, setCurrentSession } = useChatStore()

  const loadSessions = async (limit: number = 10, offset: number = 0) => {
    setLoading(true)
    setError(null)
    try {
      const response = await chatApi.getSessions(limit, offset)
      setSessions(response.sessions)
      setPagination({
        limit: response.limit,
        offset: response.offset,
        total: response.total
      })
    } catch (err) {
      setError('Failed to load conversation history')
      console.error('Error loading sessions:', err)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadSessions()
  }, [])

  const handleLoadSession = (session: Session) => {
    // 转换类型以匹配 ChatSession
    const chatSession: any = {
      ...session,
      messages: session.messages.map(msg => ({
        ...msg,
        role: msg.role as 'user' | 'assistant' | 'system'
      }))
    }
    loadSession(chatSession)
    setCurrentSession(session.id)
    // 导航到聊天页面
    navigate('/')
  }

  const handleDeleteSession = async (sessionId: string) => {
    try {
      await chatApi.deleteSession(sessionId)
      await loadSessions(pagination.limit, pagination.offset)
    } catch (err) {
      setError('Failed to delete session')
      console.error('Error deleting session:', err)
    }
  }

  const handleClearAllSessions = async () => {
    if (window.confirm('Are you sure you want to delete all conversations?')) {
      try {
        for (const session of sessions) {
          await chatApi.deleteSession(session.id)
        }
        await loadSessions()
      } catch (err) {
        setError('Failed to clear all sessions')
        console.error('Error clearing sessions:', err)
      }
    }
  }

  const handlePreviousPage = () => {
    if (pagination.offset > 0) {
      loadSessions(pagination.limit, pagination.offset - pagination.limit)
    }
  }

  const handleNextPage = () => {
    if (pagination.offset + pagination.limit < pagination.total) {
      loadSessions(pagination.limit, pagination.offset + pagination.limit)
    }
  }

  const filteredSessions = sessions.filter((session) =>
    session.title.toLowerCase().includes(searchTerm.toLowerCase())
  )

  const formatDate = (timestamp: number) => {
    // 转换秒级时间戳为毫秒级
    const timestampMs = timestamp * 1000
    return new Date(timestampMs).toLocaleString('zh-CN', {
      year: 'numeric',
      month: '2-digit',
      day: '2-digit',
      hour: '2-digit',
      minute: '2-digit'
    })
  }

  return (
    <div className="history-container">
      <header className="history-header">
        <h1>Conversation History</h1>
        <div className="history-actions">
          <input
            type="text"
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            placeholder="Search conversations..."
            className="history-search"
          />
          <button onClick={handleClearAllSessions} className="clear-button">
            Clear All
          </button>
        </div>
      </header>

      {loading ? (
        <div className="history-loading">
          <p>Loading conversations...</p>
        </div>
      ) : error ? (
        <div className="history-error">
          <p>{error}</p>
          <button onClick={() => loadSessions()} className="retry-button">
            Retry
          </button>
        </div>
      ) : (
        <>
          <div className="history-list">
            {filteredSessions.length === 0 ? (
              <div className="history-empty">
                <p>No conversation history yet</p>
                <p>Start a new chat to create a history entry</p>
              </div>
            ) : (
              filteredSessions.map((session) => (
                <div key={session.id} className="history-item">
                  <div 
                    className="history-item-content"
                    onClick={() => handleLoadSession(session)}
                  >
                    <div className="history-item-title">{session.title}</div>
                    <div className="history-item-meta">
                      <span className="history-item-date">
                        {formatDate(session.timestamp)}
                      </span>
                      <span className="history-item-messages">
                        {session.messages.length} messages
                      </span>
                    </div>
                  </div>
                  <button
                    className="history-item-delete"
                    onClick={() => handleDeleteSession(session.id)}
                    aria-label="Delete conversation"
                  >
                    🗑️
                  </button>
                </div>
              ))
            )}
          </div>

          {pagination.total > pagination.limit && (
            <div className="history-pagination">
              <button 
                onClick={handlePreviousPage}
                disabled={pagination.offset === 0}
                className="pagination-button"
              >
                Previous
              </button>
              <span className="pagination-info">
                {pagination.offset + 1} - {Math.min(pagination.offset + pagination.limit, pagination.total)} of {pagination.total}
              </span>
              <button 
                onClick={handleNextPage}
                disabled={pagination.offset + pagination.limit >= pagination.total}
                className="pagination-button"
              >
                Next
              </button>
            </div>
          )}
        </>
      )}
    </div>
  )
}
