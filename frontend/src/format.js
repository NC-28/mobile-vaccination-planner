import { formatDate } from './dates.js'
import { DATE, NUMERIC, WEEK } from './form.js'

export const ANY_TIME = 'Any time'

// numbers with commas, like 9,800
export function formatCount(n) {
  return n.toLocaleString('en-US')
}

export function formatPercent(n) {
  return `${n}%`
}

// a campaign's setting in a table. field describes it, as in form.js
export function formatSetting(field, value) {
  // a campaign from before it had this one
  if (value === undefined) {
    return ''
  }
  if (field.multiple) {
    return value.length
  }
  if (field.input_type === DATE) {
    return formatDate(value)
  }
  if (field.input_type === NUMERIC) {
    return formatCount(value)
  }
  return field.choices?.[value] ?? value
}

// three or more days in a row become Mon to Fri
export function formatDays(days) {
  const sorted = WEEK.filter((day) => days.includes(day))
  const first = WEEK.indexOf(sorted[0])
  const inARow = sorted.every((day, i) => day === WEEK[first + i])
  return sorted.length > 2 && inARow ? `${sorted[0]} to ${sorted.at(-1)}` : sorted.join(', ')
}

// 17:00 as 5:00 PM, like the box it's typed in. by hand, since Intl puts another kind of space before
// AM in some versions
export function formatTime(text) {
  const [hour, minute] = text.split(':')
  return `${hour % 12 || 12}:${minute} ${hour < 12 ? 'AM' : 'PM'}`
}

// opening hours, like Mon to Fri, 9:00 AM–5:00 PM
// a place without any is always open
export function formatHours(hours) {
  return hours ? `${formatDays(hours.days)}, ${formatTime(hours.start)}–${formatTime(hours.end)}` : ANY_TIME
}

// a distance, like 29.8 km. the number keeps to its unit
export function formatKm(km) {
  return `${km.toLocaleString('en-US', { maximumFractionDigits: 1 })}\u00a0km`
}

// words that stay in capitals, short ones that aren't initials, and small ones
const KEEP = new Set('II III IV VI VII VIII NY NYC NYS NYU WNY SUNY CUNY BOCES IS USA US PO YMCA YWCA KIPP UFT STEM AIDS ABC AAA ECC'.split(' '))
const SHORT = new Set('ST DR MT FT JR SR RD SCH CTR CNTR LTD HTS BLVD PKWY HWY PLZ TPKE TPK LN SQ CT PL RTE RX BLDG FL RM TRL MKT SVCS HLTH PK VLG HLS'.split(' '))
const SMALL = new Set('OF THE AND FOR AT IN ON TO BY WITH DE LA AN'.split(' '))
const FIXED = { MACARTHUR: 'MacArthur', LAGUARDIA: 'LaGuardia' }

function formatWord(word, first) {
  const letters = word.replace(/[^A-Z]/g, '')
  if (/^\d+(ST|ND|RD|TH)\b/.test(word)) return word.toLowerCase()
  if (letters.length < 2 || /\d/.test(word) || KEEP.has(letters)) return word
  if (SMALL.has(word) && !first) return word.toLowerCase()
  // without a vowel it's initials, like CVS or LLC
  if (!/[AEIOUY]/.test(letters) && !SHORT.has(letters)) return word
  if (FIXED[letters]) return word.replace(letters, FIXED[letters])
  return word.toLowerCase().replace(/[a-z]/, (l) => l.toUpperCase())
    .replace(/^(Mc|O'|D')([a-z])/, (_, start, l) => start + l.toUpperCase())
}

// the source files have most names in capitals. any other text stays as it is
export function formatName(text) {
  if (text !== text.toUpperCase()) return text
  return text.split(/([\s\-/(&]+)/).map((part, i) => (i % 2 ? part : formatWord(part, i === 0))).join('')
}

// a distance as someone typed it, like 2.5 km. the number keeps to its unit
export function formatRadius(km) {
  return `${km.toLocaleString('en-US', { maximumFractionDigits: 20 })}\u00a0km`
}

// a tract's number is the last six digits of its id, two of them after the point: 36007012701 is 127.01
export function areaName({ id }) {
  const [whole, part] = [Number(id.slice(5, 9)), id.slice(9)]
  return `Area ${whole}${part === '00' ? '' : `.${part}`}`
}

// the town in an address like 54 MAIN ST, HARPURSVILLE, NY 13787. 246 places have none
export const townOf = (address) => address?.match(/,\s*([^,]+),\s*NY\b/i)?.[1]

// the towns of these places, each with its point, for nearTown
export function townsOf(places) {
  return places.map(({ address, location }) => ({ town: townOf(address), location })).filter(({ town }) => town)
}

// the town of the place nearest to a point, or nothing. a flat map is exact enough to find it, and a big
// county needs a million of these distances
export function nearTown({ coordinates: [lon, lat] }, towns) {
  const narrower = Math.cos(lat * Math.PI / 180)
  let best
  let least = Infinity
  for (const { town, location: { coordinates } } of towns) {
    const distance = ((coordinates[0] - lon) * narrower) ** 2 + (coordinates[1] - lat) ** 2
    if (distance < least) {
      best = town
      least = distance
    }
  }
  return best && formatName(best)
}
