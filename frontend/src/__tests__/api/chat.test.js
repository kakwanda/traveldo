import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { streamChat } from '../../api/chat'

// ── Helpers ───────────────────────────────────────────────────────────────────

function makeReader(textChunks) {
  const encoder = new TextEncoder()
  let i = 0
  return {
    read: vi.fn().mockImplementation(() => {
      if (i >= textChunks.length) return Promise.resolve({ done: true, value: undefined })
      return Promise.resolve({ done: false, value: encoder.encode(textChunks[i++]) })
    }),
  }
}

function makeFetchOk(textChunks) {
  return vi.fn().mockResolvedValue({
    ok: true,
    body: { getReader: () => makeReader(textChunks) },
  })
}

// ── Tests ─────────────────────────────────────────────────────────────────────

describe('streamChat', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  afterEach(() => {
    delete global.fetch
  })

  it('returns an abort function', () => {
    global.fetch = makeFetchOk([])
    const result = streamChat('hello', 'sess-1', {})
    expect(typeof result).toBe('function')
  })

  it('calls POST /api/chat/stream with correct body', async () => {
    global.fetch = makeFetchOk([])
    streamChat('hello world', 'sess-abc', {})
    await new Promise((r) => setTimeout(r, 0))

    expect(global.fetch).toHaveBeenCalledWith(
      '/api/chat/stream',
      expect.objectContaining({
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: 'hello world', session_id: 'sess-abc' }),
      }),
    )
  })

  it('calls onToken for each token chunk', async () => {
    const chunks = [
      'data: {"type":"token","content":"Hello "}\n\n',
      'data: {"type":"token","content":"world"}\n\n',
      'data: {"type":"done","content":""}\n\n',
    ]
    global.fetch = makeFetchOk(chunks)

    const onToken = vi.fn()
    const onDone = vi.fn()
    streamChat('hi', 'sess-1', { onToken, onDone })

    await new Promise((r) => setTimeout(r, 50))

    expect(onToken).toHaveBeenCalledTimes(2)
    expect(onToken).toHaveBeenNthCalledWith(1, 'Hello ')
    expect(onToken).toHaveBeenNthCalledWith(2, 'world')
  })

  it('calls onDone when done event arrives', async () => {
    const chunks = ['data: {"type":"done","content":""}\n\n']
    global.fetch = makeFetchOk(chunks)

    const onDone = vi.fn()
    streamChat('hi', 'sess-1', { onDone })
    await new Promise((r) => setTimeout(r, 50))

    expect(onDone).toHaveBeenCalledTimes(1)
  })

  it('calls onError when error event arrives', async () => {
    const chunks = ['data: {"type":"error","content":"LLM failed"}\n\n']
    global.fetch = makeFetchOk(chunks)

    const onError = vi.fn()
    streamChat('hi', 'sess-1', { onError })
    await new Promise((r) => setTimeout(r, 50))

    expect(onError).toHaveBeenCalledWith('LLM failed')
  })

  it('calls onError on non-ok HTTP response', async () => {
    global.fetch = vi.fn().mockResolvedValue({
      ok: false,
      status: 500,
      text: vi.fn().mockResolvedValue('Internal Server Error'),
    })

    const onError = vi.fn()
    streamChat('hi', 'sess-1', { onError })
    await new Promise((r) => setTimeout(r, 50))

    expect(onError).toHaveBeenCalled()
    expect(onError.mock.calls[0][0]).toContain('500')
  })

  it('calls onError on network failure', async () => {
    global.fetch = vi.fn().mockRejectedValue(new TypeError('Network error'))

    const onError = vi.fn()
    streamChat('hi', 'sess-1', { onError })
    await new Promise((r) => setTimeout(r, 50))

    expect(onError).toHaveBeenCalledWith('Network error')
  })

  it('does not call onError when request is aborted', async () => {
    global.fetch = vi.fn().mockRejectedValue(
      Object.assign(new Error('aborted'), { name: 'AbortError' }),
    )

    const onError = vi.fn()
    const abort = streamChat('hi', 'sess-1', { onError })
    abort()
    await new Promise((r) => setTimeout(r, 50))

    expect(onError).not.toHaveBeenCalled()
  })

  it('silently skips malformed SSE data lines', async () => {
    const chunks = [
      'data: not-valid-json\n\n',
      'data: {"type":"done","content":""}\n\n',
    ]
    global.fetch = makeFetchOk(chunks)

    const onDone = vi.fn()
    const onError = vi.fn()
    streamChat('hi', 'sess-1', { onDone, onError })
    await new Promise((r) => setTimeout(r, 50))

    expect(onDone).toHaveBeenCalled()
    expect(onError).not.toHaveBeenCalled()
  })

  it('skips lines that do not start with "data: "', async () => {
    const chunks = [
      ': this is a comment\n\nevent: ping\n\ndata: {"type":"done","content":""}\n\n',
    ]
    global.fetch = makeFetchOk(chunks)

    const onToken = vi.fn()
    const onDone = vi.fn()
    streamChat('hi', 'sess-1', { onToken, onDone })
    await new Promise((r) => setTimeout(r, 50))

    expect(onToken).not.toHaveBeenCalled()
    expect(onDone).toHaveBeenCalled()
  })
})
