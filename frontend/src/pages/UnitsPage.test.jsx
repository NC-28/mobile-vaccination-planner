import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { setAccount } from '../account.js'
import { API_URL, CANDIDATES_PATH, COUNTIES_KEY, COUNTY_ARG, SITES_KEY, SITES_PATH, UNITS_KEY } from '../api/client.js'
import { CANCEL_BUTTON, FROM, LATITUDE, LONGITUDE, PLACE_LABEL, TO, WAY } from '../components/FieldsForm.jsx'
import { CENTER, CUSTOM, PLACE } from '../form.js'
import { formatName } from '../format.js'
import { DELETE_BUTTON, EDIT_BUTTON, SAVE_BUTTON } from '../components/Records.jsx'
import { answerWith, asked } from '../testdata/question.js'
import candidatesAnswer from '../testdata/candidateSites.json'
import countiesAnswer from '../testdata/counties.json'
import { answer, fakeApi } from '../testdata/fakeApi.js'
import login from '../testdata/login.json'
import unitsAnswer from '../testdata/units.json'
import sitesAnswer from '../testdata/vaccinationSites.json'
import UnitsPage, { CENTERS_ERROR, NOT_READY, PLACES_ERROR, READY, TEXTS } from './UnitsPage.jsx'

const UNITS = unitsAnswer[UNITS_KEY].map((unit, i) => ({ ...unit, active: i !== 1 }))
const { id: _, owner: __, ...NEW } = { ...UNITS[0], name: 'Van 4', dose_capacity: 750 }
// UNITS_EP in server/mobile_unit_endpoints.py
const UNITS_PATH = '/mobile-units'
const LIST = `GET ${UNITS_PATH}`
// COUNTIES_EP in server/area_endpoints.py
const COUNTIES = 'GET /states/NY/counties'
const COUNTY = '36007'
const OTHER_COUNTY = '36107'
const centerOf = (county) => countiesAnswer[COUNTIES_KEY].find(({ fips }) => fips === county).location
const sitesOf = (path, county) => `GET ${path}?${COUNTY_ARG}=${county}`
const PLACES = [...candidatesAnswer[SITES_KEY], ...sitesAnswer[SITES_KEY]]
const REASON = 'no luck'

let fetchMock
let page

const shown = (county) => <UnitsPage county={county} countyPicker={<p>{county}</p>} />

async function open(answers = {}, units = UNITS) {
  fetchMock = fakeApi({
    [LIST]: { [UNITS_KEY]: units },
    [COUNTIES]: countiesAnswer,
    [sitesOf(CANDIDATES_PATH, COUNTY)]: candidatesAnswer,
    [sitesOf(SITES_PATH, COUNTY)]: sitesAnswer,
    [sitesOf(CANDIDATES_PATH, OTHER_COUNTY)]: { [SITES_KEY]: [] },
    [sitesOf(SITES_PATH, OTHER_COUNTY)]: { [SITES_KEY]: [] },
    ...answers,
  })
  page = render(shown(COUNTY))
  await screen.findByText(units.length ? units[0].name : TEXTS.none)
  return userEvent.setup()
}

// everything a new unit needs but where it starts
async function fillIn(user) {
  typeIn('Name', NEW.name)
  typeIn('Doses for a campaign', NEW.dose_capacity)
  for (const day of NEW.operating_window.days) {
    await user.click(box(day))
  }
  typeIn(FROM, NEW.operating_window.start)
  typeIn(TO, NEW.operating_window.end)
}

const add = (user) => user.click(screen.getByRole('button', { name: TEXTS.add }))
const ADDED = { [`POST ${UNITS_PATH}`]: () => answer(201, {}) }

function sent() {
  return fetchMock.mock.calls.filter(([, { method }]) => method !== 'GET').map(
    ([url, { method, body }]) => [`${method} ${url.replace(API_URL, '')}`, JSON.parse(body)])
}

function box(label) {
  return screen.getAllByLabelText(label).find((found) => !found.closest('[hidden]'))
}

function typeIn(label, value) {
  fireEvent.change(box(label), { target: { value } })
}

beforeEach(() => setAccount(login))

afterEach(() => {
  vi.unstubAllGlobals()
})

