import { act, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, useLocation } from 'react-router-dom'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { setAccount } from '../account.js'
import {
  API_URL, AREAS_KEY, AREAS_PATH, CAMPAIGNS_KEY, CAMPAIGNS_PATH, CANDIDATES_PATH, COUNTY_ARG,
  FORM_KEY, RADIUS_ARG, SITES_KEY, SITES_PATH,
} from '../api/client.js'
import {
  AREA_LABELS, AREAS_ERROR, CANDIDATES_ERROR, LOADING_MSG, SITES_ERROR, SITE_LABELS,
} from '../components/AccessMap.jsx'
import { areaName, formatCount, formatName } from '../format.js'
import areasAnswer from '../testdata/areas.json'
import campaign from '../testdata/campaign.json'
import candidatesAnswer from '../testdata/candidateSites.json'
import deployment from '../testdata/deployment.json'
import { answer, fakeApi } from '../testdata/fakeApi.js'
import formAnswer from '../testdata/form.json'
import login from '../testdata/login.json'
import sitesAnswer from '../testdata/vaccinationSites.json'
import MapPage, {
  CAMPAIGNS_ERROR, CAMPAIGN_ERROR, CAMPAIGN_LABEL, FORM_ERROR, NO_CAMPAIGN, RADIUS_BUTTON,
} from './MapPage.jsx'
import { NO_RESULTS_MSG } from './ResultsPage.jsx'

const FIELDS = formAnswer[FORM_KEY]
const FORM = { data: FIELDS, error: null, loading: false }
const RADIUS = FIELDS.find((field) => field.fld_nm === 'radius_km')
const COUNTY = campaign.county_fips
const PICKER = 'county picker'
const AREAS = areasAnswer[AREAS_KEY]
const SERVED = AREAS.filter((area) => area.has_access)
// the areas that gain access, from the results
const GAINING = deployment.selected_sites.flatMap((site) => site.new_area_ids)
const REASON = 'out of order'
// a campaign with other settings than the page starts with
const SMALL_RADIUS = RADIUS.default / 2

const areasRequest = (county, radius) => `GET ${AREAS_PATH}?${COUNTY_ARG}=${county}&${RADIUS_ARG}=${radius}`
const refuse = () => answer(500, { message: REASON })

function answersFor(county = COUNTY, radius = RADIUS.default) {
  return {
    [`GET ${CAMPAIGNS_PATH}`]: { [CAMPAIGNS_KEY]: [campaign, { ...campaign, id: 'draft', name: 'A draft', deployment_id: null }] },
    [areasRequest(county, radius)]: areasAnswer,
    [`GET ${SITES_PATH}?${COUNTY_ARG}=${county}`]: sitesAnswer,
    [`GET ${CANDIDATES_PATH}?${COUNTY_ARG}=${county}`]: candidatesAnswer,
    [`GET ${CAMPAIGNS_PATH}/${campaign.id}`]: campaign,
    [`GET ${CAMPAIGNS_PATH}/${campaign.id}/deployment`]: deployment,
  }
}

function Address() {
  const { pathname, search } = useLocation()
  return <output>{pathname + search}</output>
}

// show the map at this address, with these answers
function open(address = '/map', answers = {}, form = FORM) {
  const fetchMock = fakeApi({ ...answersFor(), ...answers })
  const { container } = render(
    <MemoryRouter initialEntries={[address]}>
      <MapPage form={form} county={COUNTY} countyPicker={<p>{PICKER}</p>} />
      <Address />
    </MemoryRouter>,
  )
  return { container, fetchMock, user: userEvent.setup() }
}

const people = (areas) => formatCount(areas.reduce((sum, { population }) => sum + population, 0))
const title = () => screen.getByRole('heading', { level: 1 }).textContent.replaceAll('\u00a0', ' ')

// how many dots of this kind are on the map
function drawn(container, kind) {
  return container.querySelectorAll(`.map path.${kind}, .map div.${kind}`).length
}

async function expectDrawn(container, counts) {
  await waitFor(() => expect(
    Object.fromEntries(Object.keys(counts).map((kind) => [kind, drawn(container, kind)]))).toEqual(counts),
  // hundreds of dots take a while on a slow computer
  { timeout: 10000 })
}

