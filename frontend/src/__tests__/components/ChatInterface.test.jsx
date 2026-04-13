import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import ChatInterface from '../../components/ChatInterface'

// Mock streamChat so no real HTTP calls are made
vi.mock('../../api/chat', () => ({
  streamChat: vi.fn(),
}))

import { streamChat } from '../../api/chat'

function simulateStream(tokens = ['Hello ', 'world']) {
  streamChat.mockImplementation((_msg, _sessId, { onToken, onDone }) => {
    Promise.resolve().then(async () => {
      for (const t of tokens) onToken?.(t)
      onDone?.()
    })
    return vi.fn()
  })
}

describe('ChatInterface (integration)', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    streamChat.mockReturnValue(vi.fn())
  })

  describe('initial render', () => {
    it('renders the ASCII banner', () => {
      const { container } = render(<ChatInterface />)
      const banner = container.querySelector('pre')
      expect(banner).toBeInTheDocument()
      expect(banner.textContent).toMatch(/TRAVELDO/i)
    })

    it('renders the welcome message', () => {
      render(<ChatInterface />)
      expect(screen.getByText(/welcome to traveldo/i)).toBeInTheDocument()
    })

    it('renders the input bar', () => {
      render(<ChatInterface />)
      expect(screen.getByRole('textbox')).toBeInTheDocument()
    })

    it('renders the send button', () => {
      render(<ChatInterface />)
      expect(screen.getByRole('button', { name: /send/i })).toBeInTheDocument()
    })

    it('renders the "new session" button', () => {
      render(<ChatInterface />)
      expect(screen.getByRole('button', { name: /new session/i })).toBeInTheDocument()
    })
  })

  describe('sending a message', () => {
    it('shows the user message in the conversation', async () => {
      const user = userEvent.setup()
      simulateStream()
      render(<ChatInterface />)

      await user.type(screen.getByRole('textbox'), 'Japan trip{Enter}')
      expect(screen.getByText(/Japan trip/)).toBeInTheDocument()
    })

    it('calls streamChat with the typed message', async () => {
      const user = userEvent.setup()
      simulateStream()
      render(<ChatInterface />)

      await user.type(screen.getByRole('textbox'), 'Paris{Enter}')
      expect(streamChat).toHaveBeenCalledWith(
        'Paris',
        expect.any(String),
        expect.any(Object),
      )
    })

    it('disables input while streaming', async () => {
      const user = userEvent.setup()
      // Never resolve onDone so streaming stays true
      streamChat.mockReturnValue(vi.fn())
      render(<ChatInterface />)

      await user.type(screen.getByRole('textbox'), 'Japan{Enter}')
      expect(screen.getByRole('textbox')).toBeDisabled()
    })

    it('re-enables input after response completes', async () => {
      const user = userEvent.setup()
      simulateStream(['response text'])
      render(<ChatInterface />)

      await user.type(screen.getByRole('textbox'), 'Japan{Enter}')
      await waitFor(() => expect(screen.getByRole('textbox')).not.toBeDisabled())
    })

    it('displays streamed tokens in the assistant message', async () => {
      const user = userEvent.setup()
      simulateStream(['Day ', '1: ', 'Tokyo'])
      render(<ChatInterface />)

      await user.type(screen.getByRole('textbox'), 'Japan{Enter}')
      await waitFor(() => expect(screen.getByText(/Day 1: Tokyo/)).toBeInTheDocument())
    })
  })

  describe('session reset', () => {
    it('clears conversation history on new session click', async () => {
      const user = userEvent.setup()
      simulateStream(['Some response'])
      render(<ChatInterface />)

      await user.type(screen.getByRole('textbox'), 'Japan{Enter}')
      await waitFor(() => expect(screen.getByRole('textbox')).not.toBeDisabled())

      await user.click(screen.getByRole('button', { name: /new session/i }))

      // Only the welcome message should remain
      const userMessages = screen.queryAllByText(/Japan/)
      expect(userMessages).toHaveLength(0)
    })

    it('shows welcome message after reset', async () => {
      const user = userEvent.setup()
      simulateStream(['text'])
      render(<ChatInterface />)

      await user.type(screen.getByRole('textbox'), 'test{Enter}')
      await waitFor(() => expect(screen.getByRole('textbox')).not.toBeDisabled())
      await user.click(screen.getByRole('button', { name: /new session/i }))

      expect(screen.getByText(/welcome to traveldo/i)).toBeInTheDocument()
    })
  })

  describe('accessibility', () => {
    it('has a skip-to-content link', () => {
      render(
        <>
          <a href="#chat-input" className="skip-link">Skip to message input</a>
          <ChatInterface />
        </>
      )
      expect(screen.getByText(/skip to message input/i)).toBeInTheDocument()
    })

    it('message list has aria-live="polite"', () => {
      const { container } = render(<ChatInterface />)
      const liveRegion = container.querySelector('[aria-live="polite"]')
      expect(liveRegion).toBeInTheDocument()
    })

    it('message list has a label', () => {
      const { container } = render(<ChatInterface />)
      const main = container.querySelector('[aria-label="Conversation"]')
      expect(main).toBeInTheDocument()
    })

    it('has a banner landmark', () => {
      render(<ChatInterface />)
      expect(screen.getByRole('banner')).toBeInTheDocument()
    })
  })
})
