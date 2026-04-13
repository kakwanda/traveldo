import styles from './TypingIndicator.module.css'

export default function TypingIndicator() {
  return (
    <span className={styles.indicator} aria-label="Traveldo is typing" role="status">
      <span className={styles.dot} aria-hidden="true" />
      <span className={styles.dot} aria-hidden="true" />
      <span className={styles.dot} aria-hidden="true" />
    </span>
  )
}
