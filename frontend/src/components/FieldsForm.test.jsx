import { act, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test, vi } from 'vitest'
import { FORM_KEY, UNITS_KEY } from '../api/client.js'
import formAnswer from '../testdata/form.json'
import unitsAnswer from '../testdata/units.json'
import { CENTER, CUSTOM, HOURS, PLACE, POINT, START, WEEK, YES_NO } from '../form.js'
import { withUnits } from '../units.js'
import { noProblems } from '../testdata/axe.js'
import FieldsForm, {
  CANCEL_BUTTON, END_MSG, FROM, LATITUDE, LONGITUDE, NOT_LISTED_MSG, NOT_LOADED_MSG, NO_DAY_MSG, NO_TICK_MSG,
  PLACE_LABEL, SENDING_MSG, TO, WAY, WORKDAYS_BUTTON,
} from './FieldsForm.jsx'

const UNITS = unitsAnswer[UNITS_KEY]
const FIELDS = withUnits(formAnswer[FORM_KEY], UNITS)
const UNIT_LABELS = FIELDS.find((field) => field.multiple).choices
const SUBMIT = 'Send'
const REASON = 'radius_km must be a number above 0, up to 20037.'
// a value for each of the form's fields
const TYPED = {
  name: 'Flu clinics', county_fips: '36107', available_doses: 1000, unit_ids: [UNITS[0].id, UNITS[2].id],
  first_day: '2027-01-11', last_day: '2027-01-12', radius_km: 2.5,
}

// the box of the field with this name
function box(name) {
  return screen.getByLabelText(FIELDS.find((field) => field.fld_nm === name).question)
}

// the ids of the ticked mobile units
function ticked() {
  return Object.keys(UNIT_LABELS).filter((id) => screen.getByLabelText(UNIT_LABELS[id]).checked)
}

// what a field shows
function shown(name) {
  return name === 'unit_ids' ? ticked() : box(name).value
}

async function tick(user, ids) {
  for (const [id, label] of Object.entries(UNIT_LABELS)) {
    if (ticked().includes(id) !== ids.includes(id)) {
      await user.click(screen.getByLabelText(label))
    }
  }
}

async function fill(user, values) {
  for (const [name, value] of Object.entries(values)) {
    if (name === 'unit_ids') {
      await tick(user, value)
    } else if (box(name).tagName === 'SELECT') {
      await user.selectOptions(box(name), value)
    } else {
      await user.clear(box(name))
      if (value !== '') {
        await user.type(box(name), String(value))
      }
    }
  }
}

function submit(user) {
  return user.click(screen.getByRole('button', { name: SUBMIT }))
}

function renderForm(props) {
  const onSubmit = vi.fn().mockResolvedValue()
  render(<FieldsForm fields={FIELDS} submitLabel={SUBMIT} onSubmit={onSubmit} {...props} />)
  return { onSubmit, user: userEvent.setup() }
}

test('has a box for every field, with its default or first choice', () => {
  renderForm()
  for (const field of FIELDS) {
    const first = field.multiple ? [] : String(field.default ?? Object.keys(field.choices ?? { '': '' })[0])
    expect(shown(field.fld_nm)).toEqual(first)
  }
  // with a calendar to pick from
  expect(box('first_day').type).toBe('date')
})

test('starts with the given values', () => {
  renderForm({ values: TYPED })
  for (const [name, value] of Object.entries(TYPED)) {
    expect(shown(name)).toEqual(Array.isArray(value) ? value : String(value))
  }
})

test('shows a value that is not one of the choices as it is', async () => {
  const { onSubmit, user } = renderForm({ values: { ...TYPED, county_fips: '99999' } })
  expect(box('county_fips').selectedOptions[0].text).toBe('99999')
  // and the real choices stay as they are
  expect([...box('county_fips').options].map(({ text }) => text).sort()).toEqual(
    ['99999', ...Object.values(FIELDS.find((field) => field.fld_nm === 'county_fips').choices)].sort())
  await submit(user)
  expect(onSubmit).toHaveBeenCalledWith({ ...TYPED, county_fips: '99999' }, {})
})

test('passes what was typed, with numbers as numbers', async () => {
  const { onSubmit, user } = renderForm()
  await fill(user, TYPED)
  await submit(user)
  expect(onSubmit.mock.calls).toEqual([[TYPED, TYPED]])
})