function legend() {
  return screen.getAllByRole('listitem').map((item) => item.textContent)
}

beforeEach(() => setAccount(login))

afterEach(() => {
  vi.unstubAllGlobals()
})

// the address can be one that someone with an account has sent
test.each(['/map', `/map?campaign=${campaign.id}`])(
  'a visitor sees who has access, and is never asked for a campaign: %s', async (address) => {
    setAccount(null)
    const { container, fetchMock } = open(address)
    await expectDrawn(container, {
      served: SERVED.length, gains: 0, none: AREAS.length - SERVED.length, chosen: 0,
      vaccination: sitesAnswer[SITES_KEY].length, candidate: candidatesAnswer[SITES_KEY].length,
    })
    expect(screen.queryByLabelText(CAMPAIGN_LABEL)).toBeNull()
    expect(screen.getByText(PICKER)).toBeTruthy()
    const asked = fetchMock.mock.calls.map(([url]) => url)
    expect(asked).toHaveLength(3)
    expect(asked.filter((url) => url.includes(CAMPAIGNS_PATH))).toEqual([])
  })

test('shows who has access in the picked county, and the sites', async () => {
  const { container } = open()
  await expectDrawn(container, {
    served: SERVED.length, gains: 0, none: AREAS.length - SERVED.length, chosen: 0,
    vaccination: sitesAnswer[SITES_KEY].length, candidate: candidatesAnswer[SITES_KEY].length,
  })
  expect(screen.getByText(PICKER)).toBeTruthy()
  const without = AREAS.filter((area) => !area.has_access)
  expect(title()).toBe(`${people(without)} people in Broome County have no vaccination site within 5 km`)
  expect(legend()).toEqual([
    `${AREA_LABELS.none}${AREAS.length - SERVED.length}`,
    `${AREA_LABELS.served}${SERVED.length}`,
    `${SITE_LABELS.vaccination}${sitesAnswer[SITES_KEY].length}`,
    `${SITE_LABELS.candidate}${candidatesAnswer[SITES_KEY].length}`])
})

test('each area has its own label and size, the biggest at the bottom', async () => {
  const { container } = open()
  await expectDrawn(container, { none: AREAS.length - SERVED.length })
  const paths = [...container.querySelectorAll('.map path.served, .map path.none')]
  const inOrder = AREAS.toSorted((a, b) => b.population - a.population)
  expect(paths.map((path) => path.classList.contains('served'))).toEqual(
    inOrder.map((area) => area.has_access))
  for (const i of [0, paths.length - 1]) {
    fireEvent.mouseOver(paths[i])
    const label = container.querySelector('.leaflet-tooltip').textContent
    expect(label).toContain(areaName(inOrder[i]))
    expect(label).toContain(`${formatCount(inOrder[i].population)} people`)
    fireEvent.mouseOut(paths[i])
  }
})

test('a site without an address is labelled with its name', async () => {
  const [site] = sitesAnswer[SITES_KEY]
  const { container } = open('/map', {
    [`GET ${SITES_PATH}?${COUNTY_ARG}=${COUNTY}`]: { [SITES_KEY]: [{ ...site, address: '' }] } })
  await expectDrawn(container, { vaccination: 1 })
  fireEvent.mouseOver(container.querySelector('.map path.vaccination'))
  expect(container.querySelector('.leaflet-tooltip').textContent).toBe(formatName(site.name))
})

test('waits for everything before it draws and counts', async () => {
  let finish
  const { container } = open('/map', {
    [areasRequest(COUNTY, RADIUS.default)]: () => new Promise((resolve) => { finish = resolve }) })
  await waitFor(() => expect(legend().join()).toContain(`${SITE_LABELS.candidate}${candidatesAnswer[SITES_KEY].length}`))
  expect(screen.getByText(LOADING_MSG)).toBeTruthy()
  // 0 without access would be good news
  expect(legend().slice(0, 2)).toEqual([AREA_LABELS.none, AREA_LABELS.served])
  await expectDrawn(container, { served: 0, none: 0, candidate: 0, vaccination: 0 })
  await act(async () => finish(refuse()))
  // the sites still show without the areas
  await expectDrawn(container, {
    served: 0, candidate: candidatesAnswer[SITES_KEY].length, vaccination: sitesAnswer[SITES_KEY].length })
  expect(legend().slice(0, 2)).toEqual([AREA_LABELS.none, AREA_LABELS.served])
  expect(screen.queryByText(LOADING_MSG)).toBeNull()
})

