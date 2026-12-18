import { act, cleanup, render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, useLocation } from 'react-router-dom'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { getAccount, setAccount } from './account.js'
import {
  API_URL, AREAS_KEY, AREAS_PATH, CAMPAIGNS_KEY, CAMPAIGNS_PATH, CANDIDATES_PATH, COUNTIES_PATH, COUNTY_ARG,
  DEPLOYMENTS_PATH, FORM_PATH, HELLO_PATH, LOGIN_PATH, NO_ANSWER_MSG, SITES_KEY, SITES_PATH, UNITS_KEY, UNITS_PATH,
} from './api/client.js'
import App, { DEFAULT_COUNTY, ENDED_MSG } from './App.jsx'
import { LOG_IN, PASSWORD_LABEL, PRIVATE_MSG, USERNAME_LABEL } from './components/AccountForm.jsx'
import { AREA_LABELS } from './components/AccessMap.jsx'
import { COUNTIES_ERROR, COUNTY_LABEL } from './components/CountyPicker.jsx'
import { BROKEN_TITLE, MAP_LINK } from './components/ErrorPage.jsx'
import { LOG_OUT } from './components/Header.jsx'
import { RETRY_BUTTON } from './components/LoadError.jsx'
import areasAnswer from './testdata/areas.json'
import { noProblems } from './testdata/axe.js'
import campaign from './testdata/campaign.json'
import campaignsAnswer from './testdata/campaigns.json'
import candidatesAnswer from './testdata/candidateSites.json'
import countiesAnswer from './testdata/counties.json'
import deployment from './testdata/deployment.json'
import { answer, fakeApi } from './testdata/fakeApi.js'
import formAnswer from './testdata/form.json'
import login from './testdata/login.json'
import route from './testdata/route.json'
import scenariosAnswer from './testdata/scenarios.json'
import unitsAnswer from './testdata/units.json'
import sitesAnswer from './testdata/vaccinationSites.json'
import { HOME_TITLE, MAP_TITLE, NOT_FOUND_TITLE, SITE_NAME } from './pages.js'
import { EXAMPLE_TITLE } from './pages/ExamplePage.jsx'
import { LOADING_MSG } from './pages/ResultsPage.jsx'

const OTHER_COUNTY = '36107'
const RESULTS_URL = `/campaigns/${campaign.id}/results`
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

// gets every address the app is at
const address = vi.fn()
function Address() {
  const { pathname, search } = useLocation()
  address(pathname + search)
}

// render the app starting at the given url
function renderAt(url) {
  return render(
    <MemoryRouter initialEntries={[url]}>
      <App />
      <Address />
    </MemoryRouter>,
  )
}

test('shows the app name and all nav links', () => {
  renderAt('/campaigns')
  expect(screen.getByRole('link', { name: SITE_NAME })).toBeTruthy()
  for (const name of ['Campaigns', 'Sites', 'Map', 'Mobile units']) {
    expect(screen.getByRole('link', { name })).toBeTruthy()
  }
})

test('with an account, opens the campaigns page at /', () => {
  renderAt('/')
  expect(screen.getByRole('heading', { level: 1, name: 'Campaigns' })).toBeTruthy()
})

test('a visitor starts on the home page at /', async () => {
  setAccount(null)
  fakeApi(OPEN_ANSWERS)
  renderAt('/')
  expect(await screen.findByRole('heading', { level: 1, name: HOME_TITLE })).toBeTruthy()
})