// the backend refuses these, or would take an empty box as 0
test.each([
  ['name', ''],
  ['radius_km', ''],
  ['first_day', ''],
  ['last_day', ''],
  ...FIELDS.filter((field) => field.typecast === 'int').flatMap(({ fld_nm: name }) => [
    [name, ''], [name, '2.5'], [name, '-1'], [name, '0'],
  ]),
])('does not send %s as "%s"', async (name, value) => {
  const { onSubmit, user } = renderForm()
  await fill(user, { ...TYPED, [name]: value })
  await submit(user)
  expect(onSubmit).not.toHaveBeenCalled()
})

test('asks for at least one tick', async () => {
  const { onSubmit, user } = renderForm()
  await fill(user, { ...TYPED, unit_ids: [] })
  await submit(user)
  expect(onSubmit).not.toHaveBeenCalled()
  expect(screen.getByLabelText(UNIT_LABELS[UNITS[0].id]).validationMessage).toBe(NO_TICK_MSG)
})

test('a tick for something that left the list does not count', async () => {
  const { onSubmit, user } = renderForm({ values: { ...TYPED, unit_ids: ['gone'] } })
  await submit(user)
  expect(onSubmit).not.toHaveBeenCalled()
  await tick(user, [UNITS[0].id])
  await submit(user)
  expect(onSubmit.mock.lastCall[0].unit_ids).toEqual([UNITS[0].id])
})

test('can show something about what is typed so far', async () => {
  const { user } = renderForm({ hints: ({ name }) => <p>{`Hello ${name}`}</p> })
  await user.type(box('name'), 'you')
  expect(screen.getByText('Hello you')).toBeTruthy()
})

test('starts again after sending', async () => {
  const { user } = renderForm({ values: { county_fips: TYPED.county_fips } })
  await fill(user, { ...TYPED, county_fips: '36007' })
  await submit(user)
  expect(box('name').value).toBe('')
  expect(box('county_fips').value).toBe(TYPED.county_fips)
})

test('shows why it was refused, and keeps what was typed', async () => {
  const { onSubmit, user } = renderForm()
  onSubmit.mockRejectedValueOnce(new Error(REASON))
  await fill(user, TYPED)
  await submit(user)
  expect(screen.getByText(REASON)).toBeTruthy()
  for (const [name, value] of Object.entries(TYPED)) {
    expect(shown(name)).toEqual(Array.isArray(value) ? value : String(value))
  }
  // the reason goes away once it works
  await submit(user)
  expect(onSubmit).toHaveBeenCalledTimes(2)
  expect(screen.queryByText(REASON)).toBeNull()
})

test('nothing can be typed or sent until the answer comes', async () => {
  const { onSubmit, user } = renderForm()
  let answer
  onSubmit.mockReturnValueOnce(new Promise((resolve) => { answer = resolve }))
  await fill(user, TYPED)
  await submit(user)
  await submit(user)
  await user.type(box('name'), ' again')
  expect(box('name').value).toBe(TYPED.name)
  expect(onSubmit).toHaveBeenCalledTimes(1)
  await act(async () => answer())
  await user.type(box('name'), 'Next')
  expect(box('name').value).toBe('Next')
})

test('has a cancel button only if it can be cancelled', async () => {
  const onCancel = vi.fn()
  const { onSubmit, user } = renderForm({ onCancel })
  await user.click(screen.getByRole('button', { name: CANCEL_BUTTON }))
  expect(onCancel).toHaveBeenCalledTimes(1)
  expect(onSubmit).not.toHaveBeenCalled()
})

test('has no cancel button otherwise', () => {
  renderForm()
  expect(screen.queryByRole('button', { name: CANCEL_BUTTON })).toBeNull()
})

test('the ticked ones are sent in the order of the list, so ticking again changes nothing', async () => {
  const { onSubmit, user } = renderForm({ values: TYPED })
  const first = screen.getByLabelText(UNIT_LABELS[UNITS[0].id])
  await user.click(first)
  expect(first.checked).toBe(false)
  await user.click(first)
  await submit(user)
  expect(onSubmit).toHaveBeenLastCalledWith(TYPED, {})
  await user.click(screen.getByLabelText(UNIT_LABELS[UNITS[1].id]))
  await submit(user)
  expect(onSubmit.mock.lastCall[1]).toEqual({ unit_ids: UNITS.map(({ id }) => id) })
})