test('lists the mobile units', async () => {
  await open()
  // the base of each is within 50 m of this place of the county, once the places are loaded
  const [{ name: place }] = PLACES.filter(({ name }) => name === 'Binghamton City Hall')
  const shownRows = () => screen.getAllByRole('row').slice(1).map((row) => [...row.cells].slice(0, -1).map((cell) => cell.textContent))
  await waitFor(() => expect(shownRows()).toEqual(
    UNITS.map(({ name, dose_capacity: doses, active }) => [
      name, String(doses), active ? READY : NOT_READY, 'Mon to Fri, 9:00 AM–5:00 PM', place])))
})

test('adds a unit with exactly the fields the backend takes', async () => {
  const user = await open(ADDED, [])
  // a unit always has working hours
  typeIn('Name', NEW.name)
  typeIn('Doses for a campaign', NEW.dose_capacity)
  await add(user)
  expect(sent()).toEqual([])
  await fillIn(user)
  await user.selectOptions(box(WAY), CUSTOM)
  typeIn(LONGITUDE, NEW.base_location.coordinates[0])
  typeIn(LATITUDE, NEW.base_location.coordinates[1])
  await add(user)
  expect(sent()).toEqual([[`POST ${UNITS_PATH}`, NEW]])
  const lists = () => fetchMock.mock.calls.filter(([url, { method }]) => method === 'GET' && url.endsWith(UNITS_PATH))
  await waitFor(() => expect(lists()).toHaveLength(2))
})

test('a new unit starts from the center of the picked county', async () => {
  const user = await open(ADDED, [])
  await fillIn(user)
  expect(box(WAY).value).toBe(CENTER)
  // it follows the county, until the unit is saved
  page.rerender(shown(OTHER_COUNTY))
  await add(user)
  expect(sent()).toEqual([[`POST ${UNITS_PATH}`, { ...NEW, base_location: centerOf(OTHER_COUNTY) }]])
  expect(centerOf(OTHER_COUNTY)).not.toEqual(centerOf(COUNTY))
})

test('or from any site of the county, by its name and address', async () => {
  const user = await open(ADDED, [])
  await fillIn(user)
  await user.selectOptions(box(WAY), PLACE)
  const { name, address, location } = PLACES.find((site) => site.name === 'Binghamton City Hall')
  const offered = () => [...document.getElementById(box(PLACE_LABEL).getAttribute('list')).children].map(({ value }) => value)
  await waitFor(() => expect(offered()).toHaveLength(PLACES.length))
  expect(offered()).toEqual(offered().toSorted((a, b) => a.localeCompare(b)))
  typeIn(PLACE_LABEL, `${formatName(name)}, ${formatName(address)}`)
  await add(user)
  expect(sent()[0][1].base_location).toEqual(location)
})

test('the places are offered with their names in normal letters', async () => {
  const user = await open(ADDED, [])
  await user.selectOptions(box(WAY), PLACE)
  const offered = () => [...document.getElementById(box(PLACE_LABEL).getAttribute('list')).children].map(({ value }) => value)
  await waitFor(() => expect(offered()).toHaveLength(PLACES.length))
  // BROOME COUNTY PUBLIC LIBRARY, 185 COURT STREET, BINGHAMTON, NY 13901 in candidateSites.json
  expect(offered()).toContain('Broome County Public Library, 185 Court Street, Binghamton, NY 13901')
  expect(offered().filter((name) => name === name.toUpperCase())).toEqual([])
})

test('a place of another county has to be picked again', async () => {
  const user = await open(ADDED, [])
  await fillIn(user)
  await user.selectOptions(box(WAY), PLACE)
  const [{ name, address }] = PLACES
  typeIn(PLACE_LABEL, `${formatName(name)}, ${formatName(address)}`)
  page.rerender(shown(OTHER_COUNTY))
  await add(user)
  expect(sent()).toEqual([])
})

