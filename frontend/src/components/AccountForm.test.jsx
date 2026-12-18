import { act, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { answer, fakeApi } from '../testdata/fakeApi.js'
import { fakeTurnstile } from '../testdata/fakeTurnstile.js'
import login from '../testdata/login.json'

const PASSWORD = 'a long password'
const WRONG = 'Wrong username or password'
const TAKEN = 'This username is taken'
const LOGIN = 'POST /login'
const SIGNUP = 'POST /signup'

let form
let check
let account
let cloudflare
let fetchMock

// the script is only loaded once, so each test starts with new modules
beforeEach(async () => {
  vi.resetModules()
  form = await import('./AccountForm.jsx')
  check = await import('./PersonCheck.jsx')
  account = await import('../account.js')
  account.setAccount(null)
  cloudflare = fakeTurnstile()
})

afterEach(() => {
  vi.unstubAllGlobals()
  cloudflare.tags().forEach((tag) => tag.remove())
  delete window.turnstile
})

// both pages, as App has them
function open(answers = {}, address = '/login') {
  fetchMock = fakeApi(answers)
  const page = render(
    <MemoryRouter initialEntries={[address]}>
      <Routes>
        <Route path="/login" element={<form.default key="login" mode={form.LOG_IN} />} />
        <Route path="/signup" element={<form.default key="signup" mode={form.SIGN_UP} />} />
      </Routes>
    </MemoryRouter>,
  )
  return { page, user: userEvent.setup() }
}

const button = (name) => screen.getByRole('button', { name })
const link = (name) => screen.getByRole('link', { name })
const box = (label) => screen.getByLabelText(new RegExp(`^${label}`))
const bodies = () => fetchMock.mock.calls.map(([, { body }]) => JSON.parse(body))

async function fillIn(user, name = login.username, password = PASSWORD) {
  await user.clear(box(form.USERNAME_LABEL))
  await user.type(box(form.USERNAME_LABEL), name)
  await user.clear(box(form.PASSWORD_LABEL))
  await user.type(box(form.PASSWORD_LABEL), password)
}

// the sign-up form, with cloudflare's widget
async function openSignUp(answers) {
  const opened = open(answers, '/signup')
  await act(async () => cloudflare.load())
  return opened
}

const prove = (proof) => act(() => cloudflare.widgets.at(-1).callback(proof))

test('logs in, and then the account is there', async () => {
  const { user } = open({ [LOGIN]: login })
  await fillIn(user)
  await user.click(button(form.LOG_IN))
  expect(bodies()).toEqual([{ username: login.username, password: PASSWORD }])
  await waitFor(() => expect(account.getAccount()).toEqual(login))
})

test('a wrong password shows why, and can be tried again', async () => {
  const { user } = open({ [LOGIN]: () => answer(401, { message: WRONG }) })
  await fillIn(user)
  await user.click(button(form.LOG_IN))
  expect(await screen.findByText(WRONG)).toBeTruthy()
  expect(account.getAccount()).toBeNull()
  expect(box(form.USERNAME_LABEL).value).toBe(login.username)
  fetchMock = fakeApi({ [LOGIN]: login })
  await user.click(button(form.LOG_IN))
  await waitFor(() => expect(account.getAccount()).toEqual(login))
})

test('the boxes tell the browser what to save and fill in', async () => {
  const { user } = open()
  const marks = () => [form.USERNAME_LABEL, form.PASSWORD_LABEL].map((label) => {
    const { type, name, autocomplete } = box(label)
    return { type, name, autocomplete }
  })
  expect(marks()).toEqual([
    { type: 'text', name: 'username', autocomplete: 'username' },
    { type: 'password', name: 'password', autocomplete: 'current-password' }])
  await user.click(link(form.SIGN_UP))
  expect(marks()).toEqual([
    { type: 'text', name: 'username', autocomplete: 'username' },
    { type: 'password', name: 'password', autocomplete: 'new-password' }])
})

test('signs up with a proof, and then the account is there', async () => {
  const { user } = await openSignUp({ [SIGNUP]: () => answer(201, login) })
  expect(screen.getByText(form.NO_RESET_MSG)).toBeTruthy()
  await fillIn(user)
  // not yet
  await user.click(button(form.SIGN_UP))
  expect(await screen.findByText(form.NO_PROOF_MSG)).toBeTruthy()
  expect(fetchMock).not.toHaveBeenCalled()
  prove('proof')
  await user.click(button(form.SIGN_UP))
  expect(bodies()).toEqual([{ username: login.username, password: PASSWORD, captcha_token: 'proof' }])
  await waitFor(() => expect(account.getAccount()).toEqual(login))
})

test('a refused sign-up needs a new proof, and keeps what was typed', async () => {
  const { user } = await openSignUp({ [SIGNUP]: () => answer(409, { message: TAKEN }) })
  await fillIn(user)
  prove('first')
  await user.click(button(form.SIGN_UP))
  expect(await screen.findByText(TAKEN)).toBeTruthy()
  expect(box(form.PASSWORD_LABEL).value).toBe(PASSWORD)
  // the first widget is gone, and the new one has no proof yet
  await waitFor(() => expect(cloudflare.widgets.map((widget) => widget.open)).toEqual([false, true]))
  await user.click(button(form.SIGN_UP))
  expect(await screen.findByText(form.NO_PROOF_MSG)).toBeTruthy()
  fetchMock = fakeApi({ [SIGNUP]: () => answer(201, login) })
  prove('second')
  await user.click(button(form.SIGN_UP))
  expect(bodies().map((body) => body.captcha_token)).toEqual(['second'])
})

test('a proof that has run out is not sent', async () => {
  const { user } = await openSignUp()
  await fillIn(user)
  prove('old')
  act(() => cloudflare.widgets[0]['expired-callback']())
  await user.click(button(form.SIGN_UP))
  expect(await screen.findByText(form.NO_PROOF_MSG)).toBeTruthy()
  expect(fetchMock).not.toHaveBeenCalled()
})

test('nor is one from before the other form', async () => {
  const { user } = await openSignUp()
  prove('old')
  await user.click(link(form.LOG_IN))
  await user.click(link(form.SIGN_UP))
  await fillIn(user)
  await user.click(button(form.SIGN_UP))
  expect(await screen.findByText(form.NO_PROOF_MSG)).toBeTruthy()
  expect(fetchMock).not.toHaveBeenCalled()
})

test('cloudflare is only asked for a sign-up, with the key of the env file', async () => {
  const { page, user } = open()
  expect(cloudflare.tags()).toHaveLength(0)
  await user.click(link(form.SIGN_UP))
  await act(async () => cloudflare.load())
  expect(cloudflare.widgets.map((widget) => widget.sitekey)).toEqual([import.meta.env.VITE_TURNSTILE_SITE_KEY])
  expect(cloudflare.widgets[0].box.isConnected).toBe(true)
  // once more without loading the script again
  await user.click(link(form.LOG_IN))
  expect(cloudflare.widgets[0].open).toBe(false)
  await user.click(link(form.SIGN_UP))
  await waitFor(() => expect(cloudflare.widgets).toHaveLength(2))
  expect(cloudflare.tags()).toHaveLength(1)
  page.unmount()
  expect(cloudflare.widgets[1].open).toBe(false)
})

test('says so if the script does not load, and tries again next time', async () => {
  const { user } = open()
  await user.click(link(form.SIGN_UP))
  await act(async () => cloudflare.fail())
  expect(screen.getByText(check.CHECK_ERROR)).toBeTruthy()
  await user.click(link(form.LOG_IN))
  await user.click(link(form.SIGN_UP))
  expect(screen.queryByText(check.CHECK_ERROR)).toBeNull()
  await act(async () => cloudflare.load())
  expect(cloudflare.widgets).toHaveLength(1)
})

test('says so if the check fails, until it works', async () => {
  await openSignUp()
  act(() => { cloudflare.widgets[0]['error-callback']() })
  expect(screen.getByText(check.CHECK_ERROR)).toBeTruthy()
  prove('proof')
  expect(screen.queryByText(check.CHECK_ERROR)).toBeNull()
})

test('the browser checks the lengths before a sign-up, but not for a login', async () => {
  const { user } = open()
  const lengths = () => [form.USERNAME_LABEL, form.PASSWORD_LABEL].map((label) => box(label).minLength)
  // none
  expect(lengths()).toEqual([-1, -1])
  await user.click(link(form.SIGN_UP))
  // as in security/accounts.py
  expect(lengths()).toEqual([3, 12])
})

test('a password that is too long is not cut off, so the backend can say so', async () => {
  const { user } = await openSignUp({ [SIGNUP]: () => answer(400, { message: 'too long' }) })
  const tooLong = 'x'.repeat(200)
  prove('proof')
  await fillIn(user, login.username, tooLong)
  await user.click(button(form.SIGN_UP))
  expect(await screen.findByText('too long')).toBeTruthy()
  expect(bodies()[0].password).toBe(tooLong)
})

test('only the sign-up page says where to read what is stored', () => {
  const { page } = open({}, '/signup')
  expect(link('Privacy and terms').getAttribute('href')).toBe('/privacy')
  expect(link('Privacy and terms').parentElement.textContent).toBe("What's stored about you is on the page Privacy and terms.")
  page.unmount()
  open()
  expect(screen.queryByRole('link', { name: 'Privacy and terms' })).toBeNull()
})
