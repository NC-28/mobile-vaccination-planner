import { expect, test } from 'vitest'
import { formatDate, weekdays } from './dates.js'

test('the tests run west of utc, where a date can be read as the day before', () => {
  expect(new Date('2027-01-11').getDate()).toBe(10)
})

// the days next to a new year, a leap day and both clock changes
test.each([
  ['2027-01-11', 'Mon, Jan 11, 2027'],
  ['2026-12-31', 'Thu, Dec 31, 2026'],
  ['2027-01-01', 'Fri, Jan 1, 2027'],
  ['2028-02-29', 'Tue, Feb 29, 2028'],
  ['2027-03-14', 'Sun, Mar 14, 2027'],
  ['2027-09-06', 'Mon, Sep 6, 2027'],
  ['2027-11-07', 'Sun, Nov 7, 2027'],
])('shows %s as %s', (text, shown) => {
  expect(formatDate(text)).toBe(shown)
})

// over the new year, a leap day and both clock changes, when a day in new york
// has 23 or 25 hours
test.each([
  ['2027-01-11', '2027-01-11'], ['2026-12-28', '2027-01-10'], ['2028-02-25', '2028-03-03'],
  ['2027-03-10', '2027-03-17'], ['2027-11-01', '2027-11-30'],
])('has every weekday from %s to %s', (first, last) => {
  const days = weekdays(first, last)
  // counted on the calendar, at noon so no clock change matters
  const day = new Date(`${first}T12:00`)
  for (const weekday of days) {
    expect(weekday).toBe(day.toString().slice(0, 3))
    day.setDate(day.getDate() + 1)
  }
  day.setDate(day.getDate() - 1)
  expect(day.toString()).toBe(new Date(`${last}T12:00`).toString())
})

// the backend refuses these too, and a year is the most it takes
test.each([['', '2027-01-11'], ['2027-01-11', ''], ['2027-01-12', '2027-01-11'], ['2027-01-11', '2028-01-13']])(
  'has none from "%s" to "%s"', (first, last) => {
    expect(weekdays(first, last)).toBeNull()
    expect(weekdays('2027-01-11', '2028-01-12')).toHaveLength(367)
  })