// the results used to have an address of their own
test.each(['/results', '/nothing/here'])('an unknown address says so, and where to go next: %s', (url) => {
  for (const account of [login, null]) {
    setAccount(account)
    const page = renderAt(url)
    expect(screen.getByRole('heading', { level: 1, name: NOT_FOUND_TITLE })).toBeTruthy()
    expect(screen.getByRole('link', { name: MAP_LINK }).getAttribute('href')).toBe('/map')
    page.unmount()
  }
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

test.each([['Map', [AREAS_PATH, SITES_PATH, CANDIDATES_PATH], MAP_TITLE], ['Sites', [SITES_PATH], 'Sites']])(
  'a visitor can use the %s page, which asks for nothing private', async (name, paths, title) => {
    setAccount(null)
    const fetchMock = fakeApi(OPEN_ANSWERS)
    renderAt(`/${name.toLowerCase()}`)
    expect(await screen.findByRole('heading', { level: 1, name: title })).toBeTruthy()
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
  act(() => setAccount({ username: 'plan', token: 'theirs' }))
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
  await waitFor(() => expect(screen.getByText(AREA_LABELS.served).closest('li').textContent).toBe(`${AREA_LABELS.served}${served}`))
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
  expect(await screen.findByRole('heading', { level: 1, name })).toBeTruthy()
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
  await screen.findByRole('heading', { level: 1, name: 'Campaigns' })
  fetchMock.mockClear()
  await user.click(screen.getByRole('link', { name: 'Sites' }))
  await screen.findByRole('heading', { level: 1, name: 'Sites' })
  expect(screen.getByLabelText(COUNTY_LABEL).value).toBe(OTHER_COUNTY)
  // and its sites are the ones asked for
  expect(fetchMock.mock.calls.map(([url]) => url)).toEqual(
    [expect.stringContaining(`${COUNTY_ARG}=${OTHER_COUNTY}`)])
  // on the map too
  await user.click(screen.getByRole('link', { name: 'Map' }))
  await screen.findByRole('heading', { level: 1, name: MAP_TITLE })
  expect(screen.getByLabelText(COUNTY_LABEL).value).toBe(OTHER_COUNTY)
  await waitFor(() => expect(fetchMock.mock.calls.map(([url]) => url)).toContainEqual(
    expect.stringContaining(`${AREAS_PATH}?${COUNTY_ARG}=${OTHER_COUNTY}`)))
})

test('still shows the pages when the backend is down, and recovers', async () => {
  vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Failed to fetch')))
  renderAt('/sites')
  expect(await screen.findByText(`${COUNTIES_ERROR}: ${NO_ANSWER_MSG}`)).toBeTruthy()
  expect(screen.getByRole('heading', { level: 1, name: 'Sites' })).toBeTruthy()
  // once it's back, the counties can be loaded without opening the app again
  fakeApi({ [`GET ${FORM_PATH}`]: formAnswer })
  const [retryCounties] = screen.getAllByRole('button', { name: RETRY_BUTTON })
  await userEvent.click(retryCounties)
  await waitFor(() => expect(screen.getByLabelText(COUNTY_LABEL).disabled).toBe(false))
})

test('each page has a title of its own in the tab, and the focus after a click', async () => {
  fakeApi({ ...OPEN_ANSWERS, [`GET ${CAMPAIGNS_PATH}`]: campaignsAnswer, [`GET ${UNITS_PATH}`]: unitsAnswer })
  const user = userEvent.setup()
  renderAt('/sites')
  expect(document.title).toBe('Sites | Mobile Vaccination Planner')
  // the first page leaves the focus to the browser
  expect(document.activeElement).toBe(document.body)
  await user.click(screen.getByRole('link', { name: 'Mobile units' }))
  expect(document.title).toBe('Mobile units | Mobile Vaccination Planner')
  expect(document.activeElement).toBe(screen.getByRole('heading', { level: 1, name: 'Mobile units' }))
})

test('a visitor comes back to the private page that was asked for', async () => {
  setAccount(null)
  const fetchMock = fakeApi(OPEN_ANSWERS)
  renderAt('/units?from=mail')
  expect(await screen.findByRole('heading', { level: 1, name: LOG_IN })).toBeTruthy()
  await waitFor(() => expect(asked(fetchMock)).toEqual(new Set([HELLO_PATH, FORM_PATH])))
  act(() => setAccount(login))
  expect(await screen.findByRole('heading', { level: 1, name: 'Mobile units' })).toBeTruthy()
  expect(address).toHaveBeenLastCalledWith('/units?from=mail')
})

test.each([['/map', MAP_TITLE], ['/campaigns/1/results', 'Results']])('%s has a title while it loads, and if it fails', async (url, title) => {
  renderAt(url)
  expect(screen.getByRole('heading', { level: 1, name: title })).toBeTruthy()
  cleanup()
  vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Failed to fetch')))
  renderAt(url)
  expect((await screen.findAllByText(new RegExp(NO_ANSWER_MSG))).length).toBeGreaterThan(0)
  expect(screen.getByRole('heading', { level: 1, name: title })).toBeTruthy()
})

test('logging out on an open page puts the focus on its title', async () => {
  fakeApi(OPEN_ANSWERS)
  const user = userEvent.setup()
  renderAt('/sites')
  await user.click(screen.getByRole('button', { name: LOG_OUT }))
  expect(document.activeElement).toBe(screen.getByRole('heading', { level: 1, name: 'Sites' }))
})

test('a page that fails says so, and the others still work', async () => {
  // react tells the console about it
  vi.spyOn(console, 'error').mockImplementation(() => {})
  fakeApi({ ...OPEN_ANSWERS, [`GET ${UNITS_PATH}`]: { [UNITS_KEY]: [null] } })
  const user = userEvent.setup()
  renderAt('/units')
  expect(await screen.findByRole('heading', { level: 1, name: BROKEN_TITLE })).toBeTruthy()
  await user.click(screen.getByRole('link', { name: 'Sites' }))
  expect(await screen.findByRole('heading', { level: 1, name: 'Sites' })).toBeTruthy()
  expect(screen.queryByText(BROKEN_TITLE)).toBeNull()
  vi.restoreAllMocks()
})

test.each(['/', '/map', '/sites', '/campaigns', RESULTS_URL, '/units', '/login', '/signup', '/nothing/here'])(
  'axe finds nothing wrong with the whole page at %s', async (url) => {
    setAccount(['/', '/login', '/signup'].includes(url) ? null : login)
    fakeApi({
      ...OPEN_ANSWERS,
      [`GET ${COUNTIES_PATH}`]: countiesAnswer,
      [`GET ${CAMPAIGNS_PATH}`]: campaignsAnswer,
      [`GET ${UNITS_PATH}`]: unitsAnswer,
      [`GET ${CAMPAIGNS_PATH}/${campaign.id}`]: campaign,
      [`GET ${CAMPAIGNS_PATH}/${campaign.id}/deployment`]: deployment,
      [`GET ${CAMPAIGNS_PATH}/${campaign.id}/scenarios`]: scenariosAnswer,
      [`GET ${DEPLOYMENTS_PATH}/${deployment.id}/route`]: route,
      [`GET ${CANDIDATES_PATH}?${COUNTY_ARG}=${campaign.county_fips}`]: candidatesAnswer,
    })
    const { container } = renderAt(url)
    await waitFor(() => expect(container.textContent).not.toContain('Loading'))
    expect(await noProblems(container)).toEqual([])
  })

test("the map's address has the county, and picking another changes it", async () => {
  const sites = (county) => [`GET ${AREAS_PATH}?${COUNTY_ARG}=${county}&radius=5`, `GET ${SITES_PATH}?${COUNTY_ARG}=${county}`, `GET ${CANDIDATES_PATH}?${COUNTY_ARG}=${county}`]
  fakeApi({ ...OPEN_ANSWERS, ...Object.fromEntries([areasAnswer, sitesAnswer, candidatesAnswer].map((data, i) => [sites(OTHER_COUNTY)[i], data])) })
  const user = userEvent.setup()
  renderAt(`/map?county=${OTHER_COUNTY}`)
  const picker = await screen.findByRole('combobox', { name: COUNTY_LABEL })
  await waitFor(() => expect(picker.value).toBe(OTHER_COUNTY))
  await user.selectOptions(picker, DEFAULT_COUNTY)
  await waitFor(() => expect(address).toHaveBeenLastCalledWith(`/map?county=${DEFAULT_COUNTY}`))
  expect(picker.value).toBe(DEFAULT_COUNTY)
  // it's the picked one on the other pages too
  await user.selectOptions(picker, OTHER_COUNTY)
  await user.click(screen.getByRole('link', { name: 'Sites' }))
  expect((await screen.findByRole('combobox', { name: COUNTY_LABEL })).value).toBe(OTHER_COUNTY)
})

test('a county that does not exist is ignored', async () => {
  fakeApi(OPEN_ANSWERS)
  renderAt('/map?county=99999')
  const picker = await screen.findByRole('combobox', { name: COUNTY_LABEL })
  await waitFor(() => expect(picker.disabled).toBe(false))
  expect(picker.value).toBe(DEFAULT_COUNTY)
})

// the pages about the app, and the heading each one opens with
const ABOUT_PAGES = [
  ['/how-it-works', 'How it works'], ['/data', 'Data and limits'], ['/example', EXAMPLE_TITLE], ['/privacy', 'Privacy and terms'],
  ['/accessibility', 'Accessibility']]

test.each(ABOUT_PAGES)('%s opens its page, for a visitor and with an account', async (url, title) => {
  for (const account of [null, login]) {
    setAccount(account)
    const page = renderAt(url)
    expect(await screen.findByRole('heading', { level: 1, name: title })).toBeTruthy()
    page.unmount()
  }
})

test('the username leads to the account page, which a visitor can only see after logging in', async () => {
  fakeApi({ [`GET ${CAMPAIGNS_PATH}`]: campaignsAnswer, [`GET ${UNITS_PATH}`]: unitsAnswer })
  const user = userEvent.setup()
  renderAt('/map')
  await user.click(within(screen.getByRole('banner')).getByRole('link', { name: login.username }))
  expect(await screen.findByRole('heading', { level: 1, name: 'Your account' })).toBeTruthy()
  expect(await screen.findByText(`${campaignsAnswer[CAMPAIGNS_KEY].length} of 20`)).toBeTruthy()
  // log out on the page itself
  await user.click(within(screen.getByRole('main')).getByRole('button', { name: LOG_OUT }))
  expect(await screen.findByRole('heading', { level: 1, name: LOG_IN })).toBeTruthy()
  expect(address).toHaveBeenLastCalledWith('/login?next=%2Faccount')
})

test('the header and the footer have each link once', () => {
  for (const account of [null, login]) {
    setAccount(account)
    const page = renderAt('/data')
    const links = ['banner', 'contentinfo'].flatMap((role) => within(screen.getByRole(role)).getAllByRole('link'))
      .map((link) => link.getAttribute('href'))
    expect(new Set(links).size).toBe(links.length)
    expect(within(screen.getByRole('contentinfo')).getAllByRole('link').map((link) => [link.textContent, link.getAttribute('href')])).toEqual([
      ['immunization clinics', 'https://www.nyc.gov/site/doh/services/immunization-clinics.page'],
      ["your county's health department", 'https://www.health.ny.gov/contact/contact_information/'],
      ['Data and limits', '/data'], ['Privacy and terms', '/privacy'], ['Accessibility', '/accessibility']])
    // with spaces between them, also without styles
    expect(screen.getByRole('link', { name: 'Privacy and terms' }).closest('p').textContent).toBe('Data and limits Privacy and terms Accessibility')
    page.unmount()
  }
})

test.each(ABOUT_PAGES)('%s gets the focus on its title, also when it comes later', async (url, title) => {
  setAccount(null)
  const user = userEvent.setup()
  renderAt('/sites')
  // the header has two of them, the footer three
  await user.click([...document.querySelectorAll('header a, footer a')].find((link) => link.getAttribute('href') === url))
  const heading = await screen.findByRole('heading', { level: 1, name: title })
  await waitFor(() => expect(document.activeElement).toBe(heading))
})