// the fields that only the forms here have
const SITE_FIELDS = [
  { fld_nm: 'address', question: 'Address', optional: true },
  { fld_nm: 'active', question: 'Open', input_type: YES_NO, default: true },
  { fld_nm: 'location', question: 'Location', input_type: POINT },
  { fld_nm: 'availability', question: 'Hours', input_type: HOURS, optional: true },
]
const SITE = {
  address: '1 Main St',
  active: false,
  location: { type: 'Point', coordinates: [-75.90686241721995, 42.10024665691771] },
  availability: { days: ['Mon', 'Sat'], start: '09:00', end: '17:00' },
}

function typeIn(label, value) {
  fireEvent.change(screen.getByLabelText(label), { target: { value } })
}

test('a place has its longitude first, and hours their days in order', async () => {
  const { onSubmit, user } = renderForm({ fields: SITE_FIELDS })
  await user.type(screen.getByLabelText('Address'), SITE.address)
  await user.click(screen.getByLabelText('Open'))
  typeIn(LATITUDE, SITE.location.coordinates[1])
  typeIn(LONGITUDE, SITE.location.coordinates[0])
  // ticked in another order, and one by mistake
  for (const day of ['Sat', 'Wed', 'Mon', 'Wed']) {
    await user.click(screen.getByLabelText(day))
  }
  typeIn(FROM, SITE.availability.start)
  typeIn(TO, SITE.availability.end)
  await submit(user)
  expect(onSubmit).toHaveBeenCalledWith(SITE, SITE)
})

test('starts with a given place and hours, and nothing has changed', async () => {
  const { onSubmit, user } = renderForm({ fields: SITE_FIELDS, values: SITE })
  expect(screen.getByLabelText(LATITUDE).value).toBe(String(SITE.location.coordinates[1]))
  expect(screen.getByLabelText(LONGITUDE).value).toBe(String(SITE.location.coordinates[0]))
  expect(WEEK.filter((day) => screen.getByLabelText(day).checked)).toEqual(SITE.availability.days)
  await submit(user)
  expect(onSubmit).toHaveBeenCalledWith(SITE, {})
})

test('gives only what changed, and null for hours that were cleared', async () => {
  const { onSubmit, user } = renderForm({ fields: SITE_FIELDS, values: SITE })
  for (const day of SITE.availability.days) {
    await user.click(screen.getByLabelText(day))
  }
  typeIn(FROM, '')
  typeIn(TO, '')
  await submit(user)
  expect(onSubmit).toHaveBeenCalledWith({ ...SITE, availability: null }, { availability: null })
})

test('optional fields can be blank', async () => {
  const { onSubmit, user } = renderForm({ fields: SITE_FIELDS })
  typeIn(LATITUDE, 42)
  typeIn(LONGITUDE, -75)
  await submit(user)
  expect(onSubmit.mock.calls[0][0]).toEqual({
    address: '', active: true, location: { type: 'Point', coordinates: [-75, 42] }, availability: null })
})

// where a mobile unit starts, with two of the county's places
const BASE = {
  fld_nm: 'base_location', question: 'Base', input_type: START,
  center: { type: 'Point', coordinates: [-75.936264, 42.120758] },
  places: new Map([
    ['Binghamton City Hall, 38 Hawley Street', { type: 'Point', coordinates: [-75.912, 42.096] }],
    ['Whitney Point Library', { type: 'Point', coordinates: [-75.97, 42.329] }],
  ]),
}
const [CITY_HALL] = BASE.places.keys()

const pickWay = (user, way) => user.selectOptions(screen.getByLabelText(WAY), way)

test('a unit starts from the center of the county, unless another place is picked', async () => {
  const { onSubmit, user } = renderForm({ fields: [BASE] })
  expect(screen.getByLabelText(WAY).value).toBe(CENTER)
  expect(screen.queryByLabelText(LATITUDE)).toBeNull()
  await submit(user)
  expect(onSubmit.mock.lastCall[0]).toEqual({ base_location: BASE.center })
  await pickWay(user, PLACE)
  await user.type(screen.getByLabelText(PLACE_LABEL), CITY_HALL)
  await submit(user)
  expect(onSubmit.mock.lastCall[0]).toEqual({ base_location: BASE.places.get(CITY_HALL) })
  await pickWay(user, CUSTOM)
  typeIn(LATITUDE, 42.5)
  typeIn(LONGITUDE, -75.5)
  await submit(user)
  expect(onSubmit.mock.lastCall[0]).toEqual({ base_location: { type: 'Point', coordinates: [-75.5, 42.5] } })
})

