import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test, vi } from 'vitest'
import { formatCount, formatName } from '../format.js'
import deployment from '../testdata/deployment.json'
import SelectedSitesTable, { LEAVE_OUT_HEADER, NO_SITES_MSG } from './SelectedSitesTable.jsx'

const SITES = deployment.selected_sites

test('shows every site in order, with where it is and what it gives', () => {
  render(<SelectedSitesTable sites={SITES} leftOut={[]} exists={() => true} onToggle={vi.fn()} />)
  const rows = screen.getAllByRole('row').slice(1)
  expect(rows.map((row) => within(row).getAllByRole('cell').slice(0, -1).map((cell) => cell.textContent)))
    .toEqual(SITES.map((site, i) => [
      String(i + 1), formatName(site.name), formatName(site.address), formatCount(site.gain), formatCount(site.doses),
      String(site.new_area_ids.length)]))
})

test('ticks the sites that are left out, and passes on a click', async () => {
  const onToggle = vi.fn()
  const gone = SITES[3].site_id
  render(
    <SelectedSitesTable
      sites={SITES}
      leftOut={[SITES[1].site_id]}
      exists={(id) => id !== gone}
      onToggle={onToggle}
    />)
  const boxes = screen.getAllByRole('checkbox')
  expect(boxes.map((box) => box.checked)).toEqual(SITES.map((_, i) => i === 1))
  // a site that's gone can't be left out
  expect(boxes.map((box) => box.disabled)).toEqual(SITES.map((_, i) => i === 3))
  await userEvent.click(screen.getByRole('checkbox', { name: `${LEAVE_OUT_HEADER} ${formatName(SITES[2].name)}` }))
  expect(onToggle.mock.calls).toEqual([[SITES[2].site_id]])
})

test('explains an empty plan', () => {
  render(<SelectedSitesTable sites={[]} leftOut={[]} onToggle={vi.fn()} />)
  expect(screen.getByText(NO_SITES_MSG)).toBeTruthy()
  expect(screen.queryByRole('table')).toBeNull()
})
