import { render, screen, within } from '@testing-library/react'
import { expect, test } from 'vitest'
import { noProblems } from '../testdata/axe.js'
import AccessBar from './AccessBar.jsx'

const rows = () => within(screen.getByRole('table', { name: 'Who has access' })).getAllByRole('row').map((row) => row.textContent)
const parts = (container) => [...container.querySelectorAll('.part')].map((part) => part.className)

// the numbers of testdata/deployment.json, and the parts worked out by hand
test('shows who has access today, who gains it and who still has none, to two decimals', async () => {
  const { container } = render(<AccessBar before={77.35} after={93.67} gain={32422} />)
  expect(rows()).toEqual(['Have access today77.35%', 'Gain access with this plan32,422 people16.32%', 'Still have none6.33%'])
  expect(screen.getByRole('img').getAttribute('aria-label')).toBe(
    'Have access today: 77.35%. Gain access with this plan: 16.32%. Still have none: 6.33%.')
  expect(parts(container)).toEqual(['part served', 'part gains', 'part none'])
  expect(await noProblems(container)).toEqual([])
})

test('a plan that gives nobody access has no part for it', () => {
  const { container } = render(<AccessBar before={77.35} after={77.35} gain={0} />)
  expect(rows()).toEqual(['Have access today77.35%', 'Gain access with this plan0 people0%', 'Still have none22.65%'])
  expect(parts(container)).toEqual(['part served', 'part none'])
})

test('where everyone has access, the bar is one part', () => {
  const { container } = render(<AccessBar before={100} after={100} gain={0} />)
  expect(rows()).toEqual(['Have access today100%', 'Gain access with this plan0 people0%', 'Still have none0%'])
  expect(parts(container)).toEqual(['part served'])
})

test('one person is a person', () => {
  render(<AccessBar before={77.35} after={77.36} gain={1} />)
  expect(rows()[1]).toBe('Gain access with this plan1 person0.01%')
})
