import { act, render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { Link, MemoryRouter, Route, Routes } from 'react-router-dom'
import { afterEach, expect, test, vi } from 'vitest'
import {
  API_URL, CAMPAIGNS_PATH, CANDIDATES_PATH, COUNTY_ARG, FORM_KEY, SCENARIOS_KEY, SITES_KEY,
} from '../api/client.js'
import { RETRY_BUTTON } from '../components/LoadError.jsx'
import {
  ALREADY_OUT_TITLE, COVERAGE_LABELS, GONE_MSG, SIMULATE_BUTTON, STAT_LABELS,
} from '../components/RunDetails.jsx'
import { LEFT_OUT_HEADER, formatCoverage } from '../components/RunsTable.jsx'
import { LEAVE_OUT_HEADER, NO_SITES_MSG } from '../components/SelectedSitesTable.jsx'
import { formatCount, formatPercent } from '../format.js'
import campaign from '../testdata/campaign.json'
import campaignsAnswer from '../testdata/campaigns.json'
import candidatesAnswer from '../testdata/candidateSites.json'
import deployment from '../testdata/deployment.json'
import emptyCampaign from '../testdata/emptyCampaign.json'
import emptyDeployment from '../testdata/emptyDeployment.json'
import { answer, fakeApi } from '../testdata/fakeApi.js'
import formAnswer from '../testdata/form.json'
import scenariosAnswer from '../testdata/scenarios.json'
import ResultsPage, {
  ERROR_MSG, FORM_ERROR, LOADING_MSG, MAP_LINK, NO_RESULTS_MSG, RESULTS_NAME, SCENARIO_NAME,
} from './ResultsPage.jsx'

const FIELDS = formAnswer[FORM_KEY]
const FORM = { data: FIELDS, error: null, loading: false }
const SCENARIOS = scenariosAnswer[SCENARIOS_KEY]
// the last one changes every setting, and leaves out a site
const ALL_CHANGED = SCENARIOS.at(-1)
const DRAFT = campaignsAnswer.Campaigns.find(({ status }) => status === 'Draft')
const SETTINGS = ['available_doses', 'mobile_units', 'max_sites', 'radius_km']
const OTHER_LINK = 'Another campaign'
const REASON = 'available_doses must be a whole number >= 0: 2.5'

let fetchMock

// show the results of a campaign, from these answers
async function open(shown = campaign, results = deployment, scenarios = SCENARIOS, answers = {}) {
  const path = `${CAMPAIGNS_PATH}/${shown.id}`
  fetchMock = fakeApi({
    [`GET ${path}`]: shown,
    ...(results && { [`GET ${path}/deployment`]: results }),
    [`GET ${path}/scenarios`]: { [SCENARIOS_KEY]: scenarios },
    [`GET ${CANDIDATES_PATH}?${COUNTY_ARG}=${shown.county_fips}`]: candidatesAnswer,
    ...answers,
  })
  renderPage(shown.id)
  await screen.findByRole('heading', { name: shown.name })
  return userEvent.setup()
}

function renderPage(id, form = FORM) {
  render(
    <MemoryRouter initialEntries={[`/campaigns/${id}/results`]}>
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

// the numbers of the run on screen
function expectShown({ metrics, selected_sites: sites }) {
  const numbers = {
    [COVERAGE_LABELS.before]: formatPercent(metrics.baseline_coverage_pct),
    [COVERAGE_LABELS.after]: formatPercent(metrics.post_coverage_pct),
    [STAT_LABELS.reached]: formatCount(metrics.additional_population),
    [STAT_LABELS.sites]: String(metrics.sites_selected),
    [STAT_LABELS.allocated]: formatCount(metrics.doses_allocated),
    [STAT_LABELS.unused]: formatCount(metrics.doses_unused),
  }
  for (const [label, text] of Object.entries(numbers)) {
    expect(within(screen.getByRole('group', { name: label })).getByText(text)).toBeTruthy()
  }
  const bars = [COVERAGE_LABELS.before, COVERAGE_LABELS.after].map(
    (name) => screen.getByRole('progressbar', { name }))
  expect(bars.map(({ value, max }) => [value, max])).toEqual(
    [[metrics.baseline_coverage_pct, 100], [metrics.post_coverage_pct, 100]])
  for (const { name, address } of sites) {
    expect(screen.getByRole('row', { name: new RegExp(address) }).textContent).toContain(name)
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
    name, ...SETTINGS.map((setting) => formatCount(settings[setting])),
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
  expect(screen.getByText(`${county} · ${campaign.status}`)).toBeTruthy()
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
    expect(SETTINGS.map((name) => settingBox(name).value)).toEqual(
      SETTINGS.map((name) => String(scenario.settings[name])))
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
  expect(screen.queryByRole('progressbar')).toBeNull()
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
    await user.click(screen.getByRole('checkbox', { name: `${LEAVE_OUT_HEADER} ${name}` }))
  }
  const changes = { available_doses: 1000, mobile_units: 2, max_sites: 3, radius_km: 2.5 }
  for (const [name, value] of Object.entries(changes)) {
    await user.clear(settingBox(name))
    await user.type(settingBox(name), String(value))
  }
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
  const box = () => screen.getByRole('checkbox', { name })
  expect(box().checked).toBe(true)
  await user.click(box())
  // it stays listed, so it can be ticked again
  expect(box().checked).toBe(false)
  await user.click(screen.getByRole('button', { name: SIMULATE_BUTTON }))
  expect(simulated()[0][1].unavailable_site_ids).toEqual([])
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

test('old scenarios of another county are not compared', async () => {
  const elsewhere = { ...SCENARIOS[0], id: 'x', settings: { ...SCENARIOS[0].settings, county_fips: '36081' } }
  await open(campaign, deployment, [elsewhere, ...SCENARIOS])
  expect(comparison()).toEqual(EVERY_ROW)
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
