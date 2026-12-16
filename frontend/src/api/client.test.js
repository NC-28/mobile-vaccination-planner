import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { getAccount, setAccount } from '../account.js'
import { answer, fakeApi } from '../testdata/fakeApi.js'
import formAnswer from '../testdata/form.json'
import login from '../testdata/login.json'
import {
  API_URL, COUNTY_ARG, FORM_KEY, FORM_PATH, HELLO_PATH, LOGIN_PATH, NO_ANSWER_MSG, NO_REASON_MSG,
  SIGNUP_PATH, SITES_KEY, SITES_PATH, STATES_PATH, getForm, getHello, getJson, getSites, getStates,
  logIn, send, signUp,
} from './client.js'

const BODY = { message: 'hi' }
const COUNTY = '36061'
const SITES = [{ id: '1', name: 'Test Pharmacy' }]
const SITE_PATH = `${SITES_PATH}/1`
const REASON = 'capacity must be a whole number of at least 0: 2.5'
const REFUSED = 400
const FAILED = 504
const UNAUTHORIZED = 401
const ENDED = 'This login has ended or is not valid. Please log in again'
const PASSWORD = 'a long password'

beforeEach(() => setAccount(null))

afterEach(() => {
  vi.unstubAllGlobals()
})

test('the backend url comes from the env file', () => {
  expect(API_URL).toBe(import.meta.env.VITE_API_URL)
})

test('getJson returns the response data', async () => {
  fakeApi({ [`GET ${HELLO_PATH}`]: BODY })
  expect(await getJson(HELLO_PATH)).toEqual(BODY)
})

test('send sends the body as json', async () => {
  const fetchMock = fakeApi({ [`PUT ${SITE_PATH}`]: SITES[0] })
  expect(await send('PUT', SITE_PATH, SITES[0])).toEqual(SITES[0])
  const [url, options] = fetchMock.mock.calls[0]
  expect(url).toBe(`${API_URL}${SITE_PATH}`)
  expect(JSON.parse(options.body)).toEqual(SITES[0])
  // the backend refuses a body without this
  expect(options.headers['Content-Type']).toBe('application/json')
})

test('send sends no body when there is none', async () => {
  const fetchMock = fakeApi({ [`GET ${HELLO_PATH}`]: BODY })
  await send('GET', HELLO_PATH)
  expect(fetchMock.mock.calls[0][1]).toEqual({ method: 'GET' })
})

test('every request has the login, if there is one', async () => {
  setAccount(login)
  const fetchMock = fakeApi({ [`GET ${HELLO_PATH}`]: BODY, [`PUT ${SITE_PATH}`]: SITES[0] })
  await send('GET', HELLO_PATH)
  await send('PUT', SITE_PATH, SITES[0])
  const Authorization = `Bearer ${login.token}`
  expect(fetchMock.mock.calls.map(([, { headers }]) => headers)).toEqual(
    [{ Authorization }, { Authorization, 'Content-Type': 'application/json' }])
})

test('a login that has ended is forgotten', async () => {
  setAccount(login)
  fakeApi({ [`GET ${HELLO_PATH}`]: () => answer(UNAUTHORIZED, { message: ENDED }) })
  await expect(getJson(HELLO_PATH)).rejects.toThrow(new Error(ENDED))
  expect(getAccount()).toBeNull()
})

test.each([REFUSED, 403, 404, 409, 429, FAILED])('any other refusal keeps the login: %i', async (status) => {
  setAccount(login)
  fakeApi({ [`GET ${HELLO_PATH}`]: () => answer(status, { message: REASON }) })
  await expect(getJson(HELLO_PATH)).rejects.toThrow(new Error(REASON))
  expect(getAccount()).toEqual(login)
})

test('a late refusal of an old login does not end the new one', async () => {
  let refuse
  setAccount({ ...login, token: 'old' })
  fakeApi({ [`GET ${HELLO_PATH}`]: () => new Promise((resolve) => { refuse = resolve }) })
  const asked = getJson(HELLO_PATH)
  setAccount(login)
  refuse(answer(UNAUTHORIZED, { message: ENDED }))
  await expect(asked).rejects.toThrow(new Error(ENDED))
  expect(getAccount()).toEqual(login)
})

test('logging in and signing up send exactly what the backend takes', async () => {
  const fetchMock = fakeApi({ [`POST ${LOGIN_PATH}`]: login, [`POST ${SIGNUP_PATH}`]: () => answer(201, login) })
  // a space around a name isn't part of it, but one in a password is
  expect(await logIn(`${login.username} `, ` ${PASSWORD}`)).toEqual(login)
  expect(await signUp(` ${login.username}`, `${PASSWORD} `, 'proof')).toEqual(login)
  // LOGIN_FIELDS and SIGNUP_FIELDS in server/account_endpoints.py
  expect(fetchMock.mock.calls.map(([, { body }]) => JSON.parse(body))).toEqual([
    { username: login.username, password: ` ${PASSWORD}` },
    { username: login.username, password: `${PASSWORD} `, captcha_token: 'proof' }])
  // only the form does that, once it has the answer
  expect(getAccount()).toBeNull()
})

test('an empty answer gives null', async () => {
  fakeApi({ [`DELETE ${SITE_PATH}`]: () => new Response(null, { status: 204 }) })
  expect(await send('DELETE', SITE_PATH)).toBeNull()
})

test('a refusal gives the reason from the backend', async () => {
  fakeApi({ [`PUT ${SITE_PATH}`]: () => answer(REFUSED, { message: REASON }) })
  await expect(send('PUT', SITE_PATH, {})).rejects.toThrow(new Error(REASON))
})

// an error page, json with no reason or a blank one, and a page where there
// should be json
test.each([
  [FAILED, '<h1>Gateway timeout</h1>'],
  [FAILED, '{}'],
  [FAILED, '{"message": ""}'],
  [200, '<h1>Hello</h1>'],
])('an answer with no reason gives its status: %i %s', async (status, body) => {
  fakeApi({ [`GET ${HELLO_PATH}`]: () => new Response(body, { status }) })
  await expect(getJson(HELLO_PATH)).rejects.toThrow(new Error(`${NO_REASON_MSG} (${status})`))
})

test('says so when the backend is down', async () => {
  vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Failed to fetch')))
  await expect(getJson(HELLO_PATH)).rejects.toThrow(new Error(NO_ANSWER_MSG))
})

test('getHello and getStates call the right endpoints', async () => {
  const fetchMock = fakeApi({ [`GET ${HELLO_PATH}`]: BODY, [`GET ${STATES_PATH}`]: BODY })
  await getHello()
  await getStates()
  expect(fetchMock.mock.calls.map(([url]) => url)).toEqual(
    [`${API_URL}${HELLO_PATH}`, `${API_URL}${STATES_PATH}`])
})

test('getSites asks for one county and returns the sites list', async () => {
  fakeApi({ [`GET ${SITES_PATH}?${COUNTY_ARG}=${COUNTY}`]: { [SITES_KEY]: SITES } })
  expect(await getSites(COUNTY)).toEqual(SITES)
})

test('getForm returns the list of fields', async () => {
  fakeApi({ [`GET ${FORM_PATH}`]: formAnswer })
  expect(await getForm()).toEqual(formAnswer[FORM_KEY])
})
