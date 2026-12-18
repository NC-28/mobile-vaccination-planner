// a form is a list of fields, described as GET /campaigns/form does:
// fld_nm (the field's name), question (its label), and maybe input_type,
// typecast, low_value, choices (value -> label), multiple (takes any number of
// the choices), default, optional and hint (a sentence about it). a text box can also have
// a min_length, spellcheck, and autocomplete, which tells the browser what it can fill in
// a whole number needs a low_value: without one, the browser accepts fractions

// what input_type and typecast can be, as in examples/form_filler.py
export const NUMERIC = 'numeric'
export const INT = 'int'
export const DATE = 'date'
// and some that only the forms here have: a password, a box to tick, a place,
// where a mobile unit starts, and the days and times something is open
export const PASSWORD = 'password'
export const YES_NO = 'yes_no'
export const POINT = 'point'
export const START = 'start'
export const HOURS = 'hours'

// the days of opening hours, WEEK in data/checks.py
export const WEEK = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']

// the ways to say where a unit starts
export const CENTER = 'center'
export const PLACE = 'place'
export const CUSTOM = 'custom'

export function noHours({ days, start, end }) {
  return days.length === 0 && !start && !end
}

// what the form starts with for a field: from the given value, if there's one,
// its default or its first choice
export function toTyped(field, value) {
  if (field.multiple) {
    return value ?? []
  }
  if (field.input_type === POINT || field.input_type === START) {
    // geojson has the longitude first
    const [lon, lat] = value?.coordinates ?? ['', '']
    // a given start is kept as it is, unless the person picks another
    return field.input_type === POINT ? { lat, lon } : { way: value ? CUSTOM : CENTER, place: '', lat, lon }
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
  if (field.multiple) {
    // in the order of the list, whatever order they were ticked in
    return Object.keys(field.choices).filter((choice) => typed.includes(choice))
  }
  if (field.input_type === START && typed.way !== CUSTOM) {
    // undefined if it isn't known, and then the form isn't sent
    return typed.way === CENTER ? field.center : field.places?.get(typed.place)
  }
  if (field.input_type === POINT || field.input_type === START) {
    return { type: 'Point', coordinates: [Number(typed.lon), Number(typed.lat)] }
  }
  if (field.input_type === HOURS) {
    // the days in the order of the week, whatever order they were ticked in
    const days = WEEK.filter((day) => typed.days.includes(day))
    return noHours(typed) ? null : { days, start: typed.start, end: typed.end }
  }
  return typed
}
