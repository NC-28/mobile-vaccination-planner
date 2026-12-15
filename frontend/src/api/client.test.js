import { afterEach, expect, test, vi } from 'vitest'
import {
  API_URL, COUNTY_ARG, HELLO_PATH, SITES_KEY, SITES_PATH, STATES_PATH,
  getHello, getJson, getSites, getStates,
} from './client.js'

const OK_STATUS = 200
const ERROR_STATUS = 500
const BODY = { message: 'hi' }
const COUNTY = '36061'
const SITES = [{ id: '1', name: 'Test Pharmacy' }]

// swap in a fake fetch that returns the given status and body
function mockFetch(status, body) {
  const fetchMock = vi.fn().mockResolvedValue({
    ok: status === OK_STATUS,
    status,
    json: async () => body,
  })
  vi.stubGlobal('fetch', fetchMock)
  return fetchMock
}

afterEach(() => {
  vi.unstubAllGlobals()
})

test('the backend url comes from the env file', () => {
  expect(API_URL).toBe(import.meta.env.VITE_API_URL)
})

test('getJson returns the response data', async () => {
  mockFetch(OK_STATUS, BODY)
  expect(await getJson(HELLO_PATH)).toEqual(BODY)
})

test('getJson calls the backend url', async () => {
  const fetchMock = mockFetch(OK_STATUS, BODY)
  await getJson(STATES_PATH)
  expect(fetchMock).toHaveBeenCalledWith(`${API_URL}${STATES_PATH}`)
})

test('getJson throws when the backend returns an error', async () => {
  mockFetch(ERROR_STATUS, BODY)
  await expect(getJson(HELLO_PATH)).rejects.toThrow(String(ERROR_STATUS))
})

test('getJson throws when the backend is down', async () => {
  const error = new TypeError()
  vi.stubGlobal('fetch', vi.fn().mockRejectedValue(error))
  await expect(getJson(HELLO_PATH)).rejects.toBe(error)
})

test('getHello and getStates call the right endpoints', async () => {
  const fetchMock = mockFetch(OK_STATUS, BODY)
  await getHello()
  await getStates()
  expect(fetchMock).toHaveBeenNthCalledWith(1, `${API_URL}${HELLO_PATH}`)
  expect(fetchMock).toHaveBeenNthCalledWith(2, `${API_URL}${STATES_PATH}`)
})

test('getSites asks for one county and returns the sites list', async () => {
  const fetchMock = mockFetch(OK_STATUS, { [SITES_KEY]: SITES })
  expect(await getSites(COUNTY)).toEqual(SITES)
  expect(fetchMock).toHaveBeenCalledWith(`${API_URL}${SITES_PATH}?${COUNTY_ARG}=${COUNTY}`)
})
