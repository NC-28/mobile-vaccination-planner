import { expect, test } from 'vitest'
import { safeNext } from './next.js'

test.each(['/', '/units', '/map?campaign=1', '/campaigns/1/results#top'])('goes on to %s', (next) => {
  expect(safeNext(next)).toBe(next)
})

// the browser would leave this site with each of the first ones
test.each([
  '//evil.example', '/\\evil.example', '/\t/evil.example', '/\n/evil.example', '/./\t/evil.example', '/.//evil.example',
  'https://evil.example', 'javascript:alert(1)', 'units', '', null,
])('goes to the first page instead of %j', (next) => {
  expect(safeNext(next)).toBe('/')
})

// safari before 17 and chrome before 120 have no URL.canParse
test('works in a browser without URL.canParse', () => {
  const { canParse } = URL
  delete URL.canParse
  try {
    expect([safeNext('/units'), safeNext('/\t/evil.example'), safeNext('//evil.example')]).toEqual(['/units', '/', '/'])
  } finally {
    URL.canParse = canParse
  }
})
