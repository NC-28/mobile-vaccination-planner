import { act, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { AREAS_KEY, FORM_KEY, SCENARIOS_KEY, UNDERSERVED_PATH, UNITS_KEY, areasQuery } from '../api/client.js'
import { formatCount } from '../format.js'
import deployment from '../testdata/deployment.json'
import { answer, fakeApi } from '../testdata/fakeApi.js'
import formAnswer from '../testdata/form.json'
import scenariosAnswer from '../testdata/scenarios.json'
import underservedAnswer from '../testdata/underserved.json'
import nobodyAnswer from '../testdata/underservedNobody.json'
import unitsAnswer from '../testdata/units.json'
import CampaignHints, { PEOPLE_ERROR } from './CampaignHints.jsx'

const FIELDS = formAnswer[FORM_KEY]
const PER_SITE = FIELDS.find((field) => field.fld_nm === 'available_doses').doses_per_site
const UNITS = unitsAnswer[UNITS_KEY]
const BROOME = '36007'
const QUEENS = '36081'
const REASON = 'no luck'
const underservedIn = (county, radius = 5) => `GET ${UNDERSERVED_PATH}?${areasQuery(county, radius)}`
const people = (data) => data[AREAS_KEY].reduce((sum, { population }) => sum + population, 0)

// as the form has it: what's typed in a box is text
const TYPED = {
  name: '', county_fips: BROOME, available_doses: '1500', unit_ids: UNITS.map(({ id }) => id),
  first_day: '2027-01-11', last_day: '2027-01-12', radius_km: 5,
}

let fetchMock

beforeEach(() => {
  fetchMock = fakeApi({ [underservedIn(BROOME)]: underservedAnswer, [underservedIn(QUEENS)]: nobodyAnswer })
})

afterEach(() => {
  vi.unstubAllGlobals()
})

const hints = (changes, units = UNITS) => (
  <CampaignHints fields={FIELDS} units={units} typed={{ ...TYPED, ...changes }} />)

// the hints once the number of people is there
async function show(changes, units) {
  const shown = render(hints(changes, units))
  await act(async () => {})
  return shown
}

const limitLine = () => screen.queryByText(/in all = up to/)?.textContent

// the sites that the line says the plan can have at most
function mostSites() {
  const [, byDays, byDoses] = limitLine().match(/up to ([\d,]+) site.*enough for ([\d,]+) site/)
  return Math.min(...[byDays, byDoses].map((text) => Number(text.replace(',', ''))))
}

test('says what limits the plan', async () => {
  await show()
  expect(limitLine()).toBe(`3 units work 6 days in all = up to 6 sites. The doses are enough for 6 sites, at ${PER_SITE} a site.`)
})

test.each([deployment, ...scenariosAnswer[SCENARIOS_KEY]].map((run) => [run]))(
  'the plans of the backend have as many sites as it says: $settings.unit_ids.length units, $settings.available_doses doses',
  async ({ settings, metrics }) => {
    await show(settings)
    expect(mostSites()).toBe(metrics.sites_selected)
  })

test('the last site gets the doses that are left', async () => {
  const doses = 6 * PER_SITE + 1
  await show({ available_doses: String(doses), last_day: '2027-01-15' }, UNITS.map((unit) => ({ ...unit, dose_capacity: 1000 })))
  expect(limitLine()).toContain('enough for 7 sites')
})

test('counts what the units carry if the campaign has more', async () => {
  await show({ unit_ids: TYPED.unit_ids.slice(1), last_day: '2027-01-15' })
  expect(limitLine()).toBe(
    `2 units work 10 days in all = up to 10 sites. The units only carry 1,000 doses together, enough for 4 sites, at ${PER_SITE} a site.`)
})

test('can be about one unit, one day and one site', async () => {
  await show({ unit_ids: TYPED.unit_ids.slice(1, 2), last_day: '2027-01-11', available_doses: '1' })
  expect(limitLine()).toBe(`1 unit works 1 day in all = up to 1 site. The doses are enough for 1 site, at ${PER_SITE} a site.`)
})

test.each([
  ['no unit', { unit_ids: [] }], ['no first day', { first_day: '' }], ['no last day', { last_day: '' }],
  ['days the wrong way round', { last_day: '2027-01-10' }],
])('says nothing about the limits with %s', async (_, changes) => {
  await show(changes)
  expect(limitLine()).toBeUndefined()
})

test.each(['', '0', '-5', '2.5'])('says nothing about "%s" doses', async (doses) => {
  await show({ available_doses: doses })
  expect(limitLine()).toBe('3 units work 6 days in all = up to 6 sites.')
})

test('leaves out the doses if the backend does not say how many a site takes', () => {
  const older = FIELDS.map((field) => ({ ...field, doses_per_site: undefined }))
  render(<CampaignHints fields={older} units={UNITS} typed={TYPED} />)
  expect(limitLine()).toBe('3 units work 6 days in all = up to 6 sites.')
})

test('names the units that do not work on those days', async () => {
  const weekends = { ...UNITS[2], operating_window: { ...UNITS[2].operating_window, days: ['Sat', 'Sun'] } }
  const units = [UNITS[0], UNITS[1], weekends]
  const { rerender } = await show({}, units)
  expect(screen.getByText(`${weekends.name} doesn't work on any day between these dates.`)).toBeTruthy()
  expect(limitLine()).toContain('up to 4 sites')
  // on the 16th it does, and a unit that isn't ticked doesn't matter
  rerender(hints({ last_day: '2027-01-16' }, units))
  expect(screen.queryByText(/doesn't work/)).toBeNull()
  rerender(hints({ unit_ids: TYPED.unit_ids.slice(0, 2) }, units))
  expect(screen.queryByText(/doesn't work/)).toBeNull()
})

test('a unit that cannot go does not count', async () => {
  await show({}, [UNITS[0], UNITS[1], { ...UNITS[2], active: false }])
  expect(limitLine()).toContain('2 units work 4 days')
})

test('says how many people have no access', async () => {
  await show()
  expect(people(underservedAnswer)).toBeGreaterThan(0)
  expect(screen.getByText(
    `${formatCount(people(underservedAnswer))} people in Broome have no vaccination site within 5 km.`)).toBeTruthy()
})

test('says so when nobody needs a campaign, even if an area without people is listed', async () => {
  expect(nobodyAnswer[AREAS_KEY]).not.toHaveLength(0)
  expect(people(nobodyAnswer)).toBe(0)
  await show({ county_fips: QUEENS })
  expect(screen.getByText(/^Everyone in Queens has a vaccination site within 5 km/)).toBeTruthy()
})

test('two counties picked quickly show the last one', async () => {
  const finish = {}
  const slow = (county) => () => new Promise((resolve) => { finish[county] = resolve })
  fakeApi({ [underservedIn(BROOME)]: slow(BROOME), [underservedIn(QUEENS)]: slow(QUEENS) })
  const { rerender } = render(hints())
  rerender(hints({ county_fips: QUEENS }))
  await act(async () => finish[QUEENS](answer(200, nobodyAnswer)))
  await act(async () => finish[BROOME](answer(200, underservedAnswer)))
  expect(screen.getByText(/Queens/)).toBeTruthy()
  expect(screen.queryByText(/Broome/)).toBeNull()
})

test.each(['', '0', '-1'])('does not ask about a radius of "%s"', async (radius) => {
  await show({ radius_km: radius })
  expect(fetchMock).not.toHaveBeenCalled()
  expect(screen.queryByText(/vaccination site/)).toBeNull()
})

test('says why the people could not be loaded, and the rest still shows', async () => {
  fakeApi({ [underservedIn(BROOME)]: () => answer(500, { message: REASON }) })
  await show()
  await waitFor(() => expect(screen.getByText(`${PEOPLE_ERROR}: ${REASON}`)).toBeTruthy())
  expect(limitLine()).toContain('3 units')
})

test('the hints are a box with its heading, read out when they change', async () => {
  await show()
  const box = screen.getByRole('heading', { name: 'What limits this plan' }).parentElement
  expect(box.getAttribute('aria-live')).toBe('polite')
  expect(box.textContent).toContain('3 units work 6 days in all = up to 6 sites.')
})
