import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { afterEach, expect, test, vi } from 'vitest'
import {
  AREAS_PATH, CAMPAIGNS_PATH, CANDIDATES_PATH, COUNTIES_PATH, COUNTY_ARG, DEPLOYMENTS_PATH, SITES_PATH, areasQuery,
} from '../api/client.js'
import { formatName } from '../format.js'
import areasAnswer from '../testdata/areas.json'
import campaign from '../testdata/campaign.json'
import campaignsAnswer from '../testdata/campaigns.json'
import candidatesAnswer from '../testdata/candidateSites.json'
import countiesAnswer from '../testdata/counties.json'
import deployment from '../testdata/deployment.json'
import { fakeApi } from '../testdata/fakeApi.js'
import { noProblems } from '../testdata/axe.js'
import route from '../testdata/route.json'
import sitesAnswer from '../testdata/vaccinationSites.json'
import SheetsPage from './SheetsPage.jsx'

const DRAFT = campaignsAnswer.Campaigns.find(({ status }) => status === 'Draft')
const COUNTY = `${COUNTY_ARG}=${campaign.county_fips}`
const ANSWERS = {
  [`GET ${CAMPAIGNS_PATH}/${campaign.id}`]: campaign,
  [`GET ${CAMPAIGNS_PATH}/${campaign.id}/deployment`]: deployment,
  [`GET ${DEPLOYMENTS_PATH}/${deployment.id}/route`]: route,
  [`GET ${COUNTIES_PATH}`]: countiesAnswer,
}
// what the map and the squares need, and the places that name a base
const MAP_ANSWERS = {
  [`GET ${AREAS_PATH}?${areasQuery(campaign.county_fips, deployment.settings.radius_km)}`]: areasAnswer,
  [`GET ${SITES_PATH}?${COUNTY}`]: sitesAnswer,
  [`GET ${CANDIDATES_PATH}?${COUNTY}`]: candidatesAnswer,
}

afterEach(() => {
  vi.unstubAllGlobals()
})

function open(id, answers) {
  fakeApi(answers)
  render(
    <MemoryRouter initialEntries={[`/campaigns/${id}/sheets`]}>
      <Routes>
        <Route path="/campaigns/:id/sheets" element={<SheetsPage />} />
      </Routes>
    </MemoryRouter>,
  )
}

// each sheet as its heading, its lines and the place of each stop
const sheets = () => screen.getAllByRole('region').map((sheet) => ({
  name: within(sheet).getByRole('heading').textContent,
  lines: [...sheet.querySelectorAll(':scope > p')].map((line) => line.textContent),
  stops: within(sheet).getAllByRole('row').slice(1).map((row) => within(row).getAllByRole('cell').map((cell) => cell.textContent)),
}))

test('a sheet for each mobile unit, with its base, its stops on the map and in a timetable', async () => {
  open(campaign.id, { ...ANSWERS, ...MAP_ANSWERS })
  await waitFor(() => expect(screen.getAllByRole('columnheader', { name: 'Square' })).toHaveLength(3))
  const number = (id) => String(deployment.selected_sites.findIndex(({ site_id: site }) => site === id) + 1)
  expect(sheets().map(({ name, lines }) => [name, lines.slice(0, 2)])).toEqual(route.routes.map(({ unit }) => [
    unit.name, ['Broome flu clinics, Broome County', 'Base: Binghamton City Hall']]))
  for (const [i, { stops }] of sheets().entries()) {
    expect(stops.map(([stop, , , place, square]) => [stop, place, /^[A-H][1-8]$/.test(square)])).toEqual(
      route.routes[i].visits.map((visit) => [number(visit.site_id), `${formatName(visit.name)}${formatName(visit.address)}`, true]))
  }
  // its own stops filled, by their numbers, and the others as outlines
  for (const [i, sheet] of screen.getAllByRole('region').entries()) {
    expect([...sheet.querySelectorAll('.stop:not(.other) text')].map(({ textContent }) => textContent).sort()).toEqual(
      route.routes[i].visits.map((visit) => number(visit.site_id)).sort())
    expect(sheet.querySelectorAll('.stop.other')).toHaveLength(deployment.selected_sites.length - route.routes[i].visits.length)
    // and the key says what the outlines are
    expect(within(sheet).getByText('Stops of the other mobile units')).toBeTruthy()
  }
  expect(await noProblems(document.body)).toEqual([])
})

test('without the areas and the sites, a sheet has no map and no squares, and everything else', async () => {
  open(campaign.id, ANSWERS)
  await waitFor(() => expect(screen.getAllByRole('region')).toHaveLength(3))
  expect(screen.queryByRole('columnheader', { name: 'Square' })).toBeNull()
  expect(screen.queryByRole('img')).toBeNull()
  expect(sheets()[0].lines[1]).toBe('Base: 42.0965, -75.9121')
})

test('without the candidate sites too, and it stops waiting for the map', async () => {
  const { [`GET ${CANDIDATES_PATH}?${COUNTY}`]: candidates, ...others } = MAP_ANSWERS
  expect(candidates).toBeTruthy()
  open(campaign.id, { ...ANSWERS, ...others })
  await waitFor(() => expect(screen.getAllByRole('region')).toHaveLength(3))
  await waitFor(() => expect(document.querySelectorAll('.stop-map')).toHaveLength(0))
  expect(screen.queryByRole('columnheader', { name: 'Square' })).toBeNull()
})

test('a unit without visits gets no sheet, and the button prints', async () => {
  const [first, ...others] = route.routes
  const print = vi.fn()
  vi.stubGlobal('print', print)
  open(campaign.id, { ...ANSWERS, [`GET ${DEPLOYMENTS_PATH}/${deployment.id}/route`]: { ...route, routes: [{ ...first, visits: [] }, ...others] } })
  expect(await screen.findByText(`${first.unit.name} has no visits, so it has no sheet.`)).toBeTruthy()
  expect(screen.getAllByRole('region').map((sheet) => within(sheet).getByRole('heading').textContent)).toEqual(
    others.map(({ unit }) => unit.name))
  await userEvent.click(screen.getByRole('button', { name: 'Print the sheets' }))
  expect(print).toHaveBeenCalledTimes(1)
})

test('without results there are no sheets', async () => {
  open(DRAFT.id, { [`GET ${CAMPAIGNS_PATH}/${DRAFT.id}`]: DRAFT, [`GET ${COUNTIES_PATH}`]: countiesAnswer })
  expect(await screen.findByText('This campaign has no results yet, so there are no sheets.')).toBeTruthy()
  expect(screen.queryByRole('region')).toBeNull()
  expect(screen.queryByRole('button', { name: 'Print the sheets' })).toBeNull()
})