test('says what could not be loaded, and custom still works', async () => {
  const refuse = () => answer(500, { message: REASON })
  const user = await open({ ...ADDED, [COUNTIES]: refuse, [sitesOf(SITES_PATH, COUNTY)]: refuse }, [])
  expect(await screen.findByText(`${CENTERS_ERROR}: ${REASON}`)).toBeTruthy()
  expect(screen.getByText(`${PLACES_ERROR}: ${REASON}`)).toBeTruthy()
  await fillIn(user)
  await add(user)
  expect(sent()).toEqual([])
  await user.selectOptions(box(WAY), CUSTOM)
  typeIn(LONGITUDE, NEW.base_location.coordinates[0])
  typeIn(LATITUDE, NEW.base_location.coordinates[1])
  await add(user)
  expect(sent()).toHaveLength(1)
})

test('an edit leaves the unit where it starts', async () => {
  const [unit] = UNITS
  const request = `PUT ${UNITS_PATH}/${unit.id}`
  const user = await open({ [request]: {} })
  page.rerender(shown(OTHER_COUNTY))
  await user.click(within(screen.getByText(unit.name).closest('tr')).getByRole('button', { name: EDIT_BUTTON }))
  expect(box(WAY).value).toBe(CUSTOM)
  typeIn('Name', 'Van 9')
  await user.click(screen.getByRole('button', { name: SAVE_BUTTON }))
  expect(sent()).toEqual([[request, { name: 'Van 9' }]])
})

// a unit that carries nothing, and one that never works
test.each([['Doses for a campaign', '0'], ['Doses for a campaign', '2.5'], [FROM, ''], [TO, '']])(
  'does not save %s as "%s"', async (label, value) => {
    const user = await open()
    await user.click(within(screen.getByText(UNITS[0].name).closest('tr')).getByRole('button', { name: EDIT_BUTTON }))
    typeIn(label, value)
    await user.click(screen.getByRole('button', { name: SAVE_BUTTON }))
    expect(sent()).toEqual([])
    expect(screen.getByRole('button', { name: SAVE_BUTTON })).toBeTruthy()
  })

test('a unit that breaks down can be kept home', async () => {
  const [unit] = UNITS
  const request = `PUT ${UNITS_PATH}/${unit.id}`
  const user = await open({ [request]: {} })
  await user.click(within(screen.getByText(unit.name).closest('tr')).getByRole('button', { name: EDIT_BUTTON }))
  await user.click(box('Can be sent out'))
  await user.click(screen.getByRole('button', { name: SAVE_BUTTON }))
  expect(sent()).toEqual([[request, { active: false }]])
})

test('a base is named by the center of its county, a place there, or else where it is', async () => {
  const at = (coordinates) => ({ type: 'Point', coordinates })
  const bases = [centerOf(COUNTY), UNITS[0].base_location, at([-75.5, 42.5])]
  await open({}, bases.map((base, i) => ({ ...UNITS[i], base_location: base })))
  const shownBases = () => screen.getAllByRole('row').slice(1).map((row) => row.cells[4].textContent)
  // Broome in counties.json, Binghamton City Hall 6 m away in candidateSites.json, and a point far from both
  await waitFor(() => expect(shownBases()).toEqual(['Center of Broome County', 'Binghamton City Hall', '42.5000, -75.5000']))
})

test('deleting a unit asks first', async () => {
  const [unit] = UNITS
  const request = `DELETE ${UNITS_PATH}/${unit.id}`
  const user = await open({ [request]: () => new Response(null, { status: 204 }) })
  const del = () => user.click(within(screen.getByText(unit.name).closest('tr')).getByRole('button', { name: DELETE_BUTTON }))
  await del()
  expect(asked()).toContain(unit.name)
  await answerWith(user, CANCEL_BUTTON)
  expect(sent()).toEqual([])
  await del()
  await answerWith(user, DELETE_BUTTON)
  expect(fetchMock.mock.calls.filter(([, { method }]) => method === 'DELETE').map(([url]) => url.replace(API_URL, ''))).toEqual(
    [`${UNITS_PATH}/${unit.id}`])
})

test('the button on top jumps to the form, into its first box and not the county above it', async () => {
  const user = await open()
  page.rerender(<UnitsPage county={COUNTY} countyPicker={<select aria-label="County"><option>Broome</option></select>} />)
  await user.click(screen.getByRole('button', { name: TEXTS.new }))
  expect(document.activeElement).toBe(box('Name'))
})
