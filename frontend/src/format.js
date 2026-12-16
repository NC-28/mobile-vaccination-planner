export const ANY_TIME = 'Any time'

// numbers with commas, like 9,800
export function formatCount(n) {
  return n.toLocaleString('en-US')
}

export function formatPercent(n) {
  return `${n}%`
}

// opening hours, like Mon, Tue 09:00–17:00
// a place without any is always open
export function formatHours(hours) {
  return hours ? `${hours.days.join(', ')} ${hours.start}–${hours.end}` : ANY_TIME
}

// a distance, like 29.8 km
export function formatKm(km) {
  return `${km.toLocaleString('en-US', { maximumFractionDigits: 1 })} km`
}