test('a closed vaccination site is not shown', async () => {
  const [closed, ...others] = sitesAnswer[SITES_KEY]
  const { container } = open('/map', {
    [`GET ${SITES_PATH}?${COUNTY_ARG}=${COUNTY}`]: { [SITES_KEY]: [{ ...closed, active: false }, ...others] } })
  await expectDrawn(container, { vaccination: others.length })
})

test.each(['vaccination', 'candidate'])('sites can be hidden: %s', async (kind) => {
  const { container, user } = open()
  const all = { vaccination: sitesAnswer[SITES_KEY].length, candidate: candidatesAnswer[SITES_KEY].length }
  await expectDrawn(container, all)
  const box = screen.getByRole('checkbox', { name: new RegExp(SITE_LABELS[kind]) })
  await user.click(box)
  await expectDrawn(container, { ...all, [kind]: 0, served: SERVED.length })
  await user.click(box)
  await expectDrawn(container, all)
})

test('another radius asks the backend again', async () => {
  const fewer = AREAS.map((area) => ({ ...area, has_access: false }))
  const { container, user } = open('/map', { [areasRequest(COUNTY, SMALL_RADIUS)]: { [AREAS_KEY]: fewer } })
  await expectDrawn(container, { served: SERVED.length })
  const box = screen.getByLabelText(RADIUS.question)
  expect(box.value).toBe(String(RADIUS.default))
  await user.clear(box)
  await user.type(box, String(SMALL_RADIUS))
  await user.click(screen.getByRole('button', { name: RADIUS_BUTTON }))
  await expectDrawn(container, { served: 0, none: AREAS.length })
  expect(screen.getByLabelText(RADIUS.question).value).toBe(String(SMALL_RADIUS))
})

test('a campaign shows who gains access and its sites, with its own settings', async () => {
  const settings = { ...deployment.settings, radius_km: SMALL_RADIUS }
  // edited since, which the results don't know about
  const { container, fetchMock } = open(`/map?campaign=${campaign.id}`, {
    [areasRequest(COUNTY, SMALL_RADIUS)]: areasAnswer,
    [`GET ${CAMPAIGNS_PATH}/${campaign.id}/deployment`]: { ...deployment, settings } })
  await expectDrawn(container, {
    served: SERVED.length, gains: GAINING.length, none: AREAS.length - SERVED.length - GAINING.length,
    chosen: deployment.selected_sites.length })
  // as the backend has counted it
  expect(title()).toBe(`${formatCount(deployment.metrics.additional_population)} more people in Broome County get a vaccination site within 2.5 km`)
  const numbers = [...container.querySelectorAll('.map div.chosen')]
  expect(numbers.map((mark) => mark.textContent)).toEqual(deployment.selected_sites.map((_, i) => String(i + 1)))
  fireEvent.mouseOver(numbers[0])
  const [first] = deployment.selected_sites
  expect(container.querySelector('.leaflet-tooltip').textContent).toBe(
    `${formatName(first.name)}: ${formatCount(first.doses)} doses, ${formatCount(first.gain)} people gain access`)
  const county = FIELDS.find((field) => field.fld_nm === 'county_fips').choices[COUNTY]
  expect(screen.getByText(`${county} County, within ${SMALL_RADIUS} km`)).toBeTruthy()
  expect(legend()).toContain(`${AREA_LABELS.gains}${GAINING.length}`)
  expect(legend().at(3)).toContain(SITE_LABELS.chosen)
  // it sets the county and the radius
  expect(screen.queryByText(PICKER)).toBeNull()
  expect(screen.queryByLabelText(RADIUS.question)).toBeNull()
  expect(fetchMock.mock.calls.map(([url]) => url)).not.toContain(
    `${API_URL}${areasRequest(COUNTY, RADIUS.default).replace('GET ', '')}`)
})

