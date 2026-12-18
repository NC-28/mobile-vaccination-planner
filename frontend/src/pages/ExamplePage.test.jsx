import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, expect, test, vi } from 'vitest'
import { setAccount } from '../account.js'
import { noProblems } from '../testdata/axe.js'
import login from '../testdata/login.json'
import {
  campaign, count, peopleIn, results, route, scenario, units, words,
} from '../testdata/plan.js'
import ExamplePage from './ExamplePage.jsx'

afterEach(() => {
  setAccount(null)
  vi.unstubAllGlobals()
})

function open() {
  // it needs no api
  vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Failed to fetch')))
  const { container, unmount } = render(<MemoryRouter><ExamplePage /></MemoryRouter>)
  return { container, unmount, user: userEvent.setup() }
}

const { metrics } = results
// as the bar works out its parts
const points = (n) => `${Number(n.toFixed(2))}%`

test('shows the question, the answer and its numbers, without the api', async () => {
  const { container } = open()
  const text = words(container)
  expect(document.title).toBe('Example plan | Mobile Vaccination Planner')
  expect(screen.getByRole('heading', { level: 1 }).textContent).toBe('An example plan: flu clinics in Broome County')
  expect([units.length, campaign.available_doses, campaign.first_day, campaign.last_day]).toEqual([3, 1500, '2027-01-11', '2027-01-12'])
  expect(text).toContain('Three mobile units, 1,500 doses, two days: Mon, Jan 11 to Tue, Jan 12, 2027. Which places should they go to?')
  expect(text).toContain(`${count(metrics.additional_population)} more people in Broome County get a vaccination site within ${campaign.radius_km} km`)
  expect(text).toContain(`The share of people with access goes from ${metrics.baseline_coverage_pct}% to ${metrics.post_coverage_pct}%.`)
  // each row with its people
  expect(within(screen.getByRole('table', { name: 'Who has access' })).getAllByRole('row').map(words)).toEqual([
    `Have access today${count(peopleIn.served)} people${points(metrics.baseline_coverage_pct)}`,
    `Gain access with this plan${count(peopleIn.gains)} people${points(metrics.post_coverage_pct - metrics.baseline_coverage_pct)}`,
    `Still have none${count(peopleIn.none)} people${points(100 - metrics.post_coverage_pct)}`,
  ])
  expect(text).toContain(`${results.selected_sites.length} sites get ${count(metrics.doses_allocated)} doses, and none are left over.`)
  expect(text).toContain(`With ${count(scenario.settings.available_doses)} doses instead of ${count(campaign.available_doses)}, the plan has ${scenario.metrics.sites_selected} places, and ${scenario.metrics.post_coverage_pct}% of people have access.`)
  expect(fetch).not.toHaveBeenCalled()
  expect(await noProblems(container)).toEqual([])
})

test('the map shows the plan first, and today with the switch', async () => {
  const { container, user } = open()
  expect([...container.querySelectorAll('.dots .stop')].map((stop) => stop.textContent)).toEqual(
    results.selected_sites.map((_, i) => String(i + 1)))
  expect(words(container.querySelector('.plan-switch p'))).toBe(
    `With three mobile units out for two days, ${count(peopleIn.gains)} more people in Broome County have a vaccination site within 5 km. ${count(peopleIn.none)} still have none.`)
  await user.click(screen.getByRole('button', { name: 'Today' }))
  expect(container.querySelector('.dots .stop')).toBeNull()
  expect(words(container.querySelector('.plan-switch p'))).toBe(
    `${count(peopleIn.gains + peopleIn.none)} people in Broome County have no vaccination site within 5 km.`)
})

test('one timetable for each mobile unit, with every visit', () => {
  open()
  const number = (id) => String(results.selected_sites.findIndex((site) => site.site_id === id) + 1)
  for (const { unit, visits } of route.routes) {
    const section = screen.getByRole('region', { name: unit.name })
    expect(within(section).getByRole('heading', { level: 3 }).textContent).toBe(unit.name)
    const rows = within(section).getAllByRole('row').slice(1)
    expect(rows.map((row) => within(row).getAllByRole('cell')[0].textContent)).toEqual(visits.map((visit) => number(visit.site_id)))
    expect(rows.map((row) => within(row).getAllByRole('cell')[1].textContent)).toEqual(
      visits.map(({ date }) => ({ '2027-01-11': 'Mon, Jan 11, 2027', '2027-01-12': 'Tue, Jan 12, 2027' })[date]))
  }
  expect(screen.getAllByRole('region')).toHaveLength(units.length)
})

test('leads to an own plan', () => {
  const { unmount } = open()
  expect(screen.getByRole('link', { name: 'Sign up and plan your own' }).getAttribute('href')).toBe('/signup')
  expect(screen.getByRole('link', { name: 'How it works' }).getAttribute('href')).toBe('/how-it-works')
  unmount()
  setAccount(login)
  open()
  expect(screen.queryByRole('link', { name: 'Sign up and plan your own' })).toBeNull()
  expect(screen.getByRole('link', { name: 'Create a campaign' }).getAttribute('href')).toBe('/campaigns')
})
