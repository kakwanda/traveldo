import { useState, useRef, useEffect } from 'react'
import styles from './InputBar.module.css'

export default function InputBar({ onSend, disabled }) {
  const [value, setValue] = useState('')
  const textareaRef = useRef(null)

  // Auto-grow the textarea up to ~6 lines
  useEffect(() => {
    const el = textareaRef.current
    if (!el) return
    el.style.height = 'auto'
    el.style.height = Math.min(el.scrollHeight, 144) + 'px'
  }, [value])

  // Re-focus after send
  useEffect(() => {
    if (!disabled) textareaRef.current?.focus()
  }, [disabled])

  function handleKeyDown(e) {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      submit()
    }
  }

  function submit() {
    const trimmed = value.trim()
    if (!trimmed || disabled) return
    onSend(trimmed)
    setValue('')
  }

  return (
    <div className={styles.bar} role="form" aria-label="Send a message">
      <span className={styles.prompt} aria-hidden="true">
        &gt;
      </span>

      <label htmlFor="chat-input" className="sr-only">
        Describe your trip or ask a question
      </label>
      <textarea
        id="chat-input"
        ref={textareaRef}
        className={styles.input}
        value={value}
        onChange={(e) => setValue(e.target.value)}
        onKeyDown={handleKeyDown}
        placeholder="Where do you want to go?"
        disabled={disabled}
        rows={1}
        aria-label="Message input"
        aria-describedby="input-hint"
        autoComplete="off"
        spellCheck
      />

      <p id="input-hint" className="sr-only">
        Press Enter to send, Shift+Enter for a new line.
      </p>

      <button
        type="button"
        className={styles.sendBtn}
        onClick={submit}
        disabled={disabled || !value.trim()}
        aria-label="Send message"
      >
        <span aria-hidden="true">↵</span>
      </button>
    </div>
  )
}