test('suggests the places, and only takes one of them', async () => {
  const { onSubmit, user } = renderForm({ fields: [BASE] })
  await pickWay(user, PLACE)
  const place = screen.getByLabelText(PLACE_LABEL)
  const list = document.getElementById(place.getAttribute('list'))
  expect([...list.children].map(({ value }) => value)).toEqual([...BASE.places.keys()])
  for (const text of ['', 'Binghamton City Hall']) {
    typeIn(PLACE_LABEL, text)
    await submit(user)
    expect(place.validationMessage).toBe(NOT_LISTED_MSG)
  }
  expect(onSubmit).not.toHaveBeenCalled()
})

test('a given start stays where it is until another is picked', async () => {
  const values = { base_location: { type: 'Point', coordinates: [-75.5, 42.5] } }
  const { onSubmit, user } = renderForm({ fields: [BASE], values })
  expect(screen.getByLabelText(WAY).value).toBe(CUSTOM)
  expect(screen.getByLabelText(LATITUDE).value).toBe('42.5')
  await submit(user)
  expect(onSubmit).toHaveBeenLastCalledWith(values, {})
  await pickWay(user, CENTER)
  await submit(user)
  expect(onSubmit.mock.lastCall[1]).toEqual({ base_location: BASE.center })
})

test('custom works even without the center and the places', async () => {
  const { onSubmit, user } = renderForm({ fields: [{ ...BASE, center: undefined, places: null }] })
  await submit(user)
  expect(screen.getByLabelText(WAY).validationMessage).toBe(NOT_LOADED_MSG)
  await pickWay(user, PLACE)
  await user.type(screen.getByLabelText(PLACE_LABEL), CITY_HALL)
  await submit(user)
  expect(screen.getByLabelText(PLACE_LABEL).validationMessage).toBe(NOT_LOADED_MSG)
  expect(onSubmit).not.toHaveBeenCalled()
  await pickWay(user, CUSTOM)
  typeIn(LATITUDE, 42)
  typeIn(LONGITUDE, -75)
  await submit(user)
  expect(onSubmit).toHaveBeenCalledTimes(1)
})

test.each([
  ['no place', () => {}],
  ['a latitude over 90', () => { typeIn(LATITUDE, 91); typeIn(LONGITUDE, -75) }],
  ['a longitude under -180', () => { typeIn(LATITUDE, 42); typeIn(LONGITUDE, -181) }],
  ['hours without an end', () => { typeIn(LATITUDE, 42); typeIn(LONGITUDE, -75); typeIn(FROM, '09:00') }],
  ['hours that end before they start', () => {
    typeIn(LATITUDE, 42)
    typeIn(LONGITUDE, -75)
    fireEvent.click(screen.getByLabelText('Mon'))
    typeIn(FROM, '17:00')
    typeIn(TO, '09:00')
  }],
  ['days without hours', () => {
    typeIn(LATITUDE, 42)
    typeIn(LONGITUDE, -75)
    fireEvent.click(screen.getByLabelText('Mon'))
  }],
])('does not send %s', async (_, fillIn) => {
  const { onSubmit, user } = renderForm({ fields: SITE_FIELDS })
  fillIn()
  await submit(user)
  expect(onSubmit).not.toHaveBeenCalled()
})

test('hours need a day, and say so', async () => {
  const { onSubmit, user } = renderForm({ fields: [SITE_FIELDS.at(-1)] })
  typeIn(FROM, '09:00')
  typeIn(TO, '17:00')
  await submit(user)
  expect(onSubmit).not.toHaveBeenCalled()
  expect(screen.getByLabelText('Mon').validationMessage).toBe(NO_DAY_MSG)
  await user.click(screen.getByLabelText('Tue'))
  await submit(user)
  expect(onSubmit.mock.calls[0][0].availability.days).toEqual(['Tue'])
})

test('hours that are not optional need both times', async () => {
  const fields = [{ ...SITE_FIELDS.at(-1), optional: false }]
  const { onSubmit, user } = renderForm({ fields })
  const group = within(screen.getByRole('group', { name: 'Hours' }))
  expect(group.getAllByRole('checkbox')).toHaveLength(WEEK.length)
  await submit(user)
  expect(onSubmit).not.toHaveBeenCalled()
})

// what is said next to a box, and whether the box says it's wrong
function said(box) {
  const ids = box.getAttribute('aria-describedby')?.split(' ') ?? []
  return { invalid: box.getAttribute('aria-invalid'), notes: ids.map((id) => document.getElementById(id).textContent) }
}

