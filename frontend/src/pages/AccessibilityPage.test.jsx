import { render, screen } from '@testing-library/react'
import { expect, test } from 'vitest'
import { noProblems } from '../testdata/axe.js'
import AccessibilityPage from './AccessibilityPage.jsx'

test('says how it was checked, and what does not work yet', async () => {
  const { container } = render(<AccessibilityPage />)
  expect(document.title).toBe('Accessibility | Mobile Vaccination Planner')
  expect(container.textContent).toContain('The goal is level AA of WCAG 2.2. The app was checked in December 2026 with automatic tests')
  expect(screen.getAllByRole('heading', { level: 2 }).map((heading) => heading.textContent)).toEqual([
    'Without a mouse', "What doesn't work yet", 'Reporting a problem'])
  expect(screen.getAllByRole('listitem')).toHaveLength(4)
  expect(await noProblems(container)).toEqual([])
})
