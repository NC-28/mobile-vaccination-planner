import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test } from 'vitest'
import { SITES_KEY } from '../api/client.js'
import candidatesAnswer from '../testdata/candidateSites.json'
import ownSite from '../testdata/ownVaccinationSite.json'
import sitesAnswer from '../testdata/vaccinationSites.json'
import ListTools, { AS_LOADED, CLEAR_BUTTON, MOST, ORDER_LABEL, SEARCH_LABEL } from './ListTools.jsx'

const SITES = [...sitesAnswer[SITES_KEY], ...candidatesAnswer[SITES_KEY]]
const ORDERS = { Name: (a, b) => a.name.localeCompare(b.name) }

function shown(records) {
  render(
    <ListTools records={records} orders={ORDERS}>
      {(rows) => <table><tbody>{rows.map(({ id, name }) => <tr key={id}><td>{name}</td></tr>)}</tbody></table>}
    </ListTools>,
  )
  return userEvent.setup()
}

const names = () => screen.queryAllByRole('cell').map((cell) => cell.textContent)

test('finds a site by its name or its address, whatever the capitals', async () => {
  const user = shown(SITES)
  await user.type(screen.getByLabelText(SEARCH_LABEL), 'vestal')
  const found = SITES.filter(({ name, address }) => `${name} ${address}`.toLowerCase().includes('vestal'))
  expect(found.length).toBeGreaterThan(1)
  expect(names()).toEqual(found.map(({ name }) => name))
  expect(screen.getByText(`${found.length} of ${SITES.length} sites`)).toBeTruthy()
})

test('starts with the own sites, then as loaded, and sorts on request', async () => {
  const own = { ...ownSite, id: 'own', name: 'Zebra pharmacy' }
  const user = shown([...SITES.slice(0, 3), own])
  expect(screen.getByLabelText(ORDER_LABEL).value).toBe(AS_LOADED)
  expect(names()).toEqual([own.name, ...SITES.slice(0, 3).map(({ name }) => name)])
  await user.selectOptions(screen.getByLabelText(ORDER_LABEL), 'Name')
  expect(names()).toEqual([...SITES.slice(0, 3), own].map(({ name }) => name).sort((a, b) => a.localeCompare(b)))
})

test('says when nothing matches, and the search can be cleared', async () => {
  const user = shown(SITES)
  await user.type(screen.getByLabelText(SEARCH_LABEL), 'zzz')
  expect(names()).toEqual([])
  expect(screen.getByText('No site matches "zzz".')).toBeTruthy()
  await user.click(screen.getByRole('button', { name: CLEAR_BUTTON }))
  // all of them again, the first 100 shown
  expect(screen.getByText(`${SITES.length} of ${SITES.length} sites`)).toBeTruthy()
  expect(names()).toHaveLength(Math.min(SITES.length, MOST))
  expect(document.activeElement).toBe(screen.getByLabelText(SEARCH_LABEL))
})

// as many rows as a list of Kings has, about
const many = (n) => Array.from({ length: n }, (_, i) => ({ ...SITES[i % SITES.length], id: String(i) }))

test('shows a list of 100 whole', () => {
  shown(many(100))
  expect(names()).toHaveLength(100)
  expect(screen.queryByRole('button')).toBeNull()
})

test('shows the first 100 of 101, and all of them on request, with the focus on the first new one', async () => {
  const user = shown(many(101))
  expect(names()).toHaveLength(100)
  await user.click(screen.getByRole('button', { name: 'Show all 101' }))
  expect(names()).toHaveLength(101)
  expect(document.activeElement).toBe(screen.getAllByRole('row')[100])
  expect(screen.queryByRole('button')).toBeNull()
})
