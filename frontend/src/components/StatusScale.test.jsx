import { render } from '@testing-library/react'
import { expect, test } from 'vitest'
import { noProblems } from '../testdata/axe.js'
import StatusScale from './StatusScale.jsx'

// the statuses of testdata/campaigns.json, and how many px of the 64 px line are thick: a quarter for each step
test.each([['Draft', '16'], ['Optimized', '32'], ['Approved', '48'], ['Deployed', '64'], ['Archived', null]])(
  '%s says its word, and the line is thick for %s px',
  async (status, thick) => {
    const { container } = render(<StatusScale status={status} />)
    expect(container.textContent).toBe(status)
    // the line only says it again
    expect(container.querySelector('svg').getAttribute('aria-hidden')).toBe('true')
    expect(container.querySelector('svg').getAttribute('width')).toBe('64')
    expect(container.querySelector('rect')?.getAttribute('width') ?? null).toBe(thick)
    expect(await noProblems(container)).toEqual([])
  },
)
