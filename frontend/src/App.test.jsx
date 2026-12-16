import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { AREAS_PATH, COUNTY_ARG, FORM_PATH, NO_ANSWER_MSG, SITES_KEY, SITES_PATH } from './api/client.js'
import App, { DEFAULT_COUNTY } from './App.jsx'
import { COUNTIES_ERROR, COUNTY_LABEL } from './components/CountyPicker.jsx'
import { RETRY_BUTTON } from './components/LoadError.jsx'
import { fakeApi } from './testdata/fakeApi.js'
import formAnswer from './testdata/form.json'
import { LOADING_MSG } from './pages/ResultsPage.jsx'

const OTHER_COUNTY = '36107'

// the header checks the backend, so give it a fetch that never answers
beforeEach(() => {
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
test.each(['/', '/results', '/nothing/here'])('opens the campaigns page at %s', (url) => {
  renderAt(url)
  expect(screen.getByRole('heading', { level: 2, name: 'Campaigns' })).toBeTruthy()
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
