import { render, screen } from '@testing-library/react'
import { expect, test } from 'vitest'
import { CONTENT } from './Header.jsx'
import Title from './Title.jsx'

// a page that was still loading when it was opened: the page change put the focus on <main>
function opened(children) {
  return <main id={CONTENT} tabIndex={-1}><button type="button">Elsewhere</button>{children}</main>
}

test('a title that comes after the page opened takes the focus from <main>', () => {
  const { rerender } = render(opened())
  screen.getByRole('main').focus()
  rerender(opened(<Title>How it works</Title>))
  expect(document.activeElement).toBe(screen.getByRole('heading', { level: 1, name: 'How it works' }))
  expect(document.title).toBe('How it works | Reach')
})

test('but not from anything else', () => {
  const { rerender } = render(opened())
  screen.getByRole('button').focus()
  rerender(opened(<Title>How it works</Title>))
  expect(document.activeElement).toBe(screen.getByRole('button'))
})

test('a smaller heading leaves the focus where it is', () => {
  const { rerender } = render(opened())
  screen.getByRole('main').focus()
  rerender(opened(<Title as="h3">Parts</Title>))
  expect(document.activeElement).toBe(screen.getByRole('main'))
})

test("a page whose name starts with the site's name still has the site's name after it", () => {
  render(<Title>Reach Bronx</Title>)
  expect(document.title).toBe('Reach Bronx | Reach')
})
