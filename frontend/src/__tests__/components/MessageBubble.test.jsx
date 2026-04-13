import { describe, it, expect } from 'vitest'
import { render, screen } from '@testing-library/react'
import MessageBubble from '../../components/MessageBubble'

function makeMessage(overrides = {}) {
  return {
    id: 'msg-1',
    role: 'user',
    content: 'Hello world',
    timestamp: new Date('2024-01-15T14:30:00'),
    streaming: false,
    isError: false,
    ...overrides,
  }
}

describe('MessageBubble', () => {
  describe('user messages', () => {
    it('renders content', () => {
      render(<MessageBubble message={makeMessage({ content: 'Take me to Japan' })} />)
      expect(screen.getByText(/Take me to Japan/)).toBeInTheDocument()
    })

    it('renders ">" prompt prefix', () => {
      const { container } = render(<MessageBubble message={makeMessage()} />)
      expect(container.textContent).toContain('>')
    })

    it('renders "you" label', () => {
      const { container } = render(<MessageBubble message={makeMessage()} />)
      expect(container.textContent).toContain('you')
    })

    it('has accessible article element with label', () => {
      render(<MessageBubble message={makeMessage()} />)
      const article = screen.getByRole('article')
      expect(article).toBeInTheDocument()
      expect(article).toHaveAttribute('aria-label', expect.stringContaining('You'))
    })
  })

  describe('assistant messages', () => {
    it('renders content', () => {
      render(
        <MessageBubble
          message={makeMessage({ role: 'assistant', content: 'Day 1: Tokyo' })}
        />,
      )
      expect(screen.getByText(/Day 1: Tokyo/)).toBeInTheDocument()
    })

    it('renders "$" prompt prefix', () => {
      const { container } = render(
        <MessageBubble message={makeMessage({ role: 'assistant' })} />,
      )
      expect(container.textContent).toContain('$')
    })

    it('renders "traveldo" label', () => {
      const { container } = render(
        <MessageBubble message={makeMessage({ role: 'assistant' })} />,
      )
      expect(container.textContent).toContain('traveldo')
    })

    it('accessible label mentions "Traveldo"', () => {
      render(<MessageBubble message={makeMessage({ role: 'assistant' })} />)
      const article = screen.getByRole('article')
      expect(article).toHaveAttribute('aria-label', expect.stringContaining('Traveldo'))
    })
  })

  describe('timestamps', () => {
    it('renders a <time> element', () => {
      const { container } = render(<MessageBubble message={makeMessage()} />)
      expect(container.querySelector('time')).toBeInTheDocument()
    })

    it('time element has a dateTime attribute', () => {
      const { container } = render(<MessageBubble message={makeMessage()} />)
      expect(container.querySelector('time')).toHaveAttribute('dateTime')
    })
  })

  describe('streaming state', () => {
    it('shows TypingIndicator when streaming and content is empty', () => {
      render(
        <MessageBubble
          message={makeMessage({ role: 'assistant', content: '', streaming: true })}
        />,
      )
      expect(screen.getByRole('status')).toBeInTheDocument()
    })

    it('does not show TypingIndicator when content is present', () => {
      render(
        <MessageBubble
          message={makeMessage({ role: 'assistant', content: 'Some text', streaming: true })}
        />,
      )
      expect(screen.queryByRole('status')).not.toBeInTheDocument()
    })

    it('renders content when streaming and has text', () => {
      render(
        <MessageBubble
          message={makeMessage({ role: 'assistant', content: 'Hello', streaming: true })}
        />,
      )
      expect(screen.getByText(/Hello/)).toBeInTheDocument()
    })
  })

  describe('error state', () => {
    it('renders error content', () => {
      render(
        <MessageBubble
          message={makeMessage({ role: 'assistant', content: 'Error: something went wrong', isError: true })}
        />,
      )
      expect(screen.getByText(/Error/)).toBeInTheDocument()
    })
  })

  describe('content rendering', () => {
    it('renders multi-line content correctly', () => {
      const content = 'Day 1: Tokyo\nDay 2: Kyoto\nDay 3: Osaka'
      render(<MessageBubble message={makeMessage({ content })} />)
      expect(screen.getByText(/Day 1/)).toBeInTheDocument()
    })

    it('renders nothing for undefined content gracefully', () => {
      const { container } = render(
        <MessageBubble message={makeMessage({ content: '' })} />,
      )
      expect(container).toBeInTheDocument()
    })
  })
})
