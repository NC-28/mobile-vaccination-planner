import { render, screen } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import { API_HOST } from '../api/client.js'
import ApiStatus, { STATUS_LABELS } from './ApiStatus.jsx'

afterEach(() => {
  vi.unstubAllGlobals()
})

test('shows checking while waiting for the backend', () => {
  // fetch that never answers
  vi.stubGlobal('fetch', vi.fn(() => new Promise(() => {})))
  render(<ApiStatus />)
  expect(screen.getByText(STATUS_LABELS.checking)).toBeTruthy()
})

test('shows connected and the server name when the backend answers', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: true, json: async () => ({}) }))
  render(<ApiStatus />)
  expect(await screen.findByText(`${STATUS_LABELS.connected} · ${API_HOST}`)).toBeTruthy()
})

test('shows not connected when the backend is down', async () => {
  vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError()))
  render(<ApiStatus />)
  expect(await screen.findByText(STATUS_LABELS.down)).toBeTruthy()
})
