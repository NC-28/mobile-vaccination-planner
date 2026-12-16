import { act, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { getAccount, setAccount } from './account.js'
import {
  API_URL, AREAS_KEY, AREAS_PATH, CAMPAIGNS_KEY, CAMPAIGNS_PATH, CANDIDATES_PATH, COUNTY_ARG,
  FORM_PATH, HELLO_PATH, LOGIN_PATH, NO_ANSWER_MSG, SITES_KEY, SITES_PATH, UNITS_PATH,
} from './api/client.js'
import App, { DEFAULT_COUNTY, ENDED_MSG, LOG_OUT } from './App.jsx'
import { LOG_IN, PASSWORD_LABEL, PRIVATE_MSG, USERNAME_LABEL } from './components/AccountForm.jsx'
import { AREA_LABELS } from './components/AccessMap.jsx'
import { COUNTIES_ERROR, COUNTY_LABEL } from './components/CountyPicker.jsx'
import { RETRY_BUTTON } from './components/LoadError.jsx'
import areasAnswer from './testdata/areas.json'
import campaignsAnswer from './testdata/campaigns.json'
import candidatesAnswer from './testdata/candidateSites.json'
import { answer, fakeApi } from './testdata/fakeApi.js'
import formAnswer from './testdata/form.json'
import login from './testdata/login.json'
import unitsAnswer from './testdata/units.json'
import sitesAnswer from './testdata/vaccinationSites.json'
import { LOADING_MSG } from './pages/ResultsPage.jsx'

const OTHER_COUNTY = '36107'
const ENDED = 'This login has ended or is not valid. Please log in again'
// each private page, and something private it asks for
const PRIVATE_PAGES = [
  ['/campaigns', CAMPAIGNS_PATH], ['/campaigns/1/results', `${CAMPAIGNS_PATH}/1`], ['/units', UNITS_PATH]]

// the answers that anyone gets, for the county the app starts with
const QUERY = `${COUNTY_ARG}=${DEFAULT_COUNTY}`
const OPEN_ANSWERS = {
  [`GET ${HELLO_PATH}`]: { hello: 'world' },
  [`GET ${FORM_PATH}`]: formAnswer,
  [`GET ${AREAS_PATH}?${QUERY}&radius=5`]: areasAnswer,
  [`GET ${SITES_PATH}?${QUERY}`]: sitesAnswer,
  [`GET ${CANDIDATES_PATH}?${QUERY}`]: candidatesAnswer,
}

// the paths that were asked for, without the county and other details
function asked(fetchMock) {
  return new Set(fetchMock.mock.calls.map(([url]) => url.replace(API_URL, '').split('?')[0]))
}

// the header checks the backend, so give it a fetch that never answers
beforeEach(() => {
  setAccount(login)
  vi.stubGlobal('fetch', vi.fn(() => new Promise(() => {})))
})

afterEach(() => {
  vi.unstubAllGlobals()
})

// render the app starting at the given url
function renderAt(url) {
  render(
    <MemoryRouter initialEntries={[url]}>
      <App />
    </MemoryRouter>,
  )
}

test('shows the app name and all nav links', () => {
  renderAt('/campaigns')
  expect(screen.getByRole('heading', { name: 'Mobile Vaccination Planner' })).toBeTruthy()
  for (const name of ['Campaigns', 'Sites', 'Map', 'Mobile units']) {
    expect(screen.getByRole('link', { name })).toBeTruthy()
  }
})

// the results used to have an address of their own
test.each(['/', '/results', '/nothing/here'])('with an account, opens the campaigns page at %s', (url) => {
  renderAt(url)
  expect(screen.getByRole('heading', { level: 2, name: 'Campaigns' })).toBeTruthy()
})

test.each(['/', '/results', '/nothing/here'])('a visitor starts on the map at %s', async (url) => {
  setAccount(null)
  fakeApi(OPEN_ANSWERS)
  renderAt(url)
  expect(await screen.findByRole('heading', { level: 2, name: 'Map' })).toBeTruthy()
})

test.each(PRIVATE_PAGES)('%s asks a visitor to log in, and then shows the page', async (url, path) => {
  setAccount(null)
  const fetchMock = fakeApi({ ...OPEN_ANSWERS, [`POST ${LOGIN_PATH}`]: login })
  const user = userEvent.setup()
  renderAt(url)
  expect(screen.getByText(PRIVATE_MSG)).toBeTruthy()
  await waitFor(() => expect(asked(fetchMock)).toEqual(new Set([HELLO_PATH, FORM_PATH])))
  await user.type(screen.getByLabelText(USERNAME_LABEL), login.username)
  await user.type(screen.getByLabelText(PASSWORD_LABEL), 'a long password')
  await user.click(screen.getByRole('button', { name: LOG_IN }))
  await waitFor(() => expect(asked(fetchMock)).toContain(path))
  expect(screen.queryByText(PRIVATE_MSG)).toBeNull()
  expect(screen.getByText(login.username)).toBeTruthy()
})

test.each([['Map', [AREAS_PATH, SITES_PATH, CANDIDATES_PATH]], ['Sites', [SITES_PATH]]])(
  'a visitor can use the %s page, which asks for nothing private', async (name, paths) => {
    setAccount(null)
    const fetchMock = fakeApi(OPEN_ANSWERS)
    renderAt(`/${name.toLowerCase()}`)
    expect(await screen.findByRole('heading', { level: 2, name })).toBeTruthy()
    await waitFor(() => expect(asked(fetchMock)).toEqual(new Set([HELLO_PATH, FORM_PATH, ...paths])))
    // nor does it send a login
    expect(fetchMock.mock.calls.filter(([, { headers }]) => headers)).toEqual([])
  })

test('the header has a link to log in, or who is logged in', async () => {
  setAccount(null)
  const [{ name }] = campaignsAnswer[CAMPAIGNS_KEY]
  fakeApi({ ...OPEN_ANSWERS, [`GET ${CAMPAIGNS_PATH}`]: campaignsAnswer, [`GET ${UNITS_PATH}`]: unitsAnswer })
  const user = userEvent.setup()
  renderAt('/map')
  await user.click(screen.getByRole('link', { name: LOG_IN }))
  expect(screen.getByText(PRIVATE_MSG)).toBeTruthy()
  act(() => setAccount(login))
  expect(screen.getByText(login.username)).toBeTruthy()
  expect(screen.queryByRole('link', { name: LOG_IN })).toBeNull()
  expect(await screen.findByText(name)).toBeTruthy()
  await user.click(screen.getByRole('button', { name: LOG_OUT }))
  expect(getAccount()).toBeNull()
  expect(screen.queryByText(login.username)).toBeNull()
  expect(screen.queryByText(name)).toBeNull()
  expect(screen.getByText(PRIVATE_MSG)).toBeTruthy()
  // the person ended it
  expect(screen.queryByText(ENDED_MSG)).toBeNull()
})

test('nothing of the last person stays for the next one', async () => {
  const [mine, theirs] = campaignsAnswer[CAMPAIGNS_KEY]
  const answers = { ...OPEN_ANSWERS, [`GET ${UNITS_PATH}`]: unitsAnswer }
  let finish
  fakeApi({ ...answers, [`GET ${CAMPAIGNS_PATH}`]: { [CAMPAIGNS_KEY]: [mine] } })
  renderAt('/campaigns')
  expect(await screen.findByText(mine.name)).toBeTruthy()
  fakeApi({ ...answers, [`GET ${CAMPAIGNS_PATH}`]: () => new Promise((resolve) => { finish = resolve }) })
  // as from another tab, so without a visitor in between
  act(() => setAccount({ username: 'nihaa', token: 'theirs' }))
  expect(screen.queryByText(mine.name)).toBeNull()
  await waitFor(() => expect(finish).toBeTruthy())
  await act(async () => finish(answer(200, { [CAMPAIGNS_KEY]: [theirs] })))
  expect(await screen.findByText(theirs.name)).toBeTruthy()
})

test('once a login has ended, the map loads again as for a visitor', async () => {
  const visitors = fakeApi(OPEN_ANSWERS)
  vi.stubGlobal('fetch', vi.fn((url, options) => (
    // the API refuses it wherever it looks at the login
    options.headers?.Authorization && ![HELLO_PATH, FORM_PATH].includes(url.replace(API_URL, ''))
      ? Promise.resolve(answer(401, { message: ENDED })) : visitors(url, options))))
  renderAt('/map')
  await waitFor(() => expect(getAccount()).toBeNull())
  const served = areasAnswer[AREAS_KEY].filter((area) => area.has_access).length
  expect(await screen.findByText(`${AREA_LABELS.served} (${served})`)).toBeTruthy()
  expect(screen.queryByText(new RegExp(ENDED))).toBeNull()
  expect(screen.getByRole('link', { name: LOG_IN })).toBeTruthy()
  // until the person logs in again
  expect(screen.getByRole('alert').textContent).toBe(ENDED_MSG)
  act(() => setAccount(login))
  expect(screen.queryByText(ENDED_MSG)).toBeNull()
})

test.each(PRIVATE_PAGES)('once a login has ended, %s asks to log in again', async (url) => {
  const refuse = () => answer(401, { message: ENDED })
  fakeApi(Object.fromEntries([
    CAMPAIGNS_PATH, `${CAMPAIGNS_PATH}/1`, UNITS_PATH, `${SITES_PATH}?${QUERY}`, `${CANDIDATES_PATH}?${QUERY}`,
  ].map((path) => [`GET ${path}`, refuse])))
  renderAt(url)
  expect(await screen.findByText(PRIVATE_MSG)).toBeTruthy()
  expect(screen.getByRole('alert').textContent).toBe(ENDED_MSG)
  expect(getAccount()).toBeNull()
})

test('opens the results of a campaign at its address', () => {
  renderAt('/campaigns/1/results')
  expect(screen.getByText(LOADING_MSG)).toBeTruthy()
  expect(screen.getByRole('link', { name: 'Campaigns' }).className).toBe('active')
})

test.each(['Sites', 'Mobile units'])('clicking a nav link opens that page: %s', async (name) => {
  const user = userEvent.setup()
  renderAt('/campaigns')
  await user.click(screen.getByRole('link', { name }))
  expect(await screen.findByRole('heading', { level: 2, name })).toBeTruthy()
})

test('the county stays picked on another page and back', async () => {
  const sites = (county) => `GET ${SITES_PATH}?${COUNTY_ARG}=${county}`
  const fetchMock = fakeApi({
    [`GET ${FORM_PATH}`]: formAnswer,
    [sites(DEFAULT_COUNTY)]: { [SITES_KEY]: [] },
    [sites(OTHER_COUNTY)]: { [SITES_KEY]: [] },
  })
  const user = userEvent.setup()
  renderAt('/sites')
  const picker = await screen.findByRole('combobox', { name: COUNTY_LABEL })
  await waitFor(() => expect(picker.disabled).toBe(false))
  expect(picker.value).toBe(DEFAULT_COUNTY)
  await user.selectOptions(picker, OTHER_COUNTY)
  await user.click(screen.getByRole('link', { name: 'Campaigns' }))
  await screen.findByRole('heading', { level: 2, name: 'Campaigns' })
  fetchMock.mockClear()
  await user.click(screen.getByRole('link', { name: 'Sites' }))
  await screen.findByRole('heading', { level: 2, name: 'Sites' })
  expect(screen.getByLabelText(COUNTY_LABEL).value).toBe(OTHER_COUNTY)
  // and its sites are the ones asked for
  expect(fetchMock.mock.calls.map(([url]) => url)).toEqual(
    [expect.stringContaining(`${COUNTY_ARG}=${OTHER_COUNTY}`)])
  // on the map too
  await user.click(screen.getByRole('link', { name: 'Map' }))
  await screen.findByRole('heading', { level: 2, name: 'Map' })
  expect(screen.getByLabelText(COUNTY_LABEL).value).toBe(OTHER_COUNTY)
  await waitFor(() => expect(fetchMock.mock.calls.map(([url]) => url)).toContainEqual(
    expect.stringContaining(`${AREAS_PATH}?${COUNTY_ARG}=${OTHER_COUNTY}`)))
})

test('still shows the pages when the backend is down, and recovers', async () => {
  vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Failed to fetch')))
  renderAt('/sites')
  expect(await screen.findByText(`${COUNTIES_ERROR}: ${NO_ANSWER_MSG}`)).toBeTruthy()
  expect(screen.getByRole('heading', { level: 2, name: 'Sites' })).toBeTruthy()
  // once it's back, the counties can be loaded without opening the app again
  fakeApi({ [`GET ${FORM_PATH}`]: formAnswer })
  const [retryCounties] = screen.getAllByRole('button', { name: RETRY_BUTTON })
  await userEvent.click(retryCounties)
  await waitFor(() => expect(screen.getByLabelText(COUNTY_LABEL).disabled).toBe(false))
})
