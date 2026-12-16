import { expect, test } from 'vitest'
import { formatDate } from './dates.js'

test('the tests run west of utc, where a date can be read as the day before', () => {
  expect(new Date('2027-01-11').getDate()).toBe(10)
})

// the days next to a new year, a leap day and both clock changes
test.each([
  ['2027-01-11', 'Mon 11 Jan 2027'],
  ['2026-12-31', 'Thu 31 Dec 2026'],
  ['2027-01-01', 'Fri 1 Jan 2027'],
  ['2028-02-29', 'Tue 29 Feb 2028'],
  ['2027-03-14', 'Sun 14 Mar 2027'],
  ['2027-09-06', 'Mon 6 Sep 2027'],
  ['2027-11-07', 'Sun 7 Nov 2027'],
])('shows %s as %s', (text, shown) => {
  expect(formatDate(text)).toBe(shown)
})
