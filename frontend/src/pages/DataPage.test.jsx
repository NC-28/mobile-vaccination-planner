import { readFileSync } from 'node:fs'
import { render, screen, within } from '@testing-library/react'
import { expect, test } from 'vitest'
import { noProblems } from '../testdata/axe.js'
import DataPage from './DataPage.jsx'

// the docs that the numbers and links come from
const doc = (file) => readFileSync(`../${file}`, 'utf8').replaceAll(/\s+/g, ' ')
const README = doc('README.md')
const DOCS = ['ARCHITECTURE.md', 'vaccination_sites/README.md', 'candidate_sites/README.md'].map(doc).join(' ')

test('every source with its date, its numbers and its link, as the docs have them', async () => {
  const { container } = render(<DataPage />)
  expect(document.title).toBe('Data and limits | Mobile Vaccination Planner')
  const rows = within(screen.getByRole('table', { name: 'Sources' })).getAllByRole('row').slice(1)
  expect(rows.map((row) => within(row).getAllByRole('cell')[0].textContent)).toEqual([
    'Areas and their people', 'Vaccination sites', 'Public schools, libraries and colleges', 'City, town and village halls',
    'Community centers', 'Streets behind the maps'])
  // every number of the column How many is one of the README
  const numbers = rows.flatMap((row) => within(row).getAllByRole('cell')[3].textContent.match(/\d[\d,]*/g) ?? [])
  expect(numbers).toEqual(['5,411', '4,208', '22', '4,391', '762', '332', '1,220', '535'])
  for (const number of numbers) {
    expect(README).toMatch(new RegExp(`\\b${number}\\b`))
  }
  // the page of the medicaid list is /d/, its file in the README /resource/
  for (const link of within(screen.getByRole('table')).getAllByRole('link')) {
    expect(DOCS).toContain(link.getAttribute('href').replace('/d/', '/resource/'))
  }
  // the dates, as the data's own files write them
  for (const date of ['2026-11-23', '2026-12-09', '2026-12-10', '261208']) {
    expect(DOCS).toContain(date)
  }
  expect(DOCS).toContain('between 2018-10-25 and 2026-08-05')
  expect(container.textContent).toContain('Every loaded candidate site counts as big enough for 250 doses a day.')
  expect(screen.getByRole('link', { name: 'Open Database License' }).getAttribute('href')).toBe('https://www.openstreetmap.org/copyright')
  expect(await noProblems(container)).toEqual([])
})
