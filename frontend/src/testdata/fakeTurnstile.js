import { vi } from 'vitest'

// stands in for cloudflare's script: widgets has the options of every one that
// was drawn, with whether it's still there. jsdom loads no scripts, so call
// load() or fail() once the page has asked for it
export function fakeTurnstile() {
  const widgets = []
  window.turnstile = {
    render: vi.fn((box, options) => {
      widgets.push({ ...options, box, open: true })
      return widgets.length - 1
    }),
    remove: vi.fn((id) => { widgets[id].open = false }),
  }
  const tags = () => document.querySelectorAll('script[src^="https://challenges.cloudflare.com/"]')
  return { widgets, tags, load: () => tags()[0].onload(), fail: () => tags()[0].onerror() }
}
