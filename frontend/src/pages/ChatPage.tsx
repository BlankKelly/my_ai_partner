import { useState, useRef, useEffect } from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { useChatStore, useHistoryStore } from '../stores'
import { chatApi, type ChatEvent } from '../services/api'
import { CodeBlock } from '../components/CodeBlock'
import type { ChatMessage } from '../types'

// 生成唯一的sessionId
const generateSessionId = (): string => {
  return `session_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`
}

export function ChatPage() {
  const [input, setInput] = useState('')
  const [isStreaming, setIsStreaming] = useState(false)
  const [streamingContent, setStreamingContent] = useState('')
  const [thoughts, setThoughts] = useState<Array<{type: string, content: string}>>([])
  const [isThoughtsCollapsed, setIsThoughtsCollapsed] = useState(true)
  const [sessionId, setSessionId] = useState<string>(generateSessionId())
  const messagesEndRef = useRef<HTMLDivElement>(null)
  
  const { messages, addMessage, clearMessages, currentSessionId, setCurrentSession } = useChatStore()
  const { addSession, updateSession } = useHistoryStore()
  
  // 组件挂载时生成新的sessionId
  useEffect(() => {
    setSessionId(generateSessionId())
  }, [])

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }

  useEffect(() => {
    scrollToBottom()
  }, [messages, streamingContent, thoughts])

  const getThoughtText = (event: ChatEvent): string => {
    if ('message' in event && event.message) {
      return event.message
    }
    if ('content' in event && typeof event.content === 'string') {
      return event.content
    }
    if ('content' in event && event.content.message) {
      return event.content.message
    }
    if ('content' in event && event.content.description) {
      return event.content.description
    }
    if ('error' in event && event.error) {
      return event.error
    }
    return JSON.stringify(event.content || event)
  }

  const getThoughtIcon = (type: string): string => {
    switch (type) {
      case 'thinking':
        return '🤔'
      case 'task_analysis':
        return '📋'
      case 'subtask_start':
        return '🚀'
      case 'subtask_progress':
        return '🔄'
      case 'subtask_complete':
        return '✅'
      case 'checking_completion':
        return '✓'
      case 'completion_status':
        return '📊'
      case 'iterating':
        return '🔁'
      case 'error':
        return '❌'
      case 'done':
        return '🎉'
      default:
        return '💭'
    }
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!input.trim() || isStreaming) return

    const userMessage: ChatMessage = { role: 'user', content: input }
    addMessage(userMessage)
    setInput('')
    setIsStreaming(true)
    setStreamingContent('')
    setThoughts([])

    const allMessages = [...messages, userMessage]
    const sessionTitle = input.length > 50 ? input.substring(0, 50) + '...' : input

    if (!currentSessionId) {
      addSession({ title: sessionTitle, messages: allMessages })
    } else {
      updateSession(currentSessionId, { messages: allMessages })
    }

    let finalContent = ''

    await chatApi.streamChat(
      { user_input: input, sessionId, messages: [userMessage] },
      (event) => {
        if (event.area === 'thought') {
          setThoughts(prev => [...prev, {
            type: event.type,
            content: getThoughtText(event)
          }])
        } else if (event.area === 'content' && event.content) {
          finalContent += event.content
          setStreamingContent(finalContent)
        }
      },
      (error) => {
        console.error('Chat error:', error)
        setThoughts(prev => [...prev, {
          type: 'error',
          content: error
        }])
        finalContent += `\n\n**Error:** ${error}`
        setStreamingContent(finalContent)
      }
    )

    if (finalContent) {
      const assistantMessage: ChatMessage = { role: 'assistant', content: finalContent }
      addMessage(assistantMessage)
      
      if (currentSessionId) {
        updateSession(currentSessionId, {
          messages: [...allMessages, assistantMessage]
        })
      }
    }
    setIsStreaming(false)
    setStreamingContent('')
    setThoughts([])
  }

  const quickPrompts = [
    { title: '帮我写作', description: '生成各类文章、邮件、报告等', emoji: '📝' },
    { title: '图像生成', description: '根据描述创建图像', emoji: '🖼️' },
    { title: 'AI 搜索', description: '智能搜索信息', emoji: '🔍' },
    { title: 'PDF 文档', description: '解析和处理PDF文件', emoji: '📄' },
    { title: '翻译', description: '多语言翻译', emoji: '🌐' },
    { title: '网页摘要', description: '提取网页关键信息', emoji: '📋' }
  ]

  const handleQuickPrompt = (prompt: string) => {
    setInput(prompt)
  }

  return (
    <div className="chat-page">
      <header className="chat-header">
        <div className="header-left">
          <button className="menu-btn" onClick={() => {}}>
            ☰
          </button>
        </div>
        <div className="header-center">
          <h1>My AI Brother</h1>
        </div>
        <div className="header-right">
          <button className="new-chat-btn" onClick={() => {
            clearMessages()
            setCurrentSession(null)
            setSessionId(generateSessionId())
          }}>
            <span>+</span> New Chat
          </button>
        </div>
      </header>

      <div className="chat-messages-wrapper">
        <div className="chat-messages">
          {messages.length === 0 && (
            <div className="welcome-section">
              <div className="welcome-icon">🤖</div>
              <h2>My AI Brother</h2>
              <p>我是你的智能助手，可以帮你完成各种任务</p>
              <div className="quick-prompts">
                {quickPrompts.map((item, index) => (
                  <div key={index} className="quick-prompt-item" onClick={() => handleQuickPrompt(item.title)}>
                    <h3><span className="prompt-emoji">{item.emoji}</span> {item.title}</h3>
                    <p>{item.description}</p>
                  </div>
                ))}
              </div>
            </div>
          )}
          
          {messages.map((msg, idx) => (
            <div key={idx} className={`message ${msg.role}`}>
              <div className="message-avatar">
                {msg.role === 'user' ? '👤' : '🤖'}
              </div>
              <div className="message-bubble">
                <div className="message-content">
                  <ReactMarkdown
                    remarkPlugins={[remarkGfm]}
                    components={{
                      code({ className, children, ...props }) {
                        const match = /language-(\w+)/.exec(className || '')
                        const code = String(children).replace(/\n$/, '')
                        if (match) {
                          return <CodeBlock language={match[1]} code={code} />
                        }
                        return <code className={className} {...props}>{children}</code>
                      }
                    }}
                  >
                    {msg.content}
                  </ReactMarkdown>
                </div>
                {msg.role === 'assistant' && (
                  <div className="message-actions">
                    <button className="action-btn" title="复制">
                      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                        <rect x="9" y="9" width="13" height="13" rx="2" ry="2"></rect>
                        <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path>
                      </svg>
                    </button>
                    <button className="action-btn" title="重新生成">
                      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                        <polyline points="23 4 23 10 17 10"></polyline>
                        <path d="M20.49 15a9 9 0 1 1-2.12-9.36L23 10"></path>
                      </svg>
                    </button>
                  </div>
                )}
              </div>
            </div>
          ))}

          {thoughts.length > 0 && (
            <div className="message assistant">
              <div className="message-avatar">🤖</div>
              <div className="message-bubble">
                <div className="thought-area">
                  <h4 onClick={() => setIsThoughtsCollapsed(!isThoughtsCollapsed)} style={{cursor: 'pointer', userSelect: 'none'}}>
                    🤖 思考过程
                    <span style={{marginLeft: '0.5rem', fontSize: '0.8rem'}}>{isThoughtsCollapsed ? '▶' : '▼'}</span>
                  </h4>
                  {!isThoughtsCollapsed && (
                    <div className="thoughts-list">
                      {thoughts.map((thought, idx) => (
                        <div key={idx} className={`thought-item thought-${thought.type}`}>
                          <span className="thought-icon">{getThoughtIcon(thought.type)}</span>
                          <span className="thought-content">{thought.content}</span>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            </div>
          )}

          {streamingContent && (
            <div className="message assistant streaming">
              <div className="message-avatar">🤖</div>
              <div className="message-bubble">
                <div className="message-content">
                  <ReactMarkdown
                    remarkPlugins={[remarkGfm]}
                    components={{
                      code({ className, children, ...props }) {
                        const match = /language-(\w+)/.exec(className || '')
                        const code = String(children).replace(/\n$/, '')
                        if (match) {
                          return <CodeBlock language={match[1]} code={code} />
                        }
                        return <code className={className} {...props}>{children}</code>
                      }
                    }}
                  >
                    {streamingContent}
                  </ReactMarkdown>
                </div>
              </div>
            </div>
          )}

          <div ref={messagesEndRef} />
        </div>
      </div>

      <div className="chat-input-wrapper">
        <div className="chat-input-container">
          <form className="chat-input-form" onSubmit={handleSubmit}>
            <div className="input-container">
              <textarea
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder="输入消息..."
                disabled={isStreaming}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' && !e.shiftKey) {
                    e.preventDefault()
                    handleSubmit(e)
                  }
                }}
              />
              <button type="submit" disabled={isStreaming || !input.trim()} className="submit-btn">
                {isStreaming ? (
                  <span className="loading-dots">●●●</span>
                ) : (
                  <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                    <line x1="22" y1="2" x2="11" y2="13"></line>
                    <polygon points="22 2 15 22 11 13 2 9 22 2"></polygon>
                  </svg>
                )}
              </button>
            </div>
          </form>
        </div>
      </div>
    </div>
  )
}