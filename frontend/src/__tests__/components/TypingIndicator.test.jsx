import { describe, it, expect } from 'vitest'
import { render, screen } from '@testing-library/react'
import TypingIndicator from '../../components/TypingIndicator'

describe('TypingIndicator', () => {
  it('renders three dots', () => {
    const { container } = render(<TypingIndicator />)
    const dots = container.querySelectorAll('[aria-hidden="true"]')
    expect(dots).toHaveLength(3)
  })

  it('has role="status" for live region announcement', () => {
    render(<TypingIndicator />)
    expect(screen.getByRole('status')).toBeInTheDocument()
  })

  it('has an accessible label describing the action', () => {
    render(<TypingIndicator />)
    expect(screen.getByLabelText(/typing/i)).toBeInTheDocument()
  })

  it('dots are hidden from assistive technology', () => {
    const { container } = render(<TypingIndicator />)
    const hiddenSpans = container.querySelectorAll('span[aria-hidden="true"]')
    expect(hiddenSpans.length).toBeGreaterThanOrEqual(3)
  })
})
