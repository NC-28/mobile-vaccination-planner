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
