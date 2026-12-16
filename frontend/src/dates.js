import { WEEK } from './form.js'

// dates come from the api as text like 2027-01-11, which javascript reads as
// midnight in utc. in new york that's still the day before, so always use utc
const FORMAT = new Intl.DateTimeFormat('en-US', {
  weekday: 'short', day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC',
})

// like Mon 11 Jan 2027. made from its parts, to have them in this order
export function formatDate(text) {
  const parts = Object.fromEntries(
    FORMAT.formatToParts(new Date(text)).map(({ type, value }) => [type, value]))
  return `${parts.weekday} ${parts.day} ${parts.month} ${parts.year}`
}

const DAY = 24 * 60 * 60 * 1000 // in ms
// how long a campaign can be, MAX_DAYS_APART in campaigns/query.py
const MAX_DAYS_APART = 366

// the weekday of every date from first to last, like ['Mon', 'Tue'], or null if
// one is blank or the backend would refuse them
export function weekdays(first, last) {
  const start = Date.parse(first)
  const apart = (Date.parse(last) - start) / DAY
  if (!(apart >= 0 && apart <= MAX_DAYS_APART)) {
    return null
  }
  // javascript's weeks start on sunday
  return Array.from({ length: apart + 1 }, (_, n) => WEEK[(new Date(start + n * DAY).getUTCDay() + 6) % 7])
}
