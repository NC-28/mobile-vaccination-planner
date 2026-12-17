import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'
import ApiStatus, { CHECK_BUTTON, DOWN_MSG } from './ApiStatus.jsx'

afterEach(() => {
  vi.unstubAllGlobals()
})

test('shows nothing while waiting for the backend', () => {
  // fetch that never answers
  vi.stubGlobal('fetch', vi.fn(() => new Promise(() => {})))
  const { container } = render(<ApiStatus />)
  expect(container.textContent).toBe('')
})

test('shows nothing when the backend answers', async () => {
  const json = vi.fn(async () => ({}))
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: true, json }))
  const { container } = render(<ApiStatus />)
  await waitFor(() => expect(json).toHaveBeenCalled())
  expect(container.textContent).toBe('')
})

test('says so when the backend is down, until it answers', async () => {
  vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError()))
  render(<ApiStatus />)
  expect((await screen.findByRole('alert')).textContent).toContain(DOWN_MSG)
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: true, json: async () => ({}) }))
  await userEvent.click(screen.getByRole('button', { name: CHECK_BUTTON }))
  await waitFor(() => expect(screen.queryByRole('alert')).toBeNull())
})
