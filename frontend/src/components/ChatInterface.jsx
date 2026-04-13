import { useEffect, useRef } from 'react'
import { useChat } from '../hooks/useChat'
import MessageBubble from './MessageBubble'
import InputBar from './InputBar'
import TypingIndicator from './TypingIndicator'
import styles from './ChatInterface.module.css'

const BANNER = `
  ████████╗██████╗  █████╗ ██╗   ██╗███████╗██╗      ██████╗  ██████╗
  ╚══██╔══╝██╔══██╗██╔══██╗██║   ██║██╔════╝██║     ██╔══██╗██╔═══██╗
     ██║   ██████╔╝███████║██║   ██║█████╗  ██║     ██║  ██║██║   ██║
     ██║   ██╔══██╗██╔══██║╚██╗ ██╔╝██╔══╝  ██║     ██║  ██║██║   ██║
     ██║   ██║  ██║██║  ██║ ╚████╔╝ ███████╗███████╗╚██████╔╝╚██████╔╝
     ╚═╝   ╚═╝  ╚═╝╚═╝  ╚═╝  ╚═══╝  ╚══════╝╚══════╝ ╚═════╝  ╚═════╝
`.trim()

export default function ChatInterface() {
  const { messages, isStreaming, sendMessage, resetSession } = useChat()
  const bottomRef = useRef(null)
  const listRef = useRef(null)

  // Scroll to bottom on new messages
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' })
  }, [messages])

  return (
    <div className={styles.shell}>
      {/* ── Window chrome ─────────────────────────────────────────────────── */}
      <header className={styles.titlebar} role="banner">
        <div className={styles.dots} aria-hidden="true">
          <span className={styles.dot} style={{ background: '#ef4444' }} />
          <span className={styles.dot} style={{ background: '#f59e0b' }} />
          <span className={styles.dot} style={{ background: '#22c55e' }} />
        </div>
        <span className={styles.title}>traveldo — travel intelligence terminal</span>
        <button
          className={styles.resetBtn}
          onClick={resetSession}
          aria-label="Start a new session"
          title="New session"
        >
          new session
        </button>
      </header>

      {/* ── ASCII banner ───────────────────────────────────────────────────── */}
      <div className={styles.banner} aria-hidden="true">
        <pre>{BANNER}</pre>
        <p className={styles.version}>v0.1.0 — powered by claude</p>
      </div>

      {/* ── Message list ──────────────────────────────────────────────────── */}
      <main
        id="message-list"
        ref={listRef}
        className={styles.messages}
        aria-label="Conversation"
        aria-live="polite"
        aria-relevant="additions"
        tabIndex={0}
      >
        {messages.map((msg) => (
          <MessageBubble key={msg.id} message={msg} />
        ))}

        {/* Show typing indicator when waiting for first token */}
        {isStreaming && messages[messages.length - 1]?.content === '' && (
          <div className={styles.thinking} role="status" aria-label="Traveldo is thinking">
            <span className={styles.thinkingPrefix} aria-hidden="true">$ </span>
            <TypingIndicator />
          </div>
        )}

        <div ref={bottomRef} aria-hidden="true" />
      </main>

      {/* ── Input bar ─────────────────────────────────────────────────────── */}
      <footer className={styles.footer}>
        <InputBar onSend={sendMessage} disabled={isStreaming} />
        <p className={styles.hint} aria-hidden="true">
          enter&nbsp;↵ to send &nbsp;·&nbsp; shift+enter for newline
        </p>
      </footer>
    </div>
  )
}
