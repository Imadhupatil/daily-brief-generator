import { render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import App from './App'

vi.mock('./lib/useGeolocation', () => ({
  useGeolocation: () => ({ status: 'idle', coords: null, denyReason: null, detect: vi.fn() }),
}))

// jsdom doesn't implement scrollIntoView - App's auto-scroll effect calls it.
Element.prototype.scrollIntoView = vi.fn()

describe('App idle state', () => {
  it('keeps the getting-started hint out of the chat-thread panel, so it never looks editable/part of the conversation', () => {
    localStorage.setItem('daily-brief-user-name', 'Madhu')
    render(<App />)

    const hint = screen.getByText(/check your settings above/i)
    // The chat-thread panel is the bordered, scrollable message area - the
    // hint must live outside it (e.g. as a caption near the generate
    // button), not inside the surface that later holds real chat bubbles.
    expect(hint.closest('[data-testid="chat-thread-panel"]')).toBeNull()
  })

  it('does not push the generate button far below the hint with a growing gap', () => {
    localStorage.setItem('daily-brief-user-name', 'Madhu')
    render(<App />)

    const hint = screen.getByText(/check your settings above/i)
    // flex-1 on this hint (in a flex-col h-screen parent) is what stretched
    // it to fill the page, shoving the button down to the very bottom.
    expect(hint.className.split(' ')).not.toContain('flex-1')
  })
})
