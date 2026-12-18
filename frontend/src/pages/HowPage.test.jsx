import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, expect, test } from 'vitest'
import { setAccount } from '../account.js'
import { noProblems } from '../testdata/axe.js'
import login from '../testdata/login.json'
import {
  areaCount, areas, campaign, count, peopleIn, results, scenario, units, words,
} from '../testdata/plan.js'
import HowPage from './HowPage.jsx'

afterEach(() => setAccount(null))

function open() {
  const { container, unmount } = render(<MemoryRouter><HowPage /></MemoryRouter>)
  return { text: words(container), unmount }
}

const DAYS = (Date.parse(campaign.last_day) - Date.parse(campaign.first_day)) / (24 * 60 * 60 * 1000) + 1

test('explains the method with the numbers of the example plan', async () => {
  const { text } = open()
  expect(document.title).toBe('How it works | Mobile Vaccination Planner')
  expect(screen.getByRole('heading', { level: 1 }).textContent).toBe('How it works')
  expect(text).toContain(`Broome County has ${areas.length}. Each area counts as one point`)
  expect(text).toContain(`An area has access if a vaccination site is within ${campaign.radius_km} km of that point. In Broome County, ${areaCount.served} areas with ${count(peopleIn.served)} people have access, and ${areaCount.without} areas with ${count(peopleIn.without)} people don't.`)
  // three units, two days
  expect([units.length, DAYS]).toEqual([3, 2])
  expect(text).toContain('Each mobile unit visits one place a day, so three of them can visit six places in two days.')
  expect(units.every((unit) => unit.dose_capacity === 500)).toBe(true)
  expect([campaign.first_day, campaign.last_day]).toEqual(['2027-01-11', '2027-01-12'])
  expect(results.selected_sites).toHaveLength(6)
  expect(scenario.selected_sites).toHaveLength(2)
  expect(text).toContain(`Three mobile units with 500 doses each, on January 11 and 12, 2027: six places, and ${count(peopleIn.gains)} more people with a vaccination site within ${campaign.radius_km} km.`)
  expect(peopleIn.gains).toBe(results.metrics.additional_population)
  expect(text).toContain(`The share of people with access goes from ${results.metrics.baseline_coverage_pct}% to ${results.metrics.post_coverage_pct}%. With ${count(scenario.settings.available_doses)} doses in all, it's two places, and ${scenario.metrics.post_coverage_pct}% of people have access.`)
  expect(screen.getByRole('link', { name: 'See the example plan' }).getAttribute('href')).toBe('/example')
  expect(text).toContain('up to 20 campaigns, 20 mobile units and 100 sites of each kind')
  expect(text).toContain('It always reaches at least 63% of the people that the best choice of as many places would')
  expect(text).toContain('Each place gets doses for the people it newly reaches, up to 250, until there are none left.')
  expect(screen.getByRole('link', { name: "FEMA's playbook for vaccination centers" }).getAttribute('href')).toMatch(/^https:\/\/www\.fema\.gov\//)
  expect(screen.getAllByRole('term').map((term) => term.textContent)).toEqual([
    'Area:', 'Access:', 'Vaccination site:', 'Candidate site:', 'Mobile unit:', 'Campaign:', 'Scenario:', 'Square:'])
  // with a space after the word, also for a screen reader and a copy
  expect(screen.getAllByRole('term')[0].parentElement.textContent).toBe('Area: a census tract, counted as one point.')
  expect(await noProblems(document.body)).toEqual([])
})

test('only a visitor is asked to sign up', () => {
  const { unmount } = open()
  expect(screen.getByRole('link', { name: 'Sign up' }).getAttribute('href')).toBe('/signup')
  unmount()
  setAccount(login)
  open()
  expect(screen.queryByRole('link', { name: 'Sign up' })).toBeNull()
})