test('says next to each box what is wrong, in words, and puts the focus on the first one', async () => {
  const { onSubmit, user } = renderForm()
  await submit(user)
  expect(onSubmit).not.toHaveBeenCalled()
  // the questions of form.json
  expect(said(box('name'))).toEqual({ invalid: 'true', notes: ['Fill in name.'] })
  expect(said(box('available_doses'))).toEqual({ invalid: 'true', notes: ['Fill in available doses.'] })
  expect(said(box('first_day'))).toEqual({ invalid: 'true', notes: ['Fill in first day.'] })
  expect(said(box('last_day'))).toEqual({ invalid: 'true', notes: ['Fill in last day.'] })
  expect(said(screen.getByLabelText(UNIT_LABELS[UNITS[0].id]))).toEqual({ invalid: 'true', notes: [NO_TICK_MSG] })
  // these two have a value from the start
  expect(said(box('county_fips'))).toEqual({ invalid: null, notes: [] })
  expect(said(box('radius_km'))).toEqual({ invalid: null, notes: [] })
  expect(document.activeElement).toBe(box('name'))
})

test('the unit in brackets is left out of what is missing', async () => {
  const { user } = renderForm()
  await fill(user, { ...TYPED, radius_km: '' })
  await submit(user)
  // Radius (km) in form.json
  expect(said(box('radius_km')).notes).toEqual(['Fill in radius.'])
})

test('the browser shows nothing of its own about a wrong box', async () => {
  const { user } = renderForm()
  const shown = []
  // the form hears it first, so the box sees whether the form stopped the browser's own bubble
  box('name').addEventListener('invalid', (event) => shown.push(!event.defaultPrevented))
  await submit(user)
  expect(shown).toEqual([false])
})

test.each([
  ['0', 'At least 1.'],
  ['-1', 'At least 1.'],
  ['2.5', 'A whole number, please.'],
])('says why %s is not a number of doses', async (value, words) => {
  const { onSubmit, user } = renderForm()
  await fill(user, { ...TYPED, available_doses: value })
  await submit(user)
  expect(onSubmit).not.toHaveBeenCalled()
  expect(said(box('available_doses')).notes).toEqual([words])
  expect(document.activeElement).toBe(box('available_doses'))
})

test('what is wrong goes away once its box changes, and a new try says it anew', async () => {
  const { onSubmit, user } = renderForm()
  await fill(user, { ...TYPED, name: '', available_doses: '0' })
  await submit(user)
  expect(said(box('name')).notes).toEqual(['Fill in name.'])
  await user.type(box('name'), 'Flu clinics')
  expect(said(box('name'))).toEqual({ invalid: null, notes: [] })
  // the other one still says it, until it's tried again
  expect(said(box('available_doses')).notes).toEqual(['At least 1.'])
  await submit(user)
  expect(said(box('available_doses')).notes).toEqual(['At least 1.'])
  expect(document.activeElement).toBe(box('available_doses'))
  await fill(user, { available_doses: '1000' })
  await submit(user)
  expect(onSubmit).toHaveBeenCalledTimes(1)
  expect(screen.queryByText('At least 1.')).toBeNull()
})

test('a place says which of its boxes is wrong', async () => {
  const { onSubmit, user } = renderForm({ fields: SITE_FIELDS })
  typeIn(LATITUDE, 91)
  await submit(user)
  expect(onSubmit).not.toHaveBeenCalled()
  expect(said(screen.getByLabelText(LATITUDE)).notes).toEqual(['At most 90.'])
  typeIn(LATITUDE, 42)
  await submit(user)
  expect(said(screen.getByLabelText(LONGITUDE)).notes).toEqual(['Fill in longitude.'])
  expect(document.activeElement).toBe(screen.getByLabelText(LONGITUDE))
})

test.each([['17:00', '09:00'], ['09:00', '09:00']])('hours from %s to %s end too early, and say so', async (from, to) => {
  const { onSubmit, user } = renderForm({ fields: [SITE_FIELDS.at(-1)] })
  await user.click(screen.getByLabelText('Mon'))
  typeIn(FROM, from)
  typeIn(TO, to)
  await submit(user)
  expect(onSubmit).not.toHaveBeenCalled()
  expect(said(screen.getByLabelText(TO)).notes).toEqual([END_MSG])
})

test('hours without a day say so at the days', async () => {
  const { user } = renderForm({ fields: [SITE_FIELDS.at(-1)] })
  typeIn(FROM, '09:00')
  typeIn(TO, '17:00')
  await submit(user)
  expect(said(screen.getByLabelText('Mon')).notes).toEqual([NO_DAY_MSG])
})

