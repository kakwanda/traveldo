/**
 * Send a message and receive a streamed response via SSE.
 * @param {string} message
 * @param {string} sessionId
 * @param {function} onToken  - called with each text token
 * @param {function} onDone   - called when stream is complete
 * @param {function} onError  - called with error message string
 * @returns {function} abort - call to cancel the request
 */
export function streamChat(message, sessionId, { onToken, onDone, onError }) {
  const controller = new AbortController()

  fetch('/api/chat/stream', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message, session_id: sessionId }),
    signal: controller.signal,
  })
    .then(async (res) => {
      if (!res.ok) {
        const text = await res.text()
        onError?.(`Server error ${res.status}: ${text}`)
        return
      }

      const reader = res.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ''

      while (true) {
        const { done, value } = await reader.read()
        if (done) break

        buffer += decoder.decode(value, { stream: true })
        const lines = buffer.split('\n')
        buffer = lines.pop() // keep incomplete line in buffer

        for (const line of lines) {
          if (!line.startsWith('data: ')) continue
          try {
            const chunk = JSON.parse(line.slice(6))
            if (chunk.type === 'token') onToken?.(chunk.content)
            if (chunk.type === 'done') onDone?.()
            if (chunk.type === 'error') onError?.(chunk.content)
          } catch {
            // malformed chunk — skip
          }
        }
      }
    })
    .catch((err) => {
      if (err.name !== 'AbortError') {
        onError?.(err.message ?? 'Network error')
      }
    })

  return () => controller.abort()
}
