import { render, screen, within } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { afterEach, expect, test, vi } from 'vitest'
import { CAMPAIGNS_PATH, FORM_KEY } from '../api/client.js'
import { RETRY_BUTTON } from '../components/LoadError.jsx'
import { COVERAGE_LABELS, STAT_LABELS } from '../components/RunDetails.jsx'
import { NO_SITES_MSG } from '../components/SelectedSitesTable.jsx'
import { formatCount, formatPercent } from '../format.js'
import campaign from '../testdata/campaign.json'
import campaignsAnswer from '../testdata/campaigns.json'
import deployment from '../testdata/deployment.json'
import emptyCampaign from '../testdata/emptyCampaign.json'
import emptyDeployment from '../testdata/emptyDeployment.json'
import { answer, fakeApi } from '../testdata/fakeApi.js'
import formAnswer from '../testdata/form.json'
import ResultsPage, { ERROR_MSG, FORM_ERROR, LOADING_MSG, NO_RESULTS_MSG } from './ResultsPage.jsx'

const FIELDS = formAnswer[FORM_KEY]
const FORM = { data: FIELDS, error: null, loading: false }
const DRAFT = campaignsAnswer.Campaigns.find(({ status }) => status === 'Draft')
const REASON = 'out of order'

// show the results of a campaign, from these answers
async function open(shown = campaign, results = deployment) {
  const path = `${CAMPAIGNS_PATH}/${shown.id}`
  fakeApi({ [`GET ${path}`]: shown, ...(results && { [`GET ${path}/deployment`]: results }) })
  renderPage(shown.id)
  await screen.findByRole('heading', { name: shown.name })
}

function renderPage(id, form = FORM) {
  render(
    <MemoryRouter initialEntries={[`/campaigns/${id}/results`]}>
      <Routes>
        <Route path="/campaigns/:id/results" element={<ResultsPage form={form} />} />
      </Routes>
    </MemoryRouter>,
  )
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
}

afterEach(() => {
  vi.unstubAllGlobals()
})

test('shows the results of the campaign', async () => {
  await open()
  const county = FIELDS.find((field) => field.fld_nm === 'county_fips').choices[campaign.county_fips]
  expect(screen.getByText(`${county} · ${campaign.status}`)).toBeTruthy()
  expectShown(deployment)
  expect(screen.queryByText(new RegExp(NO_RESULTS_MSG))).toBeNull()
})

test('explains an empty plan', async () => {
  await open(emptyCampaign, emptyDeployment)
  expectShown(emptyDeployment)
  expect(screen.getByText(NO_SITES_MSG)).toBeTruthy()
})

test('a draft has no results', async () => {
  await open(DRAFT, null)
  expect(screen.getByText(new RegExp(NO_RESULTS_MSG))).toBeTruthy()
  expect(screen.queryByRole('progressbar')).toBeNull()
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
