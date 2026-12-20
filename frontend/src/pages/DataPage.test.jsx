import { readFileSync } from 'node:fs'
import { render, screen, within } from '@testing-library/react'
import { expect, test } from 'vitest'
import { noProblems } from '../testdata/axe.js'
import DataPage from './DataPage.jsx'

// the docs that the numbers, dates and links come from, each in one line
const doc = (file) => readFileSync(`../${file}`, 'utf8').replaceAll(/\s+/g, ' ')
const README = doc('README.md')
const SITES = doc('vaccination_sites/README.md')
const PLACES = doc('candidate_sites/README.md')
const DOCS = [doc('ARCHITECTURE.md'), SITES, PLACES].join(' ')
// a date of the docs, like 2026-11-23, as the page writes it
const LONG = new Intl.DateTimeFormat('en-US', { month: 'long', day: 'numeric', year: 'numeric', timeZone: 'UTC' })
const day = (text) => LONG.format(new Date(text))
const year = (text) => text.slice(0, 4)

// for each source: what the README says, and the date its own README gives
const ROWS = {
  'Areas and their people': { readme: ['5,411 census tracts'], page: ['5,411 areas'], asOf: '2020 Census' },
  'Vaccination sites': {
    readme: ['4,674 pharmacies in New York, and those of the other states'],
    page: ['4,674 pharmacies in New York, and those of the other states'],
    asOf: `${day(SITES.match(/networks as of (\d{4}-\d\d-\d\d)/)[1])} for the networks, ${day(SITES.match(/registry as of (\d{4}-\d\d-\d\d)/)[1])} for the registry`,
  },
  'Public schools': {
    readme: ['4,831 public schools'],
    page: ['4,831'],
    asOf: `${(([, years, published]) => `The school year ${years}, published ${day(published)}`)(
      PLACES.match(/school year (\d{4}-\d\d), published (\d{4}-\d\d-\d\d)/))}, and the characteristics of ${PLACES.match(/characteristics of (\d{4}-\d\d)/)[1]}`,
  },
  Colleges: {
    readme: ['305 colleges'],
    page: ['305'],
    asOf: `${(([, years, published]) => `${years}, published ${day(published)}`)(
      PLACES.match(/program for (\d{4}-\d\d), published (\d{4}-\d\d-\d\d)/))}, and the directory of ${PLACES.match(/directory of (\d{4})/)[1]}`,
  },
  Libraries: { readme: ['1,055 libraries'], page: ['1,055'], asOf: `The survey of ${PLACES.match(/Public Libraries Survey (\d{4})/)[1]}` },
  'City, town and village halls': {
    readme: ['1,220 town halls'],
    page: ['1,220'],
    asOf: (([, first, last, got]) => `${day(got)}, when it was downloaded. Its records are from ${year(first)} to ${year(last)}`)(
      PLACES.match(/between (\S+) and (\S+) \(`LOADDATE`\)\. Each file is a query response saved as downloaded on (\d{4}-\d\d-\d\d)/)),
  },
  'Community centers': { readme: ['535 community centers'], page: ['535'], asOf: day(PLACES.match(/data as of (\d{4}-\d\d-\d\d)/)[1]) },
  'Streets behind the maps': { readme: [], page: ["None. They're only to look at, and no number depends on them"], asOf: 'Today' },
}

test('every source with its date, its numbers and its link, as the docs have them', async () => {
  const { container } = render(<DataPage />)
  expect(document.title).toBe('Data and limits | Reach')
  const rows = within(screen.getByRole('table', { name: 'Sources' })).getAllByRole('row').slice(1)
  expect(rows.map((row) => within(row).getAllByRole('cell')[0].textContent)).toEqual(Object.keys(ROWS))
  for (const row of rows) {
    const [what, , asOf, count] = within(row).getAllByRole('cell').map((cell) => cell.textContent)
    const { readme, page, asOf: date } = ROWS[what]
    expect(asOf).toBe(date)
    // each number with its word, as the README has it, and only those numbers
    for (const phrase of readme) {
      expect(README).toContain(phrase)
    }
    expect(count.match(/\d[\d,]*/g) ?? []).toEqual(readme.flatMap((phrase) => phrase.match(/\d[\d,]*/g)))
    for (const phrase of page) {
      expect(count).toContain(phrase)
    }
  }
  for (const link of within(screen.getByRole('table')).getAllByRole('link')) {
    expect(DOCS).toContain(link.getAttribute('href'))
  }
  expect(container.textContent).toContain('Every loaded candidate site counts as big enough for 250 doses a day.')
  expect(screen.getByRole('link', { name: 'Open Database License' }).getAttribute('href')).toBe('https://www.openstreetmap.org/copyright')
  expect(await noProblems(container)).toEqual([])
})
