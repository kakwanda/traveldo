import { useState, useCallback, useRef, useEffect } from 'react'
import { streamChat } from '../api/chat'

function generateSessionId() {
  return `session_${Date.now()}_${Math.random().toString(36).slice(2, 9)}`
}

const WELCOME_MESSAGE = {
  id: 'welcome',
  role: 'assistant',
  content:
    'Welcome to Traveldo. Tell me where you want to go — or describe your ideal trip — and I\'ll build you a personalized itinerary.\n\nExamples:\n  "2 weeks in Japan, love food and hiking"\n  "Weekend in NYC for a first-timer"\n  "Budget road trip through the American Southwest"',
  timestamp: new Date(),
}

export function useChat() {
  const [messages, setMessages] = useState([WELCOME_MESSAGE])
  const [isStreaming, setIsStreaming] = useState(false)
  const [error, setError] = useState(null)
  const sessionId = useRef(generateSessionId())
  const abortRef = useRef(null)

  useEffect(() => {
    return () => abortRef.current?.()
  }, [])

  const sendMessage = useCallback((text) => {
    if (!text.trim() || isStreaming) return

    setError(null)

    const userMsg = {
      id: `user_${Date.now()}`,
      role: 'user',
      content: text.trim(),
      timestamp: new Date(),
    }

    const assistantId = `assistant_${Date.now()}`
    const assistantMsg = {
      id: assistantId,
      role: 'assistant',
      content: '',
      timestamp: new Date(),
      streaming: true,
    }

    setMessages((prev) => [...prev, userMsg, assistantMsg])
    setIsStreaming(true)

    abortRef.current = streamChat(text.trim(), sessionId.current, {
      onToken(token) {
        setMessages((prev) =>
          prev.map((m) =>
            m.id === assistantId ? { ...m, content: m.content + token } : m,
          ),
        )
      },
      onDone() {
        setMessages((prev) =>
          prev.map((m) =>
            m.id === assistantId ? { ...m, streaming: false } : m,
          ),
        )
        setIsStreaming(false)
      },
      onError(errMsg) {
        setMessages((prev) =>
          prev.map((m) =>
            m.id === assistantId
              ? { ...m, content: `Error: ${errMsg}`, streaming: false, isError: true }
              : m,
          ),
        )
        setIsStreaming(false)
        setError(errMsg)
      },
    })
  }, [isStreaming])

  const resetSession = useCallback(() => {
    abortRef.current?.()
    sessionId.current = generateSessionId()
    setMessages([WELCOME_MESSAGE])
    setIsStreaming(false)
    setError(null)
  }, [])

  return { messages, isStreaming, error, sendMessage, resetSession }
}