test('mon to fri ticks those five days and unticks the others', async () => {
  const { onSubmit, user } = renderForm({ fields: [SITE_FIELDS.at(-1)], values: { availability: SITE.availability } })
  await user.click(screen.getByRole('button', { name: WORKDAYS_BUTTON }))
  expect(WEEK.filter((day) => screen.getByLabelText(day).checked)).toEqual(['Mon', 'Tue', 'Wed', 'Thu', 'Fri'])
  await submit(user)
  expect(onSubmit.mock.lastCall[1]).toEqual({ availability: { ...SITE.availability, days: ['Mon', 'Tue', 'Wed', 'Thu', 'Fri'] } })
})

test('a date is also said in words below its box', async () => {
  const { user } = renderForm()
  await fill(user, { first_day: '2027-01-11' })
  expect(box('first_day').nextElementSibling.textContent).toBe('Mon, Jan 11, 2027')
})

test('while it sends, it says so and keeps the name of its button, and after a refusal the focus is on the button', async () => {
  const { onSubmit, user } = renderForm()
  let refuse
  onSubmit.mockReturnValueOnce(new Promise((_, no) => { refuse = no }))
  await fill(user, TYPED)
  await submit(user)
  expect(screen.getByText(SENDING_MSG)).toBeTruthy()
  expect(screen.getByRole('button', { name: SUBMIT }).matches(':disabled')).toBe(true)
  await act(async () => refuse(new Error(REASON)))
  expect(screen.queryByText(SENDING_MSG)).toBeNull()
  expect(screen.getByRole('alert').textContent).toBe(REASON)
  await waitFor(() => expect(document.activeElement).toBe(screen.getByRole('button', { name: SUBMIT })))
})

test('after it was sent, the focus is on the first box again', async () => {
  const { onSubmit, user } = renderForm()
  await fill(user, TYPED)
  await submit(user)
  expect(onSubmit).toHaveBeenCalledTimes(1)
  await waitFor(() => expect(document.activeElement).toBe(box('name')))
})

test('axe finds nothing wrong with any kind of box, also when it is wrong', async () => {
  const { user } = renderForm({ fields: [...FIELDS, ...SITE_FIELDS, BASE] })
  await pickWay(user, CUSTOM)
  await submit(user)
  expect(await noProblems(document.body)).toEqual([])
})

test('a check of its own can say what is wrong with several fields at once', async () => {
  const TOO_FEW = 'Fewer doses than units.'
  const BEFORE = 'The last day is before the first day.'
  const check = ({ available_doses: doses, first_day: first, last_day: last }) => ({
    ...(Number(doses) < 3 && { available_doses: TOO_FEW }), ...(last < first && { last_day: BEFORE }) })
  const { onSubmit, user } = renderForm({ check })
  await fill(user, { ...TYPED, available_doses: 2, first_day: '2027-01-12', last_day: '2027-01-11' })
  await submit(user)
  expect(onSubmit).not.toHaveBeenCalled()
  expect(said(box('available_doses')).notes).toEqual([TOO_FEW])
  expect(said(box('last_day')).notes).toEqual([BEFORE])
  expect(box('last_day').validationMessage).toBe(BEFORE)
  expect(document.activeElement).toBe(box('available_doses'))
  await fill(user, { available_doses: 3, last_day: '2027-01-12' })
  await submit(user)
  expect(onSubmit).toHaveBeenCalledTimes(1)
})

test('the wheel never changes a number: the box lets go of the focus first', () => {
  renderForm({ fields: [...FIELDS, ...SITE_FIELDS] })
  for (const number of [box('available_doses'), box('radius_km'), screen.getByLabelText(LATITUDE), screen.getByLabelText(LONGITUDE)]) {
    number.focus()
    fireEvent.wheel(number, { deltaY: 100 })
    expect(document.activeElement).not.toBe(number)
  }
})

test('the focus stays where the person put it while the form was sending', async () => {
  const { onSubmit, user } = renderForm()
  let answer
  onSubmit.mockReturnValueOnce(new Promise((resolve) => { answer = resolve }))
  const elsewhere = document.body.appendChild(document.createElement('button'))
  await fill(user, TYPED)
  await submit(user)
  elsewhere.focus()
  await act(async () => answer())
  expect(document.activeElement).toBe(elsewhere)
  elsewhere.remove()
})
