import { act, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { ACCOUNT_KEY, getAccount, setAccount, useAccount, useLoginEnded } from './account.js'
import login from './testdata/login.json'

function Shown() {
  const ended = useLoginEnded()
  return <p>{(useAccount()?.username ?? 'nobody') + (ended ? ', it ended' : '')}</p>
}

beforeEach(() => setAccount(null))

afterEach(() => {
  vi.restoreAllMocks()
})

test('a login is kept in the storage, and only the login', () => {
  expect(getAccount()).toBeNull()
  setAccount(login)
  expect(getAccount()).toEqual(login)
  expect(JSON.parse(localStorage.getItem(ACCOUNT_KEY))).toEqual(login)
  setAccount(null)
  expect(localStorage.getItem(ACCOUNT_KEY)).toBeNull()
})

test('it is still there after a reload', async () => {
  setAccount(login)
  vi.resetModules()
  const reloaded = await import('./account.js')
  expect(reloaded.getAccount).not.toBe(getAccount)
  expect(reloaded.getAccount()).toEqual(login)
})

test('what shows the account follows it', () => {
  render(<Shown />)
  expect(screen.getByText('nobody')).toBeTruthy()
  act(() => setAccount(login))
  expect(screen.getByText(login.username)).toBeTruthy()
  act(() => setAccount(null))
  expect(screen.getByText('nobody')).toBeTruthy()
})

test('so does another tab, which only gets an event', () => {
  render(<Shown />)
  const elsewhere = (change) => act(() => {
    change()
    window.dispatchEvent(new StorageEvent('storage', { key: ACCOUNT_KEY }))
  })
  elsewhere(() => localStorage.setItem(ACCOUNT_KEY, JSON.stringify(login)))
  expect(screen.getByText(login.username)).toBeTruthy()
  elsewhere(() => localStorage.clear())
  expect(screen.getByText('nobody')).toBeTruthy()
})

test.each(['', '{', 'null', '5', '[]', '{}', '{"username": "planner"}', '{"username": "", "token": "x"}'])(
  'something else in the storage is no login: %s', (text) => {
    localStorage.setItem(ACCOUNT_KEY, text)
    render(<Shown />)
    expect(screen.getByText('nobody')).toBeTruthy()
  })

test('says if a login ended by itself, until the next one', () => {
  render(<Shown />)
  act(() => setAccount(login))
  act(() => setAccount(null, { ended: true }))
  expect(screen.getByText('nobody, it ended')).toBeTruthy()
  act(() => setAccount(login))
  expect(screen.getByText(login.username)).toBeTruthy()
  act(() => setAccount(null))
  expect(screen.getByText('nobody')).toBeTruthy()
})

// blocked by the browser, or full
test.each([['getItem', 'setItem', 'removeItem'], ['setItem']])(
  'works until the page closes without the storage: %s', (...methods) => {
    for (const method of methods) {
      vi.spyOn(Storage.prototype, method).mockImplementation(() => { throw new Error('no storage') })
    }
    render(<Shown />)
    act(() => setAccount(login))
    expect(screen.getByText(login.username)).toBeTruthy()
    act(() => setAccount(null))
    expect(screen.getByText('nobody')).toBeTruthy()
    vi.restoreAllMocks()
    // and with it once there's room again
    act(() => setAccount(login))
    expect(JSON.parse(localStorage.getItem(ACCOUNT_KEY))).toEqual(login)
    localStorage.clear()
    expect(getAccount()).toBeNull()
  })
