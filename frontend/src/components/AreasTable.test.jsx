import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test, vi } from 'vitest'
import { noProblems } from '../testdata/axe.js'
import AreasTable from './AreasTable.jsx'

const AREAS = [
  { key: '1', kind: 'none', square: 'C4', name: 'Area 126', town: 'Kirkwood', people: 5481 },
  { key: '2', kind: 'gains', square: 'A3', name: 'Area 102', town: 'Maine', people: 5168, by: 2 },
  { key: '3', kind: 'served', square: 'B4', name: 'Area 1', town: undefined, people: 1 },
]
const PROPS = { areas: AREAS, radius: 5, squares: true, plan: false, picked: null }
const rows = () => screen.getAllByRole('row').map((row) => [...row.cells].map((cell) => cell.textContent.replace('\u00a0', ' ')))

test('lists the areas without access, and the others on demand', async () => {
  const { container } = render(<AreasTable {...PROPS} onPick={vi.fn()} />)
  const without = [['Square', 'Area', 'People'], ['C4', 'Area 126, near Kirkwood', '5,481'], ['A3', 'Area 102, near Maine', '5,168']]
  expect(rows()).toEqual(without)
  const more = screen.getByRole('button', { name: 'Show the 1 area with access too' })
  expect(more.getAttribute('aria-expanded')).toBe('false')
  await userEvent.click(more)
  expect(rows()).toEqual([...without, ['Areas with access'], ['B4', 'Area 1', '1']])
  expect(await noProblems(container)).toEqual([])
  await userEvent.click(screen.getByRole('button', { name: 'Hide the area with access', expanded: true }))
  expect(rows()).toEqual(without)
})

test('says what a plan changes, and leaves out squares that are not known', () => {
  render(<AreasTable {...PROPS} squares={false} plan onPick={vi.fn()} />)
  expect(rows()).toEqual([
    ['Area', 'People', 'With this plan'], ['Area 126, near Kirkwood', '5,481', 'Still without'],
    ['Area 102, near Maine', '5,168', 'Gains access from 2']])
})

test('picks an area, and drops it again', async () => {
  const onPick = vi.fn()
  const { rerender } = render(<AreasTable {...PROPS} onPick={onPick} />)
  await userEvent.click(screen.getByRole('button', { name: 'Area 102, near Maine', pressed: false }))
  expect(onPick).toHaveBeenLastCalledWith('2')
  rerender(<AreasTable {...PROPS} picked="2" onPick={onPick} />)
  await userEvent.click(screen.getByRole('button', { name: 'Area 102, near Maine', pressed: true }))
  expect(onPick).toHaveBeenLastCalledWith(null)
})

test('says so if every area has access', () => {
  render(<AreasTable {...PROPS} areas={AREAS.slice(2)} onPick={vi.fn()} />)
  expect(screen.getByText('Every area has a vaccination site within 5 km.')).toBeTruthy()
  expect(screen.queryByRole('table')).toBeNull()
})

test('a group of more than 100 areas shows 100, and all of them on request', async () => {
  // like Kings, where 805 areas have access
  const served = Array.from({ length: 101 }, (_, i) => ({ key: `s${i}`, kind: 'served', square: 'A1', name: `Area ${i + 1}`, people: 101 - i }))
  render(<AreasTable {...PROPS} areas={[AREAS[0], ...served]} onPick={vi.fn()} />)
  await userEvent.click(screen.getByRole('button', { name: 'Show the 101 areas with access too' }))
  // the head, the area without, the head of the group and 100 of it
  expect(screen.getAllByRole('row')).toHaveLength(103)
  await userEvent.click(screen.getByRole('button', { name: 'Show all 102' }))
  expect(screen.getAllByRole('row')).toHaveLength(104)
  expect(document.activeElement).toBe(screen.getByRole('button', { name: 'Area 101' }))
  expect(screen.queryByRole('button', { name: /^Show all/ })).toBeNull()
})