test('an area that has access by now does not gain it', async () => {
  const { container } = open(`/map?campaign=${campaign.id}`, {
    [areasRequest(COUNTY, RADIUS.default)]: {
      [AREAS_KEY]: AREAS.map((area) => ({ ...area, has_access: area.has_access || area.id === GAINING[0] })) } })
  await expectDrawn(container, { served: SERVED.length + 1, gains: GAINING.length - 1 })
})

test('picks a campaign with results, and back', async () => {
  const { container, user } = open()
  const picker = screen.getByLabelText(CAMPAIGN_LABEL)
  await waitFor(() => expect([...picker.options].map(({ text }) => text)).toEqual([NO_CAMPAIGN, campaign.name]))
  await user.selectOptions(picker, campaign.name)
  await expectDrawn(container, { gains: GAINING.length })
  expect(screen.getByRole('status').textContent).toBe(`/map?campaign=${campaign.id}`)
  await user.selectOptions(picker, NO_CAMPAIGN)
  await expectDrawn(container, { gains: 0, served: SERVED.length })
  expect(screen.getByRole('status').textContent).toBe('/map')
})

test('says so if the campaign has no results', async () => {
  const { container } = open(`/map?campaign=${campaign.id}`, {
    [`GET ${CAMPAIGNS_PATH}`]: { [CAMPAIGNS_KEY]: [] },
    [`GET ${CAMPAIGNS_PATH}/${campaign.id}`]: { ...campaign, deployment_id: null } })
  expect(await screen.findByText(NO_RESULTS_MSG)).toBeTruthy()
  await expectDrawn(container, { served: SERVED.length, gains: 0, chosen: 0 })
  // it's still the one that's picked
  expect(screen.getByLabelText(CAMPAIGN_LABEL).selectedOptions[0].text).toBe(campaign.name)
})

test('shows why each part could not be loaded', async () => {
  open('/map', {
    [`GET ${CAMPAIGNS_PATH}`]: refuse, [areasRequest(COUNTY, RADIUS.default)]: refuse,
    [`GET ${SITES_PATH}?${COUNTY_ARG}=${COUNTY}`]: refuse,
    [`GET ${CANDIDATES_PATH}?${COUNTY_ARG}=${COUNTY}`]: refuse })
  for (const what of [CAMPAIGNS_ERROR, AREAS_ERROR, SITES_ERROR, CANDIDATES_ERROR]) {
    expect(await screen.findByText(`${what}: ${REASON}`)).toBeTruthy()
  }
})

test('shows why the campaign could not be loaded, and lets you pick another', async () => {
  const { container, user } = open('/map?campaign=unknown', { [`GET ${CAMPAIGNS_PATH}/unknown`]: refuse })
  const error = await screen.findByText(`${CAMPAIGN_ERROR}: ${REASON}`)
  expect(within(error).getByRole('button')).toBeTruthy()
  const picker = screen.getByLabelText(CAMPAIGN_LABEL)
  expect(picker.selectedOptions[0].text).toBe('unknown')
  await user.selectOptions(picker, NO_CAMPAIGN)
  await expectDrawn(container, { served: SERVED.length })
})

test('shows why the form could not be loaded', () => {
  open('/map', {}, { data: null, error: REASON, reload: vi.fn() })
  expect(screen.getByText(`${FORM_ERROR}: ${REASON}`)).toBeTruthy()
})

const radiusBox = () => screen.getByLabelText(RADIUS.question)

test('the address has the radius', async () => {
  const { container, user } = open(`/map?radius=${SMALL_RADIUS}`, { [areasRequest(COUNTY, SMALL_RADIUS)]: areasAnswer })
  await expectDrawn(container, { served: SERVED.length })
  expect(radiusBox().value).toBe(String(SMALL_RADIUS))
  await user.clear(radiusBox())
  await user.type(radiusBox(), String(RADIUS.default))
  await user.click(screen.getByRole('button', { name: RADIUS_BUTTON }))
  await waitFor(() => expect(screen.getByRole('status').textContent).toBe(`/map?radius=${RADIUS.default}`))
})

