import { describe, it, expect, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import InputBar from '../../components/InputBar'

describe('InputBar', () => {
  describe('rendering', () => {
    it('renders a textarea', () => {
      render(<InputBar onSend={vi.fn()} disabled={false} />)
      expect(screen.getByRole('textbox')).toBeInTheDocument()
    })

    it('renders the ">" prompt prefix', () => {
      const { container } = render(<InputBar onSend={vi.fn()} disabled={false} />)
      expect(container.textContent).toContain('>')
    })

    it('renders a send button', () => {
      render(<InputBar onSend={vi.fn()} disabled={false} />)
      expect(screen.getByRole('button', { name: /send/i })).toBeInTheDocument()
    })

    it('has an accessible label on the textarea', () => {
      render(<InputBar onSend={vi.fn()} disabled={false} />)
      const textarea = screen.getByRole('textbox')
      expect(textarea).toHaveAccessibleName()
    })

    it('shows placeholder text', () => {
      render(<InputBar onSend={vi.fn()} disabled={false} />)
      expect(screen.getByPlaceholderText(/where do you want to go/i)).toBeInTheDocument()
    })
  })

  describe('disabled state', () => {
    it('disables textarea when disabled prop is true', () => {
      render(<InputBar onSend={vi.fn()} disabled={true} />)
      expect(screen.getByRole('textbox')).toBeDisabled()
    })

    it('disables send button when disabled prop is true', () => {
      render(<InputBar onSend={vi.fn()} disabled={true} />)
      expect(screen.getByRole('button', { name: /send/i })).toBeDisabled()
    })

    it('disables send button when textarea is empty', () => {
      render(<InputBar onSend={vi.fn()} disabled={false} />)
      expect(screen.getByRole('button', { name: /send/i })).toBeDisabled()
    })

    it('enables send button when textarea has content', async () => {
      const user = userEvent.setup()
      render(<InputBar onSend={vi.fn()} disabled={false} />)
      await user.type(screen.getByRole('textbox'), 'Japan trip')
      expect(screen.getByRole('button', { name: /send/i })).not.toBeDisabled()
    })
  })

  describe('submission', () => {
    it('calls onSend with typed value when Enter is pressed', async () => {
      const user = userEvent.setup()
      const onSend = vi.fn()
      render(<InputBar onSend={onSend} disabled={false} />)

      await user.type(screen.getByRole('textbox'), 'Japan trip{Enter}')
      expect(onSend).toHaveBeenCalledWith('Japan trip')
    })

    it('clears input after Enter submission', async () => {
      const user = userEvent.setup()
      render(<InputBar onSend={vi.fn()} disabled={false} />)
      const input = screen.getByRole('textbox')

      await user.type(input, 'Japan{Enter}')
      expect(input).toHaveValue('')
    })

    it('calls onSend when send button is clicked', async () => {
      const user = userEvent.setup()
      const onSend = vi.fn()
      render(<InputBar onSend={onSend} disabled={false} />)

      await user.type(screen.getByRole('textbox'), 'Paris trip')
      await user.click(screen.getByRole('button', { name: /send/i }))
      expect(onSend).toHaveBeenCalledWith('Paris trip')
    })

    it('does NOT call onSend on Shift+Enter', async () => {
      const user = userEvent.setup()
      const onSend = vi.fn()
      render(<InputBar onSend={onSend} disabled={false} />)

      await user.type(screen.getByRole('textbox'), 'line one')
      await user.keyboard('{Shift>}{Enter}{/Shift}')
      expect(onSend).not.toHaveBeenCalled()
    })

    it('trims whitespace before calling onSend', async () => {
      const user = userEvent.setup()
      const onSend = vi.fn()
      render(<InputBar onSend={onSend} disabled={false} />)

      await user.type(screen.getByRole('textbox'), '  Japan  {Enter}')
      expect(onSend).toHaveBeenCalledWith('Japan')
    })

    it('does not call onSend when input is only whitespace', async () => {
      const user = userEvent.setup()
      const onSend = vi.fn()
      render(<InputBar onSend={onSend} disabled={false} />)

      await user.type(screen.getByRole('textbox'), '   {Enter}')
      expect(onSend).not.toHaveBeenCalled()
    })

    it('does not call onSend when disabled and Enter is pressed', async () => {
      const user = userEvent.setup()
      const onSend = vi.fn()
      render(<InputBar onSend={onSend} disabled={true} />)

      await user.type(screen.getByRole('textbox'), 'test')
      expect(onSend).not.toHaveBeenCalled()
    })
  })

  describe('accessibility', () => {
    it('has a hint describing keyboard shortcuts (sr-only)', () => {
      const { container } = render(<InputBar onSend={vi.fn()} disabled={false} />)
      const hint = container.querySelector('#input-hint')
      expect(hint).toBeInTheDocument()
      expect(hint.textContent).toMatch(/shift.+enter/i)
    })
  })
})
