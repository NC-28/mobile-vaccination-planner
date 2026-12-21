import { act, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { setAccount } from '../account.js'
import { API_URL, CANDIDATES_PATH, COUNTY_ARG, SITES_KEY, SITES_PATH } from '../api/client.js'
import { CANCEL_BUTTON, FROM, LATITUDE, LONGITUDE, TO } from '../components/FieldsForm.jsx'
import { RETRY_BUTTON } from '../components/LoadError.jsx'
import { DELETE_BUTTON, EDIT_BUTTON, LOADING_MSG, SAVE_BUTTON } from '../components/Records.jsx'
import { ANY_TIME, formatName } from '../format.js'
import candidatesAnswer from '../testdata/candidateSites.json'
import { answer, fakeApi } from '../testdata/fakeApi.js'
import login from '../testdata/login.json'
import ownCandidate from '../testdata/ownCandidateSite.json'
import ownSite from '../testdata/ownVaccinationSite.json'
import { answerWith, asked } from '../testdata/question.js'
import sitesAnswer from '../testdata/vaccinationSites.json'
import SitesPage, { ADDED_BY, CLOSED, KINDS, OPEN, SITE_TYPES, YOU } from './SitesPage.jsx'

const COUNTY = '36007'
const OTHER_COUNTY = '36107'
const PICKER = <input aria-label="County" />
const REASON = 'location is over 100 km from the center of its county and from each of its areas'
const HOURS = { days: ['Mon', 'Wed'], start: '09:00', end: '17:00' }

// the sites of each kind: my own, one of them with something special, and the
// loaded ones
const own = (site, id) => ({ ...site, id, name: `${site.name} ${id}`, address: `${id} Own Street` })
const SITES = {
  vaccination: [
    { ...ownSite, name: 'A closed pharmacy', active: false }, own(ownSite, 'b'), { ...own(ownSite, 'c'), name: 'ACME PHARMACY' },
    ...sitesAnswer[SITES_KEY]],
  candidate: [
    { ...ownCandidate, name: 'A library with hours', availability: HOURS }, { ...own(ownCandidate, 'b'), name: 'ACME BARN' },
    ...candidatesAnswer[SITES_KEY]],
}
// names in capitals from the source files are written normally, but not what someone typed
const shown = (site, text) => (site.owner ? text : formatName(text))
// what a new site of each kind has in its form
const NEW = {
  vaccination: {
    name: 'New pharmacy', address: '', capacity: 80, active: true,
    location: { type: 'Point', coordinates: [-75.91, 42.1] },
  },
  candidate: {
    name: 'New town hall', address: '', capacity: 80, site_type: 'town_hall', availability: HOURS,
    location: { type: 'Point', coordinates: [-75.91, 42.1] },
  },
}
const BOTH = ['vaccination', 'candidate']
const PATHS = { vaccination: SITES_PATH, candidate: CANDIDATES_PATH }

let fetchMock

const list = (path, county) => `GET ${path}?${COUNTY_ARG}=${county}`

// show the page on this kind of site, with these answers to changes
async function open(kind = 'vaccination', answers = {}) {
  fetchMock = fakeApi({
    [list(SITES_PATH, COUNTY)]: { [SITES_KEY]: SITES.vaccination },
    [list(CANDIDATES_PATH, COUNTY)]: { [SITES_KEY]: SITES.candidate },
    [list(SITES_PATH, OTHER_COUNTY)]: { [SITES_KEY]: [] },
    ...answers,
  })
  const user = userEvent.setup()
  const page = render(<SitesPage county={COUNTY} countyPicker={PICKER} />)
  await user.click(screen.getByRole('button', { name: KINDS[kind].title }))
  await screen.findByText(SITES[kind][0].name)
  return { page, user }
}

// what was sent, without the reads: ['PUT /path', body]
function sent() {
  return fetchMock.mock.calls.filter(([, { method }]) => method !== 'GET').map(
    ([url, { method, body }]) => [`${method} ${url.replace(API_URL, '')}`, body && JSON.parse(body)])
}

function listed() {
  return fetchMock.mock.calls.filter(([, { method }]) => method === 'GET').length
}

function rowOf(site) {
  return screen.getAllByText(site.address || site.name)[0].closest('tr')
}

function button(site, name) {
  return within(rowOf(site)).getByRole('button', { name })
}

// the box in the form that shows
function box(label) {
  return screen.getAllByLabelText(label).find((found) => !found.closest('[hidden]'))
}

function typeIn(label, value) {
  fireEvent.change(box(label), { target: { value } })
}

function fillIn(site) {
  typeIn('Name', site.name)
  typeIn('Capacity (doses)', site.capacity)
  typeIn(LONGITUDE, site.location.coordinates[0])
  typeIn(LATITUDE, site.location.coordinates[1])
  if (site.site_type) {
    typeIn('Type', site.site_type)
  }
  if (site.availability) {
    site.availability.days.forEach((day) => fireEvent.click(box(day)))
    typeIn(FROM, site.availability.start)
    typeIn(TO, site.availability.end)
  }
}

beforeEach(() => {
  setAccount(login)
})

afterEach(() => {
  vi.unstubAllGlobals()
})

test('starts with the vaccination sites, loading', () => {
  // fetch that never answers
  vi.stubGlobal('fetch', vi.fn(() => new Promise(() => {})))
  render(<SitesPage county={COUNTY} countyPicker={PICKER} />)
  expect(screen.getByText(LOADING_MSG)).toBeTruthy()
  expect(screen.getByLabelText('County')).toBeTruthy()
  expect(screen.getByRole('button', { pressed: true }).textContent).toBe(KINDS.vaccination.title)
})

test('lists the vaccination sites, with the ones that are closed', async () => {
  await open('vaccination')
  const rows = screen.getAllByRole('row').slice(1)
  expect(rows.map((row) => [...row.cells].slice(0, -1).map((cell) => cell.textContent))).toEqual(
    SITES.vaccination.map((site) => [
      shown(site, site.name), shown(site, site.address), site.active ? OPEN : CLOSED, site.owner ? YOU : '']))
  expect(rows[0].textContent).toContain(CLOSED)
})

test('lists the candidate sites, with their type and hours', async () => {
  await open('candidate')
  const rows = screen.getAllByRole('row').slice(1)
  expect(rows.map((row) => [...row.cells].slice(0, -1).map((cell) => cell.textContent))).toEqual(
    SITES.candidate.map((site) => [
      shown(site, site.name), shown(site, site.address), SITE_TYPES[site.site_type], String(site.capacity),
      site.availability ? 'Mon, Wed, 9:00 AM–5:00 PM' : ANY_TIME, site.owner ? YOU : '']))
})

test.each(BOTH)('only my own sites can be changed, the loaded ones have no buttons: %s', async (kind) => {
  await open(kind)
  const rows = screen.getAllByRole('row').slice(1)
  expect(rows.map((row) => within(row).queryAllByRole('button').map((found) => found.textContent))).toEqual(
    SITES[kind].map(({ owner }) => (owner ? [EDIT_BUTTON, DELETE_BUTTON] : [])))
})

test.each(BOTH)('a visitor sees the loaded sites, with nothing to change: %s', async (kind) => {
  setAccount(null)
  const loaded = { vaccination: sitesAnswer, candidate: candidatesAnswer }
  fetchMock = fakeApi({
    [list(SITES_PATH, COUNTY)]: sitesAnswer, [list(CANDIDATES_PATH, COUNTY)]: candidatesAnswer })
  render(<SitesPage county={COUNTY} countyPicker={PICKER} />)
  await userEvent.click(screen.getByRole('button', { name: KINDS[kind].title }))
  await waitFor(() => expect(screen.getAllByRole('row')).toHaveLength(loaded[kind][SITES_KEY].length + 1))
  // only the two kinds to pick from
  expect(screen.getAllByRole('button').map((found) => found.textContent)).toEqual(
    BOTH.map((name) => KINDS[name].title))
  expect(screen.queryByLabelText('Name')).toBeNull()
  expect(screen.queryByText(ADDED_BY)).toBeNull()
})

test.each(BOTH)('adds a site in the picked county: %s', async (kind) => {
  const { texts } = KINDS[kind]
  const path = PATHS[kind]
  const { user } = await open(kind, { [`POST ${path}`]: () => answer(201, {}) })
  fillIn(NEW[kind])
  await user.click(screen.getByRole('button', { name: texts.add }))
  // exactly the fields the backend takes
  expect(sent()).toEqual([[`POST ${path}`, { ...NEW[kind], county_fips: COUNTY, state_fips: '36' }]])
  const { id: _, owner: __, ...stored } = SITES[kind][0]
  expect(Object.keys(sent()[0][1]).sort()).toEqual(Object.keys(stored).sort())
  // the two kinds, then this one again
  await waitFor(() => expect(listed()).toBe(kind === 'candidate' ? 3 : 2))
  expect(box('Name').value).toBe('')
})

test.each(BOTH)('an edit sends only what changed: %s', async (kind) => {
  const [, site] = SITES[kind]
  const request = `PUT ${PATHS[kind]}/${site.id}`
  const { user } = await open(kind, { [request]: {} })
  await user.click(button(site, EDIT_BUTTON))
  expect(box('Name').value).toBe(site.name)
  expect(box(LATITUDE).value).toBe(String(site.location.coordinates[1]))
  typeIn('Capacity (doses)', 5)
  await user.click(screen.getByRole('button', { name: SAVE_BUTTON }))
  expect(sent()).toEqual([[request, { capacity: 5 }]])
  expect(await screen.findByRole('button', { name: KINDS[kind].texts.add })).toBeTruthy()
})

test('a vaccination site can be opened', async () => {
  const [closed] = SITES.vaccination
  const { user } = await open('vaccination', { [`PUT ${SITES_PATH}/${closed.id}`]: {} })
  await user.click(button(closed, EDIT_BUTTON))
  expect(box(OPEN).checked).toBe(false)
  await user.click(box(OPEN))
  await user.click(screen.getByRole('button', { name: SAVE_BUTTON }))
  expect(sent()).toEqual([[`PUT ${SITES_PATH}/${closed.id}`, { active: true }]])
})

test.each([SAVE_BUTTON, CANCEL_BUTTON])('an edit that changes nothing sends nothing: %s', async (name) => {
  const { user } = await open('candidate')
  await user.click(button(SITES.candidate[0], EDIT_BUTTON))
  // the other sites wait until the edit is done
  expect(button(SITES.candidate[1], DELETE_BUTTON).disabled).toBe(true)
  await user.click(screen.getByRole('button', { name }))
  expect(sent()).toEqual([])
  expect(await screen.findByRole('button', { name: KINDS.candidate.texts.add })).toBeTruthy()
})

test('a refused site shows why and keeps what was typed', async () => {
  const { user } = await open('vaccination', {
    [`POST ${SITES_PATH}`]: () => answer(400, { message: REASON }) })
  fillIn(NEW.vaccination)
  await user.click(screen.getByRole('button', { name: KINDS.vaccination.texts.add }))
  expect(await screen.findByText(REASON)).toBeTruthy()
  expect(box('Name').value).toBe(NEW.vaccination.name)
  expect(box(LATITUDE).value).toBe(String(NEW.vaccination.location.coordinates[1]))
})

test('an edit does not lose what was typed for a new site', async () => {
  const { user } = await open()
  typeIn('Name', 'Half done')
  await user.click(button(SITES.vaccination[1], EDIT_BUTTON))
  await user.click(screen.getByRole('button', { name: CANCEL_BUTTON }))
  expect(box('Name').value).toBe('Half done')
})

test('deletes a site once you say yes', async () => {
  const [, site] = SITES.vaccination
  const { user } = await open('vaccination', {
    [`DELETE ${SITES_PATH}/${site.id}`]: () => new Response(null, { status: 204 }) })
  await user.click(button(site, DELETE_BUTTON))
  expect(asked()).toContain(site.name)
  await answerWith(user, CANCEL_BUTTON)
  expect(sent()).toEqual([])
  await user.click(button(site, DELETE_BUTTON))
  await answerWith(user, DELETE_BUTTON)
  expect(sent()).toEqual([[`DELETE ${SITES_PATH}/${site.id}`, undefined]])
  await waitFor(() => expect(listed()).toBe(2))
})

test('shows why a site could not be deleted, until something else works', async () => {
  const [, site] = SITES.vaccination
  const request = `DELETE ${SITES_PATH}/${site.id}`
  const { user } = await open('vaccination', { [request]: () => answer(404, { message: REASON }) })
  await user.click(button(site, DELETE_BUTTON))
  await answerWith(user, DELETE_BUTTON)
  expect((await screen.findByRole('alert')).textContent).toBe(REASON)
  await waitFor(() => expect(button(site, DELETE_BUTTON).disabled).toBe(false))
  fakeApi({ [list(SITES_PATH, COUNTY)]: { [SITES_KEY]: SITES.vaccination },
    [request]: () => new Response(null, { status: 204 }) })
  await user.click(button(site, DELETE_BUTTON))
  await answerWith(user, DELETE_BUTTON)
  expect(screen.queryByRole('alert')).toBeNull()
})

test('one thing at a time, until the list is read again', async () => {
  let finishDelete
  let finishList
  const [, site, other] = SITES.vaccination
  const { user } = await open('vaccination', {
    [`DELETE ${SITES_PATH}/${site.id}`]: () => new Promise((resolve) => { finishDelete = resolve }) })
  await user.click(button(site, DELETE_BUTTON))
  await answerWith(user, DELETE_BUTTON)
  expect(button(other, DELETE_BUTTON).disabled).toBe(true)
  // a new site, another kind or another county has to wait too
  const others = [KINDS.vaccination.texts.add, KINDS.candidate.title].map((name) => screen.getByRole('button', { name }))
  const off = () => [...others, screen.getByLabelText('County')].map((found) => found.matches(':disabled'))
  expect(off()).toEqual([true, true, true])
  fakeApi({ [list(SITES_PATH, COUNTY)]: () => new Promise((resolve) => { finishList = resolve }) })
  await act(async () => finishDelete(new Response(null, { status: 204 })))
  expect(off()).toEqual([false, false, false])
  expect(button(other, DELETE_BUTTON).disabled).toBe(true)
  await act(async () => finishList(answer(500, { message: REASON })))
  // still out of date
  expect(await screen.findByText(`${KINDS.vaccination.texts.error}: ${REASON}`)).toBeTruthy()
  expect(button(other, DELETE_BUTTON).disabled).toBe(true)
  fakeApi({ [list(SITES_PATH, COUNTY)]: { [SITES_KEY]: SITES.vaccination } })
  await user.click(screen.getByRole('button', { name: RETRY_BUTTON }))
  await waitFor(() => expect(button(other, DELETE_BUTTON).disabled).toBe(false))
})

test('another county or kind starts fresh', async () => {
  const { page, user } = await open('candidate')
  await user.click(button(SITES.candidate[0], EDIT_BUTTON))
  await user.click(screen.getByRole('button', { name: KINDS.vaccination.title }))
  expect(await screen.findByText(SITES.vaccination[0].name)).toBeTruthy()
  expect(screen.queryByRole('button', { name: SAVE_BUTTON })).toBeNull()
  page.rerender(<SitesPage county={OTHER_COUNTY} countyPicker={PICKER} />)
  expect(await screen.findByText(KINDS.vaccination.texts.none)).toBeTruthy()
  expect(screen.queryByRole('table')).toBeNull()
})

test('says what each change did, above the list', async () => {
  const [, site] = SITES.vaccination
  const { user } = await open('vaccination', {
    [`POST ${SITES_PATH}`]: () => answer(201, {}),
    [`DELETE ${SITES_PATH}/${site.id}`]: () => new Response(null, { status: 204 }) })
  fillIn(NEW.vaccination)
  await user.click(screen.getByRole('button', { name: KINDS.vaccination.texts.add }))
  expect(await screen.findByText(`${NEW.vaccination.name} added.`)).toBeTruthy()
  await waitFor(() => expect(button(site, DELETE_BUTTON).disabled).toBe(false))
  await user.click(button(site, DELETE_BUTTON))
  await answerWith(user, DELETE_BUTTON)
  expect(await screen.findByText(`${site.name} deleted.`)).toBeTruthy()
  expect(screen.queryByText(`${NEW.vaccination.name} added.`)).toBeNull()
})
