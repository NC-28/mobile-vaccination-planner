import { WEEK } from './form.js'

// dates come from the api as text like 2027-01-11, which javascript reads as
// midnight in utc. in new york that's still the day before, so always use utc
const FORMAT = new Intl.DateTimeFormat('en-US', {
  weekday: 'short', day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC',
})

// like Mon, Jan 11, 2027, as the date box shows it
export function formatDate(text) {
  return FORMAT.format(new Date(text))
}

const DAY = 24 * 60 * 60 * 1000 // in ms
// how long a campaign can be, MAX_DAYS_APART in campaigns/query.py
const MAX_DAYS_APART = 366

export const LAST_BEFORE_FIRST_MSG = 'The last day is before the first day.'
export const TOO_LONG_MSG = `The last day can be at most ${MAX_DAYS_APART} days after the first.`

// what the backend would refuse about the days of a campaign, for the check of a form: by the field
// that says it. nothing while one of them is blank
export function checkDays({ first_day: first, last_day: last }) {
  const apart = (Date.parse(last) - Date.parse(first)) / DAY
  if (apart < 0) {
    return { last_day: LAST_BEFORE_FIRST_MSG }
  }
  return apart > MAX_DAYS_APART ? { last_day: TOO_LONG_MSG } : {}
}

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
