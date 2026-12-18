import { act, render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { Link, MemoryRouter, Route, Routes } from 'react-router-dom'
import { afterEach, expect, test, vi } from 'vitest'
import {
  API_URL, AREAS_PATH, CAMPAIGNS_PATH, CANDIDATES_PATH, COUNTY_ARG, DEPLOYMENTS_PATH, FORM_KEY, SCENARIOS_KEY,
  SITES_PATH, areasQuery,
  SITES_KEY, UNITS_KEY, UNITS_PATH,
} from '../api/client.js'
import { RETRY_BUTTON } from '../components/LoadError.jsx'
import { NO_UNITS_MSG, NO_VISITS_MSG, ROUTE_HINT } from '../components/RouteView.jsx'
import {
  ALREADY_OUT_TITLE, GONE_MSG, ROUTE_ERROR, ROUTE_LOADING_MSG, ROUTE_TITLE, SIMULATE_BUTTON,
} from '../components/RunDetails.jsx'
import { LEFT_OUT_HEADER, formatCoverage } from '../components/RunsTable.jsx'
import { LEAVE_OUT_HEADER, NO_SITES_MSG } from '../components/SelectedSitesTable.jsx'
import { formatDate } from '../dates.js'
import { formatCount, formatName } from '../format.js'
import areasAnswer from '../testdata/areas.json'
import campaign from '../testdata/campaign.json'
import campaignsAnswer from '../testdata/campaigns.json'
import candidatesAnswer from '../testdata/candidateSites.json'
import deployment from '../testdata/deployment.json'
import emptyCampaign from '../testdata/emptyCampaign.json'
import emptyDeployment from '../testdata/emptyDeployment.json'
import { answer, fakeApi } from '../testdata/fakeApi.js'
import formAnswer from '../testdata/form.json'
import allVisited from '../testdata/route.json'
import noUnits from '../testdata/routeNoUnits.json'
import tooFewUnits from '../testdata/routeTooFew.json'
import scenariosAnswer from '../testdata/scenarios.json'
import unitsAnswer from '../testdata/units.json'
import sitesAnswer from '../testdata/vaccinationSites.json'
import { CANNOT_GO, UNITS_ERROR, unitLabel } from '../units.js'
import ResultsPage, {
  ERROR_MSG, FORM_ERROR, KEPT_MSG, LOADING_MSG, MAP_LINK, NO_RESULTS_MSG, RESULTS_NAME, SCENARIO_NAME,
} from './ResultsPage.jsx'

const FIELDS = formAnswer[FORM_KEY]
const FORM = { data: FIELDS, error: null, loading: false }
const SCENARIOS = scenariosAnswer[SCENARIOS_KEY]
// the last one changes every setting, and leaves out a site
const ALL_CHANGED = SCENARIOS.at(-1)
const DRAFT = campaignsAnswer.Campaigns.find(({ status }) => status === 'Draft')
const UNITS = unitsAnswer[UNITS_KEY]
const SETTINGS = ['available_doses', 'unit_ids', 'first_day', 'last_day', 'radius_km']
const OTHER_LINK = 'Another campaign'
const REASON = 'available_doses must be a whole number >= 0: 2.5'

const routeOf = ({ id }) => `GET ${DEPLOYMENTS_PATH}/${id}/route`

let fetchMock

// show the results of a campaign, from these answers
async function open(shown = campaign, results = deployment, scenarios = SCENARIOS, answers = {}) {
  const path = `${CAMPAIGNS_PATH}/${shown.id}`
  fetchMock = fakeApi({
    [`GET ${path}`]: shown,
    ...(results && { [`GET ${path}/deployment`]: results }),
    [`GET ${path}/scenarios`]: { [SCENARIOS_KEY]: scenarios },
    [`GET ${CANDIDATES_PATH}?${COUNTY_ARG}=${shown.county_fips}`]: candidatesAnswer,
    [`GET ${UNITS_PATH}`]: unitsAnswer,
    ...Object.fromEntries([results, ...scenarios].filter(Boolean).map((run) => [routeOf(run), allVisited])),
    ...answers,
  })
  renderPage(shown.id)
  await screen.findByRole('heading', { name: shown.name })
  await waitFor(() => expect(screen.queryByRole('button', { name: SIMULATE_BUTTON }) ?? screen.queryByText(new RegExp(UNITS_ERROR))).toBeTruthy())
  return userEvent.setup()
}

function renderPage(id, form = FORM, state = null) {
  render(
    <MemoryRouter initialEntries={[{ pathname: `/campaigns/${id}/results`, state }]}>
      <Link to={`/campaigns/${DRAFT.id}/results`}>{OTHER_LINK}</Link>
      <Routes>
        <Route path="/campaigns/:id/results" element={<ResultsPage form={form} />} />
      </Routes>
    </MemoryRouter>,
  )
}

// what was sent to simulate
function simulated() {
  return fetchMock.mock.calls.filter(([, { method }]) => method === 'POST')
    .map(([url, { body }]) => [url.replace(API_URL, ''), JSON.parse(body)])
}

function settingBox(name) {
  return screen.getByLabelText(FIELDS.find((field) => field.fld_nm === name).question)
}

const unitBox = (unit) => screen.getByLabelText(unitLabel(unit))

// what the form has for each setting
function formSettings() {
  return SETTINGS.map((name) => (
    name === 'unit_ids' ? UNITS.filter((unit) => unitBox(unit).checked).map(({ id }) => id) : settingBox(name).value))
}

// the numbers of the run on screen
function expectShown({ metrics, selected_sites: sites }) {
  const { baseline_coverage_pct: before, post_coverage_pct: after, additional_population: gain, sites_selected: n, doses_allocated: doses, doses_unused: left } = metrics
  expect(screen.getByText(`The share of people with access goes from ${before}% to ${after}%.`)).toBeTruthy()
  const points = (number) => `${Number(number.toFixed(2))}%`
  expect(within(screen.getByRole('table', { name: 'Who has access' })).getAllByRole('row').map((row) => row.textContent)).toEqual([
    `Have access today${points(before)}`, `Gain access with this plan${formatCount(gain)} people${points(after - before)}`, `Still have none${points(100 - after)}`])
  const rest = left === 0 ? 'none are left over' : `${formatCount(left)} are left over`
  expect(screen.getByText(`${n === 0 ? 'No site gets doses' : `${n} ${n === 1 ? 'site gets' : 'sites get'} ${formatCount(doses)} doses`}, and ${rest}.`)).toBeTruthy()
  // the timetables have the addresses too now, so each site's row is looked up in its own table
  for (const { name, address } of sites) {
    const row = within(screen.getByRole('table', { name: 'Where the clinics go' })).getByRole('row', { name: new RegExp(formatName(address)) })
    expect(row.textContent).toContain(formatName(name))
  }
  expect(screen.queryAllByRole('checkbox', { name: new RegExp(`^${LEAVE_OUT_HEADER}`) }))
    .toHaveLength(sites.length)
}

// the comparison table, as text
function comparison() {
  const table = screen.getByRole('columnheader', { name: LEFT_OUT_HEADER }).closest('table')
  return within(table).getAllByRole('row').slice(1).map(
    (row) => within(row).getAllByRole('cell').map((cell) => cell.textContent))
}

function comparisonRow({ settings, metrics }, name) {
  return [
    name, formatCount(settings.available_doses), String(settings.unit_ids.length),
    formatDate(settings.first_day), formatDate(settings.last_day), String(settings.radius_km),
    String(settings.unavailable_site_ids.length), formatCoverage(metrics),
    formatCount(metrics.additional_population), formatCount(metrics.doses_allocated)]
}

const EVERY_ROW = [
  comparisonRow(deployment, RESULTS_NAME),
  ...SCENARIOS.map((scenario, i) => comparisonRow(scenario, `${SCENARIO_NAME} ${i + 1}`))]

afterEach(() => {
  vi.unstubAllGlobals()
})

test('shows the results of the campaign first', async () => {
  await open()
  const county = FIELDS.find((field) => field.fld_nm === 'county_fips').choices[campaign.county_fips]
  expect(screen.getByText(`${county} County`)).toBeTruthy()
  expect(screen.getByText(campaign.status)).toBeTruthy()
  expectShown(deployment)
  expect(screen.getByRole('button', { name: RESULTS_NAME, pressed: true })).toBeTruthy()
  expect(screen.queryByText(new RegExp(NO_RESULTS_MSG))).toBeNull()
  expect(screen.getByRole('link', { name: MAP_LINK }).getAttribute('href')).toBe(`/map?campaign=${campaign.id}`)
})

test('compares every run, and shows the one that is picked', async () => {
  const user = await open()
  expect(comparison()).toEqual(EVERY_ROW)
  // coverage before also depends on the radius
  expect(new Set(EVERY_ROW.map((row) => row.at(-3).split(' ')[0])).size).toBe(2)
  for (const [i, scenario] of SCENARIOS.entries()) {
    await user.click(screen.getByRole('button', { name: `${SCENARIO_NAME} ${i + 1}` }))
    expectShown(scenario)
    expect(screen.getAllByRole('button', { pressed: true })).toHaveLength(1)
    // the form starts from its settings
    expect(formSettings()).toEqual(SETTINGS.map((name) => (
      name === 'unit_ids' ? scenario.settings[name] : String(scenario.settings[name]))))
  }
})

test('has nothing to compare without scenarios', async () => {
  await open(campaign, deployment, [])
  expectShown(deployment)
  expect(screen.queryByRole('columnheader', { name: LEFT_OUT_HEADER })).toBeNull()
})

test('explains an empty plan', async () => {
  await open(emptyCampaign, emptyDeployment, [])
  expectShown(emptyDeployment)
  expect(screen.getByText(NO_SITES_MSG)).toBeTruthy()
})

test('a draft has no results, but can be simulated', async () => {
  const path = `${CAMPAIGNS_PATH}/${DRAFT.id}/simulate`
  const user = await open(DRAFT, null, [], { [`POST ${path}`]: () => answer(201, SCENARIOS[0]) })
  expect(screen.getByText(new RegExp(NO_RESULTS_MSG))).toBeTruthy()
  expect(screen.queryByRole('table', { name: 'Who has access' })).toBeNull()
  expect(screen.queryByRole('link', { name: MAP_LINK })).toBeNull()
  await user.click(screen.getByRole('button', { name: SIMULATE_BUTTON }))
  expect(simulated()).toEqual([[path, {
    ...Object.fromEntries(SETTINGS.map((name) => [name, DRAFT[name]])), unavailable_site_ids: []}]])
  expectShown(SCENARIOS[0])
})

test('a draft still lists its old scenarios', async () => {
  const user = await open(DRAFT, null)
  expect(comparison()).toEqual(EVERY_ROW.slice(1))
  expect(screen.queryByRole('button', { pressed: true })).toBeNull()
  await user.click(screen.getByRole('button', { name: `${SCENARIO_NAME} 2` }))
  expectShown(SCENARIOS[1])
})

test('a simulation sends the settings and the ticked sites, and adds a row', async () => {
  const path = `${CAMPAIGNS_PATH}/${campaign.id}/simulate`
  const user = await open(campaign, deployment, SCENARIOS.slice(0, 2), {
    [`POST ${path}`]: () => answer(201, ALL_CHANGED) })
  const [first, second] = deployment.selected_sites
  for (const { name } of [first, second, first]) {
    // ticking it again takes it back
    await user.click(screen.getByRole('checkbox', { name: `${LEAVE_OUT_HEADER} ${formatName(name)}` }))
  }
  const typed = { available_doses: 1000, first_day: '2027-01-13', last_day: '2027-01-15', radius_km: 2.5 }
  for (const [name, value] of Object.entries(typed)) {
    await user.clear(settingBox(name))
    await user.type(settingBox(name), String(value))
  }
  await user.click(unitBox(UNITS[2]))
  const changes = { ...typed, unit_ids: [UNITS[0].id, UNITS[1].id] }
  // nothing is saved before the button is pressed
  expect(simulated()).toEqual([])
  await user.click(screen.getByRole('button', { name: SIMULATE_BUTTON }))
  expect(simulated()).toEqual([[path, { ...changes, unavailable_site_ids: [second.site_id] }]])
  expect(comparison()).toEqual(EVERY_ROW)
  expectShown(ALL_CHANGED)
})

test('a site that was left out can be used again', async () => {
  const path = `${CAMPAIGNS_PATH}/${campaign.id}/simulate`
  const user = await open(campaign, deployment, SCENARIOS, {
    [`POST ${path}`]: () => answer(201, { ...SCENARIOS[0], id: 'new' }) })
  expect(screen.queryByText(ALREADY_OUT_TITLE)).toBeNull()
  await user.click(screen.getByRole('button', { name: `${SCENARIO_NAME} ${SCENARIOS.length}` }))
  const [out] = ALL_CHANGED.settings.unavailable_site_ids
  const { name } = candidatesAnswer[SITES_KEY].find((site) => site.id === out)
  const box = () => screen.getByRole('checkbox', { name: formatName(name) })
  expect(box().checked).toBe(true)
  await user.click(box())
  // it stays listed, so it can be ticked again
  expect(box().checked).toBe(false)
  await user.click(screen.getByRole('button', { name: SIMULATE_BUTTON }))
  expect(simulated()[0][1].unavailable_site_ids).toEqual([])
})

test('days that cannot be are not simulated', async () => {
  const user = await open()
  await user.clear(settingBox('last_day'))
  await user.type(settingBox('last_day'), '2000-01-01')
  await user.click(screen.getByRole('button', { name: SIMULATE_BUTTON }))
  expect(screen.getByText('The last day is before the first day.')).toBeTruthy()
  expect(simulated()).toEqual([])
})

test('a left out site that was deleted since is not sent, and the page says so', async () => {
  const path = `${CAMPAIGNS_PATH}/${campaign.id}/simulate`
  const out = ALL_CHANGED.settings.unavailable_site_ids
  const gone = {
    ...ALL_CHANGED, id: 'other', settings: { ...ALL_CHANGED.settings, unavailable_site_ids: ['gone', ...out] } }
  const user = await open(campaign, deployment, [ALL_CHANGED, gone], {
    [`POST ${path}`]: () => answer(201, { ...ALL_CHANGED, id: 'new' }) })
  await user.click(screen.getByRole('button', { name: `${SCENARIO_NAME} 1` }))
  expect(screen.queryByText(GONE_MSG)).toBeNull()
  await user.click(screen.getByRole('button', { name: `${SCENARIO_NAME} 2` }))
  expect(screen.getByText(GONE_MSG)).toBeTruthy()
  // the backend would refuse the whole simulation because of it
  await user.click(screen.getByRole('button', { name: SIMULATE_BUTTON }))
  expect(simulated()[0][1].unavailable_site_ids).toEqual(out)
})

test('a unit that cannot go anymore is still listed, so it can be unticked', async () => {
  const broken = { ...UNITS[1], active: false }
  const path = `${CAMPAIGNS_PATH}/${campaign.id}/simulate`
  const user = await open(campaign, deployment, SCENARIOS, {
    [`GET ${UNITS_PATH}`]: { [UNITS_KEY]: [UNITS[0], broken, UNITS[2]] },
    [`POST ${path}`]: () => answer(201, { ...SCENARIOS[0], id: 'new' }) })
  expect(unitBox(broken).checked).toBe(true)
  expect(unitLabel(broken)).toContain(CANNOT_GO)
  await user.click(unitBox(broken))
  await user.click(screen.getByRole('button', { name: SIMULATE_BUTTON }))
  expect(simulated()[0][1].unit_ids).toEqual([UNITS[0].id, UNITS[2].id])
})

test('the results still show if the units cannot be loaded', async () => {
  await open(campaign, deployment, SCENARIOS, { [`GET ${UNITS_PATH}`]: () => answer(500, { message: REASON }) })
  expectShown(deployment)
  expect(await screen.findByText(`${UNITS_ERROR}: ${REASON}`)).toBeTruthy()
  expect(screen.queryByRole('button', { name: SIMULATE_BUTTON })).toBeNull()
})

test('old scenarios of another county are not compared', async () => {
  const elsewhere = { ...SCENARIOS[0], id: 'x', settings: { ...SCENARIOS[0].settings, county_fips: '36081' } }
  await open(campaign, deployment, [elsewhere, ...SCENARIOS])
  expect(comparison()).toEqual(EVERY_ROW)
})

test('one more than the backend keeps replaces the oldest', async () => {
  // MAX_SCENARIOS in deployments/query.py
  const kept = Array.from({ length: 20 }, (_, i) => ({
    ...SCENARIOS[0], id: `s${i}`, settings: { ...SCENARIOS[0].settings, available_doses: 100 + i } }))
  const added = { ...SCENARIOS[0], id: 'new', settings: { ...SCENARIOS[0].settings, available_doses: 999 } }
  const doses = () => comparison().slice(1).map(([, cell]) => cell)
  const user = await open(campaign, deployment, kept, {
    [`POST ${CAMPAIGNS_PATH}/${campaign.id}/simulate`]: () => answer(201, added), [routeOf(added)]: allVisited })
  expect(screen.getByText(KEPT_MSG)).toBeTruthy()
  expect(doses()).toEqual(kept.map(({ settings }) => String(settings.available_doses)))
  await user.click(screen.getByRole('button', { name: SIMULATE_BUTTON }))
  await waitFor(() => expect(doses()).toEqual(
    [...kept.slice(1), added].map(({ settings }) => String(settings.available_doses))))
  // named as they would be after a reload, and the new one is on screen
  expect(comparison().at(-1)[0]).toBe(`${SCENARIO_NAME} 20`)
  expect(screen.getByRole('heading', { level: 2, name: `${SCENARIO_NAME} 20` })).toBeTruthy()
})

test('stays on the run on screen until a simulation is answered', async () => {
  let finish
  const user = await open(campaign, deployment, SCENARIOS, {
    [`POST ${CAMPAIGNS_PATH}/${campaign.id}/simulate`]: () => new Promise((resolve) => { finish = resolve }) })
  await user.click(screen.getByRole('button', { name: SIMULATE_BUTTON }))
  const other = screen.getByRole('button', { name: `${SCENARIO_NAME} 1` })
  expect(other.disabled).toBe(true)
  await act(async () => finish(answer(400, { message: REASON })))
  expect(screen.getByText(REASON)).toBeTruthy()
  expect(other.disabled).toBe(false)
})

test('starts fresh for another campaign', async () => {
  const path = `${CAMPAIGNS_PATH}/${DRAFT.id}`
  const user = await open(campaign, deployment, [], {
    [`POST ${CAMPAIGNS_PATH}/${campaign.id}/simulate`]: () => answer(201, SCENARIOS[0]),
    [`GET ${path}`]: DRAFT,
    [`GET ${path}/scenarios`]: { [SCENARIOS_KEY]: [] },
  })
  await user.click(screen.getByRole('button', { name: SIMULATE_BUTTON }))
  expect(comparison()).toHaveLength(2)
  await user.click(screen.getByRole('link', { name: OTHER_LINK }))
  await screen.findByRole('heading', { name: DRAFT.name })
  expect(screen.queryByRole('columnheader', { name: LEFT_OUT_HEADER })).toBeNull()
})

test('a refused simulation shows why and adds nothing', async () => {
  const path = `${CAMPAIGNS_PATH}/${campaign.id}/simulate`
  const user = await open(campaign, deployment, SCENARIOS, {
    [`POST ${path}`]: () => answer(400, { message: REASON }) })
  await user.click(screen.getByRole('button', { name: SIMULATE_BUTTON }))
  expect(screen.getByText(REASON)).toBeTruthy()
  expect(comparison()).toEqual(EVERY_ROW)
  expectShown(deployment)
})

test('shows why a campaign cannot be shown, and can try again', async () => {
  fakeApi({ [`GET ${CAMPAIGNS_PATH}/unknown`]: () => answer(404, { message: REASON }) })
  renderPage('unknown')
  expect(screen.getByText(LOADING_MSG)).toBeTruthy()
  expect(await screen.findByText(`${ERROR_MSG}: ${REASON}`)).toBeTruthy()
  expect(screen.getByRole('button', { name: RETRY_BUTTON })).toBeTruthy()
})

test('shows why the settings form could not be loaded', () => {
  fakeApi({})
  renderPage(campaign.id, { data: null, error: REASON, reload: vi.fn() })
  expect(screen.getByText(`${FORM_ERROR}: ${REASON}`)).toBeTruthy()
})

// the visits of each unit, as text: its heading, what it carries and how far it goes, and its rows
function shownRoutes() {
  return screen.queryAllByRole('region').map((unit) => [
    within(unit).getByRole('heading').textContent,
    within(unit).getByText(/ in a straight line$/).textContent,
    ...within(unit).queryAllByRole('row').slice(1).map(
      (row) => within(row).getAllByRole('cell').map((cell) => cell.textContent))])
}

// 09:00 as 9:00 AM, written out here so the test doesn't take it from the code
function clock(text) {
  const [hour, minute] = text.split(':').map(Number)
  return `${hour % 12 || 12}:${String(minute).padStart(2, '0')} ${hour < 12 ? 'AM' : 'PM'}`
}

// a stop's number is its site's place in the run's sites, and empty for a site the run didn't choose
function expectedRoutes({ routes }, { selected_sites: chosen }) {
  const number = (id) => String(chosen.findIndex(({ site_id: site }) => site === id) + 1 || '')
  return routes.map(({ unit, doses, distance_km: distance, visits }) => [
    unit.name,
    `${formatCount(doses)} doses, ${distance.toFixed(1)}\u00a0km in a straight line`,
    ...visits.map((visit) => [
      number(visit.site_id), formatDate(visit.date), `${clock(visit.start)}–${clock(visit.end)}`,
      `${formatName(visit.name)}${formatName(visit.address)}`, formatCount(visit.doses), `${visit.distance_km.toFixed(1)}\u00a0km`])])
}

test('shows every visit of every unit, in order', async () => {
  await open()
  expect(await screen.findAllByRole('region')).toHaveLength(allVisited.routes.length)
  expect(shownRoutes()).toEqual(expectedRoutes(allVisited, deployment))
  // every site is visited, so there's nothing to warn about
  expect(screen.queryByRole('alert')).toBeNull()
})

test.each([['too few', tooFewUnits], ['no', noUnits]])('warns about sites without a visit: %s units', async (_, route) => {
  await open(campaign, deployment, [], { [routeOf(deployment)]: route })
  const warning = within(await screen.findByRole('alert'))
  const people = route.unassigned.map(({ gain }) => gain).reduce((a, b) => a + b)
  expect(warning.getByText(new RegExp(
    `^${route.unassigned.length} of the ${deployment.selected_sites.length} .* up to ${formatCount(people)} of`))).toBeTruthy()
  expect(warning.getByText(/ of the people above don't get access:$/)).toBeTruthy()
  expect(warning.getAllByRole('listitem').map((item) => item.textContent)).toEqual(
    route.unassigned.map(({ name, reason }) => `${formatName(name)}: ${reason}`))
  expect(shownRoutes()).toEqual(expectedRoutes(route, deployment))
  const nobody = route.routes.length === 0
  expect(Boolean(screen.queryByText(NO_UNITS_MSG))).toBe(nobody)
  expect(Boolean(screen.queryByText(ROUTE_HINT))).toBe(!nobody)
})

test('each run has its own route', async () => {
  const user = await open(campaign, deployment, SCENARIOS, { [routeOf(SCENARIOS[0])]: tooFewUnits })
  await screen.findAllByRole('region')
  await user.click(screen.getByRole('button', { name: `${SCENARIO_NAME} 1` }))
  expect(await screen.findByRole('alert')).toBeTruthy()
  expect(shownRoutes()).toEqual(expectedRoutes(tooFewUnits, SCENARIOS[0]))
  await user.click(screen.getByRole('button', { name: RESULTS_NAME }))
  await waitFor(() => expect(shownRoutes()).toEqual(expectedRoutes(allVisited, deployment)))
  expect(screen.queryByRole('alert')).toBeNull()
})

test('a unit without visits says so', async () => {
  const [first, ...others] = allVisited.routes
  await open(campaign, deployment, [], {
    [routeOf(deployment)]: { ...allVisited, routes: [{ ...first, visits: [] }, ...others] } })
  const [unit, ...busy] = await screen.findAllByRole('region')
  expect(within(unit).getByText(NO_VISITS_MSG)).toBeTruthy()
  expect(within(unit).queryByRole('table')).toBeNull()
  expect(within(busy[0]).queryByText(NO_VISITS_MSG)).toBeNull()
})

test('an empty plan has no route', async () => {
  await open(emptyCampaign, emptyDeployment, [])
  expect(screen.queryByRole('heading', { name: ROUTE_TITLE })).toBeNull()
})

test('the results still show if the route cannot be planned', async () => {
  let finish
  await open(campaign, deployment, [], {
    [routeOf(deployment)]: () => new Promise((resolve) => { finish = resolve }) })
  expect(screen.getByText(ROUTE_LOADING_MSG)).toBeTruthy()
  await act(async () => finish(answer(500, { message: REASON })))
  expect(await screen.findByText(`${ROUTE_ERROR}: ${REASON}`)).toBeTruthy()
  expect(screen.queryByText(ROUTE_LOADING_MSG)).toBeNull()
  expectShown(deployment)
  // trying again takes a while too, and one try at a time is enough
  const retry = screen.getByRole('button', { name: RETRY_BUTTON })
  await userEvent.click(retry)
  expect(retry.disabled).toBe(true)
  await act(async () => finish(answer(200, allVisited)))
  expect(shownRoutes()).toEqual(expectedRoutes(allVisited, deployment))
})

test('with the areas of its radius and the sites, the plan has its map, and each stop its square', async () => {
  await open(campaign, deployment, [], {
    [`GET ${AREAS_PATH}?${areasQuery(campaign.county_fips, deployment.settings.radius_km)}`]: areasAnswer,
    [`GET ${SITES_PATH}?${COUNTY_ARG}=${campaign.county_fips}`]: sitesAnswer,
  })
  expect(await screen.findByRole('img', { name: /^Broome County with this plan: / })).toBeTruthy()
  await waitFor(() => expect(screen.getAllByRole('columnheader', { name: 'Square' })).toHaveLength(allVisited.routes.length))
  const squares = screen.getAllByRole('region').flatMap((unit) => within(unit).getAllByRole('row').slice(1)
    .map((row) => within(row).getAllByRole('cell')[4].textContent))
  expect(squares.every((square) => /^[A-H][1-8]$/.test(square))).toBe(true)
  // without them, the rest is there as before: the other tests show it
  expectShown(deployment)
})

test('the comparison writes the share of people with access before and after with "to"', async () => {
  await open()
  // the numbers of testdata/deployment.json
  expect(comparison()[0][7]).toBe('77.35% to 93.67%')
})

test('a run that is picked or just made gets the focus on its heading, since its button can be gone', async () => {
  const user = await open(campaign, deployment, SCENARIOS, {
    [`POST ${CAMPAIGNS_PATH}/${campaign.id}/simulate`]: () => answer(201, { ...SCENARIOS[0], id: 'new' }) })
  await user.click(screen.getByRole('button', { name: `${SCENARIO_NAME} 2` }))
  expect(document.activeElement).toBe(screen.getByRole('heading', { level: 2, name: `${SCENARIO_NAME} 2` }))
  await user.click(screen.getByRole('button', { name: SIMULATE_BUTTON }))
  const name = `${SCENARIO_NAME} ${SCENARIOS.length + 1}`
  await waitFor(() => expect(document.activeElement).toBe(screen.getByRole('heading', { level: 2, name })))
})

// the map needs the areas and the sites
const MAP_ANSWERS = {
  [`GET ${AREAS_PATH}?${areasQuery(campaign.county_fips, deployment.settings.radius_km)}`]: areasAnswer,
  [`GET ${SITES_PATH}?${COUNTY_ARG}=${campaign.county_fips}`]: sitesAnswer,
}

test.each([[true, 'right after Optimize'], [false, 'at any other time']])('the rings fill in: %s, %s', async (fresh) => {
  fakeApi({
    [`GET ${CAMPAIGNS_PATH}/${campaign.id}`]: campaign,
    [`GET ${CAMPAIGNS_PATH}/${campaign.id}/deployment`]: deployment,
    [`GET ${CAMPAIGNS_PATH}/${campaign.id}/scenarios`]: { [SCENARIOS_KEY]: [] },
    [`GET ${CANDIDATES_PATH}?${COUNTY_ARG}=${campaign.county_fips}`]: candidatesAnswer,
    [routeOf(deployment)]: allVisited,
    ...MAP_ANSWERS,
  })
  renderPage(campaign.id, FORM, fresh ? { fresh: true } : null)
  const map = await screen.findByRole('img', { name: /^Broome County with this plan: / })
  expect(map.querySelectorAll('.arrives').length > 0).toBe(fresh)
  expect(map.querySelectorAll('.dot.gains').length > 0).toBe(true)
})

test('the rings fill in once: not again when the results are shown again', async () => {
  fakeApi({
    [`GET ${CAMPAIGNS_PATH}/${campaign.id}`]: campaign,
    [`GET ${CAMPAIGNS_PATH}/${campaign.id}/deployment`]: deployment,
    [`GET ${CAMPAIGNS_PATH}/${campaign.id}/scenarios`]: { [SCENARIOS_KEY]: SCENARIOS },
    [`GET ${CANDIDATES_PATH}?${COUNTY_ARG}=${campaign.county_fips}`]: candidatesAnswer,
    [`GET ${UNITS_PATH}`]: unitsAnswer,
    ...Object.fromEntries([deployment, ...SCENARIOS].map((run) => [routeOf(run), allVisited])),
    ...MAP_ANSWERS,
  })
  renderPage(campaign.id, FORM, { fresh: true })
  const user = userEvent.setup()
  expect((await screen.findByRole('img', { name: /^Broome County with this plan: / })).querySelectorAll('.arrives').length > 0).toBe(true)
  await user.click(screen.getByRole('button', { name: `${SCENARIO_NAME} 1` }))
  await user.click(screen.getByRole('button', { name: RESULTS_NAME }))
  const map = await screen.findByRole('img', { name: /^Broome County with this plan: / })
  expect(map.querySelectorAll('.arrives')).toHaveLength(0)
})

test('without the areas, the plan has no map and no squares, and everything else', async () => {
  await open(campaign, deployment, [], {
    [`GET ${AREAS_PATH}?${areasQuery(campaign.county_fips, deployment.settings.radius_km)}`]: () => answer(500, { message: REASON }),
    [`GET ${SITES_PATH}?${COUNTY_ARG}=${campaign.county_fips}`]: sitesAnswer,
  })
  expect(await screen.findAllByRole('region')).toHaveLength(allVisited.routes.length)
  expect(screen.queryByRole('img', { name: /^Broome County with this plan/ })).toBeNull()
  expect(screen.queryByRole('columnheader', { name: 'Square' })).toBeNull()
  // and no message: the numbers matter more than the map
  expect(screen.queryByText(new RegExp(REASON))).toBeNull()
  expectShown(deployment)
})
