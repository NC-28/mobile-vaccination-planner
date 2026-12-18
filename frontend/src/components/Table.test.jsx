import { render, screen, within } from '@testing-library/react'
import { expect, test } from 'vitest'
import { noProblems } from '../testdata/axe.js'
import { Cell, Row, Table } from './Table.jsx'

function shown() {
  return render(
    <Table head={['Name', 'Address', 'Status', '']}>
      <Row>
        <Cell label="Name" name>CVS Albany LLC</Cell>
        <Cell label="Address">138 Vestal Pkwy W, Vestal, NY 13850-1542</Cell>
        <Cell label="Status">Open</Cell>
        <Cell buttons><button type="button">Edit</button></Cell>
      </Row>
    </Table>,
  )
}

test('has the roles of a table written out, since a phone shows its rows as blocks', async () => {
  const { container } = shown()
  const table = screen.getByRole('table')
  expect(within(table).getAllByRole('rowgroup')).toHaveLength(2)
  expect(within(table).getAllByRole('columnheader').map((head) => head.textContent)).toEqual(['Name', 'Address', 'Status'])
  const [, row] = within(table).getAllByRole('row')
  // the name is a cell like the others
  expect(within(row).getAllByRole('cell').map((cell) => cell.textContent)).toEqual(
    ['CVS Albany LLC', '138 Vestal Pkwy W, Vestal, NY 13850-1542', 'Open', 'Edit'])
  // as attributes, since jsdom has no css to take the ones of the tags away
  const roles = (selector) => [...container.querySelectorAll(selector)].map((part) => part.getAttribute('role'))
  expect(roles('table, thead, tbody')).toEqual(['table', 'rowgroup', 'rowgroup'])
  expect(roles('tr')).toEqual(['row', 'row'])
  expect(roles('th')).toEqual(['columnheader', 'columnheader', 'columnheader'])
  expect(roles('tbody td')).toEqual(['cell', 'cell', 'cell', 'cell'])
  expect(await noProblems(container)).toEqual([])
})

test('a value has its column name for a phone, but not the name of the row or its buttons', () => {
  shown()
  const [, row] = screen.getAllByRole('row')
  expect(within(row).getAllByRole('cell').map((cell) => cell.dataset.label ?? null)).toEqual([null, 'Address', 'Status', null])
})
