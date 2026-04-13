import { describe, it, expect, vi, beforeEach } from 'vitest'
import { renderHook, act, waitFor } from '@testing-library/react'
import { useChat } from '../../hooks/useChat'

// Mock the streamChat module before the hook imports it
vi.mock('../../api/chat', () => ({
  streamChat: vi.fn(),
}))

import { streamChat } from '../../api/chat'

// ── Helpers ───────────────────────────────────────────────────────────────────

function simulateStream(tokens, { error } = {}) {
  streamChat.mockImplementation((_msg, _sessId, { onToken, onDone, onError }) => {
    Promise.resolve().then(async () => {
      if (error) {
        onError?.(error)
        return
      }
      for (const token of tokens) {
        onToken?.(token)
      }
      onDone?.()
    })
    return vi.fn() // abort function
  })
}

// ── Tests ─────────────────────────────────────────────────────────────────────

describe('useChat', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    streamChat.mockReturnValue(vi.fn())
  })

  it('starts with a welcome message', () => {
    const { result } = renderHook(() => useChat())
    expect(result.current.messages).toHaveLength(1)
    expect(result.current.messages[0].role).toBe('assistant')
    expect(result.current.messages[0].id).toBe('welcome')
  })

  it('is not streaming initially', () => {
    const { result } = renderHook(() => useChat())
    expect(result.current.isStreaming).toBe(false)
  })

  it('has no error initially', () => {
    const { result } = renderHook(() => useChat())
    expect(result.current.error).toBeNull()
  })

  it('adds user message immediately on sendMessage', () => {
    const { result } = renderHook(() => useChat())
    act(() => result.current.sendMessage('Take me to Japan'))

    const msgs = result.current.messages
    const userMsg = msgs.find((m) => m.role === 'user')
    expect(userMsg).toBeDefined()
    expect(userMsg.content).toBe('Take me to Japan')
  })

  it('trims whitespace from user message', () => {
    const { result } = renderHook(() => useChat())
    act(() => result.current.sendMessage('  hello  '))

    const userMsg = result.current.messages.find((m) => m.role === 'user')
    expect(userMsg.content).toBe('hello')
  })

  it('adds empty assistant placeholder while streaming', () => {
    const { result } = renderHook(() => useChat())
    act(() => result.current.sendMessage('Japan trip'))

    const msgs = result.current.messages
    const assistantMsg = msgs.find((m) => m.role === 'assistant' && m.id !== 'welcome')
    expect(assistantMsg).toBeDefined()
    expect(assistantMsg.streaming).toBe(true)
  })

  it('sets isStreaming to true while waiting for response', () => {
    const { result } = renderHook(() => useChat())
    act(() => result.current.sendMessage('Japan trip'))
    expect(result.current.isStreaming).toBe(true)
  })

  it('appends tokens to the assistant message as they arrive', async () => {
    simulateStream(['Day ', '1: ', 'Tokyo'])
    const { result } = renderHook(() => useChat())

    act(() => result.current.sendMessage('Japan trip'))

    await waitFor(() => {
      const assistantMsg = result.current.messages.find(
        (m) => m.role === 'assistant' && m.id !== 'welcome',
      )
      expect(assistantMsg?.content).toBe('Day 1: Tokyo')
    })
  })

  it('marks streaming as false after done event', async () => {
    simulateStream(['Hello'])
    const { result } = renderHook(() => useChat())
    act(() => result.current.sendMessage('Hi'))

    await waitFor(() => expect(result.current.isStreaming).toBe(false))
  })

  it('marks assistant message streaming=false after done', async () => {
    simulateStream(['content'])
    const { result } = renderHook(() => useChat())
    act(() => result.current.sendMessage('Hi'))

    await waitFor(() => {
      const assistant = result.current.messages.find(
        (m) => m.role === 'assistant' && m.id !== 'welcome',
      )
      expect(assistant?.streaming).toBe(false)
    })
  })

  it('sets error state on stream error', async () => {
    simulateStream([], { error: 'Network failure' })
    const { result } = renderHook(() => useChat())
    act(() => result.current.sendMessage('Hi'))

    await waitFor(() => expect(result.current.error).toBe('Network failure'))
  })

  it('marks assistant message as error on failure', async () => {
    simulateStream([], { error: 'Timeout' })
    const { result } = renderHook(() => useChat())
    act(() => result.current.sendMessage('Hi'))

    await waitFor(() => {
      const assistant = result.current.messages.find(
        (m) => m.role === 'assistant' && m.id !== 'welcome',
      )
      expect(assistant?.isError).toBe(true)
    })
  })

  it('ignores sendMessage when already streaming', () => {
    const { result } = renderHook(() => useChat())
    act(() => result.current.sendMessage('First'))
    act(() => result.current.sendMessage('Second'))

    // Only one additional user message should exist (beyond welcome)
    const userMessages = result.current.messages.filter((m) => m.role === 'user')
    expect(userMessages).toHaveLength(1)
  })

  it('ignores sendMessage when text is empty', () => {
    const { result } = renderHook(() => useChat())
    act(() => result.current.sendMessage(''))
    expect(result.current.messages).toHaveLength(1) // only welcome
    expect(streamChat).not.toHaveBeenCalled()
  })

  it('ignores sendMessage when text is only whitespace', () => {
    const { result } = renderHook(() => useChat())
    act(() => result.current.sendMessage('   '))
    expect(streamChat).not.toHaveBeenCalled()
  })

  it('resetSession restores initial state', async () => {
    simulateStream(['Some text'])
    const { result } = renderHook(() => useChat())
    act(() => result.current.sendMessage('Japan'))
    await waitFor(() => expect(result.current.isStreaming).toBe(false))

    act(() => result.current.resetSession())

    expect(result.current.messages).toHaveLength(1)
    expect(result.current.messages[0].id).toBe('welcome')
    expect(result.current.isStreaming).toBe(false)
    expect(result.current.error).toBeNull()
  })

  it('resetSession generates a new session id (different streamChat calls)', async () => {
    simulateStream(['text'])
    const { result } = renderHook(() => useChat())

    act(() => result.current.sendMessage('First session'))
    await waitFor(() => expect(result.current.isStreaming).toBe(false))

    act(() => result.current.resetSession())
    simulateStream(['text2'])
    act(() => result.current.sendMessage('Second session'))

    const firstSessionId = streamChat.mock.calls[0][1]
    const secondSessionId = streamChat.mock.calls[1][1]
    expect(firstSessionId).not.toBe(secondSessionId)
  })
})
