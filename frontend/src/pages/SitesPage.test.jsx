import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'
import { COUNTY_ARG, SITES_KEY, SITES_PATH } from '../api/client.js'
import { ADD_BUTTON, LABELS } from '../components/AddSiteForm.jsx'
import { ACTIVE } from '../components/SitesTable.jsx'
import mockSites from '../data/mockSites.js'
import { answer, fakeApi } from '../testdata/fakeApi.js'
import SitesPage, { ERROR_MSG, LOADING_MSG } from './SitesPage.jsx'

const COUNTY = '36007'
const OTHER_COUNTY = '36107'
const OTHER_SITES = [{ ...mockSites[0], id: '9', name: 'Other County Pharmacy' }]
const NEW_SITE = { name: 'New Clinic', address: '5 New St', capacity: 80 }
const REASON = 'out of order'

function sitesRequest(county) {
  return `GET ${SITES_PATH}?${COUNTY_ARG}=${county}`
}

// fake backend with sites in two counties
function fakeSites() {
  return fakeApi({
    [sitesRequest(COUNTY)]: { [SITES_KEY]: mockSites },
    [sitesRequest(OTHER_COUNTY)]: { [SITES_KEY]: OTHER_SITES },
  })
}

afterEach(() => {
  vi.unstubAllGlobals()
})

test('shows loading while waiting for the backend', () => {
  // fetch that never answers
  vi.stubGlobal('fetch', vi.fn(() => new Promise(() => {})))
  render(<SitesPage county={COUNTY} />)
  expect(screen.getByText(LOADING_MSG)).toBeTruthy()
})

test('shows the sites from the backend', async () => {
  fakeSites()
  render(<SitesPage county={COUNTY} />)
  for (const site of mockSites) {
    expect(await screen.findByText(site.name)).toBeTruthy()
  }
  // +1 for the header row
  expect(screen.getAllByRole('row')).toHaveLength(mockSites.length + 1)
  expect(screen.queryByText(LOADING_MSG)).toBeNull()
})

test('shows why the sites cannot be loaded', async () => {
  fakeApi({ [sitesRequest(COUNTY)]: () => answer(500, { message: REASON }) })
  render(<SitesPage county={COUNTY} />)
  expect(await screen.findByText(`${ERROR_MSG}: ${REASON}`)).toBeTruthy()
  expect(screen.queryByText(LOADING_MSG)).toBeNull()
})

// fill in the form and click add
async function addNewSite() {
  const user = userEvent.setup()
  await user.type(screen.getByLabelText(LABELS.name), NEW_SITE.name)
  await user.type(screen.getByLabelText(LABELS.address), NEW_SITE.address)
  await user.type(screen.getByLabelText(LABELS.capacity), String(NEW_SITE.capacity))
  await user.click(screen.getByRole('button', { name: ADD_BUTTON }))
}

test('a site can be added even if the others cannot be loaded', async () => {
  fakeApi({ [sitesRequest(COUNTY)]: () => answer(500, { message: REASON }) })
  render(<SitesPage county={COUNTY} />)
  await screen.findByText(`${ERROR_MSG}: ${REASON}`)
  await addNewSite()
  expect(screen.getByRole('row', { name: new RegExp(NEW_SITE.name) })).toBeTruthy()
})

test('adding a site puts a new active row in the table of its county only', async () => {
  fakeSites()
  const page = render(<SitesPage county={COUNTY} />)
  // wait for the sites to load first
  await screen.findByText(mockSites[0].name)
  await addNewSite()
  expect(screen.getAllByRole('row')).toHaveLength(mockSites.length + 2)
  const row = screen.getByRole('row', { name: new RegExp(NEW_SITE.name) })
  expect(within(row).getByText(ACTIVE)).toBeTruthy()
  page.rerender(<SitesPage county={OTHER_COUNTY} />)
  expect(await screen.findByText(OTHER_SITES[0].name)).toBeTruthy()
  expect(screen.getAllByRole('row')).toHaveLength(OTHER_SITES.length + 1)
})