test.each(['-1', '0', 'far', '20038'])('a radius of %s in the address is ignored', async (radius) => {
  const { container } = open(`/map?radius=${radius}`)
  await expectDrawn(container, { served: SERVED.length })
  expect(radiusBox().value).toBe(String(RADIUS.default))
})

test('says what a radius is in miles, and refuses one that the backend would refuse', async () => {
  const { container, fetchMock, user } = open()
  await expectDrawn(container, { served: SERVED.length })
  expect(screen.getByText('5 km is about 3.1 miles.')).toBeTruthy()
  fetchMock.mockClear()
  await user.clear(radiusBox())
  await user.type(radiusBox(), '30000')
  await user.click(screen.getByRole('button', { name: RADIUS_BUTTON }))
  expect((await screen.findByRole('alert')).textContent.replace('\u00a0', ' ')).toBe('The radius has to be above 0 and at most 20,037 km.')
  // what was typed is still there to be corrected
  expect(radiusBox().value).toBe('30000')
  expect(fetchMock).not.toHaveBeenCalled()
})

// the area without access that has the most people
const BIGGEST = AREAS.filter((area) => !area.has_access).toSorted((a, b) => b.population - a.population)[0]
const nearest = `GET ${AREAS_PATH}/${BIGGEST.id}/nearest-provider`
const pickBiggest = (user) => user.click(screen.getByRole('button', { name: new RegExp(areaName(BIGGEST)) }))

test('a picked area says how far the nearest site is, until esc drops it', async () => {
  const { container, user } = open('/map', { [nearest]: { provider_id: '1', distance_km: 6.654 } })
  await expectDrawn(container, { none: AREAS.length - SERVED.length })
  await pickBiggest(user)
  expect(await screen.findByText('The nearest vaccination site is 6.7 km away.')).toBeTruthy()
  expect(screen.getByText(`${formatCount(BIGGEST.population)} people live here.`)).toBeTruthy()
  expect(container.querySelectorAll('.map path.picked')).toHaveLength(1)
  await user.keyboard('{Escape}')
  expect(screen.queryByText(/people live here/)).toBeNull()
  expect(container.querySelector('.map .picked')).toBeNull()
  // the button to close it goes away too, and the focus has to stay on the page
  await pickBiggest(user)
  await user.click(screen.getByRole('button', { name: 'Close' }))
  expect(screen.queryByText(/people live here/)).toBeNull()
  expect(document.activeElement).toBe(screen.getByRole('application'))
})

test('the details do without a distance that cannot be loaded', async () => {
  const { container, fetchMock, user } = open('/map', { [nearest]: refuse })
  await expectDrawn(container, { none: AREAS.length - SERVED.length })
  await pickBiggest(user)
  await waitFor(() => expect(fetchMock.mock.calls.map(([url]) => url)).toContain(`${API_URL}${nearest.replace('GET ', '')}`))
  expect(screen.getByText(/people live here/)).toBeTruthy()
  expect(screen.queryByText(/nearest vaccination site/)).toBeNull()
  expect(screen.queryByText(new RegExp(REASON))).toBeNull()
})

test('without one of the lists there are no squares', async () => {
  const { container } = open('/map', { [`GET ${CANDIDATES_PATH}?${COUNTY_ARG}=${COUNTY}`]: refuse })
  await expectDrawn(container, { none: AREAS.length - SERVED.length, candidate: 0 })
  expect(screen.getAllByRole('columnheader').map((head) => head.textContent)).toEqual(['Area', 'People'])
  // nor towns, which would be other ones than on every other page
  expect(screen.getByRole('button', { name: areaName(BIGGEST) })).toBeTruthy()
})

test('a visitor is shown the example plan next to the main action', async () => {
  setAccount(null)
  open()
  expect((await screen.findByRole('link', { name: 'Sign up to plan clinics' })).getAttribute('href')).toBe('/signup')
  expect(screen.getByRole('link', { name: 'See an example plan' }).getAttribute('href')).toBe('/example')
  act(() => setAccount(login))
  await waitFor(() => expect(screen.queryByRole('link', { name: 'See an example plan' })).toBeNull())
})
