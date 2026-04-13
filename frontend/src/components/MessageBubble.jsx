import TypingIndicator from './TypingIndicator'
import styles from './MessageBubble.module.css'

function formatTime(date) {
  return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', hour12: false })
}

export default function MessageBubble({ message }) {
  const { role, content, timestamp, streaming, isError } = message
  const isUser = role === 'user'
  const isAssistant = role === 'assistant'

  return (
    <article
      className={[
        styles.message,
        isUser      ? styles.user      : '',
        isAssistant ? styles.assistant : '',
        isError     ? styles.error     : '',
      ].join(' ')}
      aria-label={`${isUser ? 'You' : 'Traveldo'} at ${formatTime(timestamp)}`}
    >
      <div className={styles.header} aria-hidden="true">
        <span className={styles.prefix}>
          {isUser ? '> ' : '$ '}
        </span>
        <span className={styles.label}>
          {isUser ? 'you' : 'traveldo'}
        </span>
        <time className={styles.time} dateTime={timestamp.toISOString()}>
          {formatTime(timestamp)}
        </time>
      </div>

      <div className={styles.body}>
        {content ? (
          <pre className={styles.text}>{content}</pre>
        ) : null}
        {streaming && !content && <TypingIndicator />}
        {streaming && content && (
          <span className={styles.cursor} aria-hidden="true">▊</span>
        )}
      </div>
    </article>
  )
}
