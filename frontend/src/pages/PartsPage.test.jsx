import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { expect, test } from 'vitest'
import { noProblems } from '../testdata/axe.js'
import PartsPage from './PartsPage.jsx'

// axe goes through every part of the page, which takes about 20 s alone and more while the other files run too
const AXE_TIME = 60000

test('no part has a problem that axe can find', async () => {
  render(<MemoryRouter><PartsPage /></MemoryRouter>)
  const problems = []
  for (const part of screen.getAllByRole('region')) {
    problems.push(...(await noProblems(part)).map((problem) => `${part.getAttribute('aria-label')}: ${problem}`))
  }
  expect(problems).toEqual([])
}, AXE_TIME)
