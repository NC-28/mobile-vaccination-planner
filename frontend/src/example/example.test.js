import { readFileSync } from 'node:fs'
import { expect, test } from 'vitest'
import { AREAS_KEY, COUNTIES_KEY, SITES_KEY } from '../api/client.js'
import { weekdays } from '../dates.js'
import { makeGrid } from '../grid.js'
import areasAnswer from '../testdata/areas.json'
import candidatesAnswer from '../testdata/candidateSites.json'
import countiesAnswer from '../testdata/counties.json'
import sitesAnswer from '../testdata/vaccinationSites.json'
import {
  COUNTY, areas, campaign, counts, gaining, grid, inWords, people, results, scenario, stops, units,
} from './example.js'
import plan from './plan.json'
import route from './route.json'

const { metrics } = results
const total = people.served + people.gains + people.none
// as the backend rounds it
const percent = (part) => Number((100 * part / total).toFixed(2))

test('the sample is a copy of the one that load_demo gives to an account', () => {
  expect(plan.demo).toEqual(JSON.parse(readFileSync('../data/bkup/demo.json', 'utf8')))
  expect(countiesAnswer[COUNTIES_KEY].find(({ fips }) => fips === campaign.county_fips).name).toBe(COUNTY)
  expect(results.id).toBe(campaign.deployment_id)
  expect([results.is_scenario, scenario.is_scenario]).toEqual([false, true])
})

test('the route visits each chosen site once, on a day of the campaign, with its doses', () => {
  const visits = route.routes.flatMap((one) => one.visits)
  const byId = (list) => list.map(({ site_id: id, doses }) => [id, doses]).sort()
  expect(byId(visits)).toEqual(byId(stops))
  expect(route.routes.map(({ unit }) => unit.id).sort()).toEqual(units.map(({ id }) => id).sort())
  for (const { unit, visits: days } of route.routes) {
    // one place a day
    expect(new Set(days.map(({ date }) => date)).size).toBe(days.length)
    for (const { date } of days) {
      expect(date >= campaign.first_day && date <= campaign.last_day).toBe(true)
      expect(unit.operating_window.days).toContain(weekdays(date, date)[0])
    }
  }
})

test('the people in the areas give the same numbers as the results', () => {
  expect(people.gains).toBe(metrics.additional_population)
  expect(percent(people.served)).toBe(metrics.baseline_coverage_pct)
  expect(percent(people.served + people.gains)).toBe(metrics.post_coverage_pct)
  expect(counts.served + counts.gains + counts.none).toBe(areas.length)
  // each area gains access from one site only
  expect(stops.flatMap((stop) => stop.new_area_ids)).toHaveLength(gaining.size)
  expect(counts.gains).toBe(gaining.size)
})

test("the areas and their squares are the map's", () => {
  // these are broome's complete lists
  expect(areas).toEqual(areasAnswer[AREAS_KEY])
  expect(grid).toEqual(makeGrid(areas, [...sitesAnswer[SITES_KEY], ...candidatesAnswer[SITES_KEY]]))
})

test.each([[1, 'one'], [3, 'three'], [12, '12']])('writes %s as %s', (n, word) => {
  expect(inWords(n)).toBe(word)
})
