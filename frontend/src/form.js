// a form is a list of fields, described as GET /campaigns/form does:
// fld_nm (the field's name), question (its label), and maybe input_type,
// typecast, low_value, choices (value -> label), default and optional
// a whole number needs a low_value: without one, the browser accepts fractions

// what input_type and typecast can be, as in examples/form_filler.py
export const NUMERIC = 'numeric'
export const INT = 'int'
// and some that only the forms here have: a box to tick, a place, and the days
// and times something is open
export const YES_NO = 'yes_no'
export const POINT = 'point'
export const HOURS = 'hours'

// the days of opening hours, WEEK in data/checks.py
export const WEEK = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']

export function noHours({ days, start, end }) {
  return days.length === 0 && !start && !end
}

// what the form starts with for a field: from the given value, if there's one,
// its default or its first choice
export function toTyped(field, value) {
  if (field.input_type === POINT) {
    // geojson has the longitude first
    const [lon, lat] = value?.coordinates ?? ['', '']
    return { lat, lon }
  }
  if (field.input_type === HOURS) {
    return value ?? { days: [], start: '', end: '' }
  }
  const first = field.choices ? Object.keys(field.choices)[0] : ''
  return value ?? field.default ?? first
}

// the value to send for what was typed in a field
export function toValue(field, typed) {
  if (field.input_type === NUMERIC) {
    return Number(typed)
  }
  if (field.input_type === POINT) {
    return { type: 'Point', coordinates: [Number(typed.lon), Number(typed.lat)] }
  }
  if (field.input_type === HOURS) {
    // the days in the order of the week, whatever order they were ticked in
    const days = WEEK.filter((day) => typed.days.includes(day))
    return noHours(typed) ? null : { days, start: typed.start, end: typed.end }
  }
  return typed
}
