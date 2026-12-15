import { render, screen, within } from '@testing-library/react'
import { expect, test } from 'vitest'
import { formatCount } from '../format.js'
import deployment from '../testdata/deployment.json'
import SelectedSitesTable, { NO_SITES_MSG } from './SelectedSitesTable.jsx'

const SITES = deployment.selected_sites

test('shows every site in order, with where it is and what it gives', () => {
  render(<SelectedSitesTable sites={SITES} />)
  const rows = screen.getAllByRole('row').slice(1)
  expect(rows.map((row) => within(row).getAllByRole('cell').map((cell) => cell.textContent)))
    .toEqual(SITES.map((site) => [
      site.name, site.address, formatCount(site.gain), formatCount(site.doses),
      String(site.new_area_ids.length)]))
})

test('explains an empty plan', () => {
  render(<SelectedSitesTable sites={[]} />)
  expect(screen.getByText(NO_SITES_MSG)).toBeTruthy()
  expect(screen.queryByRole('table')).toBeNull()
})
