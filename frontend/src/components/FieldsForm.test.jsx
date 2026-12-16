import { act, fireEvent, render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test, vi } from 'vitest'
import { FORM_KEY } from '../api/client.js'
import formAnswer from '../testdata/form.json'
import { HOURS, POINT, WEEK, YES_NO } from '../form.js'
import FieldsForm, {
  CANCEL_BUTTON, FROM, LATITUDE, LONGITUDE, NO_DAY_MSG, TO,
} from './FieldsForm.jsx'

const FIELDS = formAnswer[FORM_KEY]
const SUBMIT = 'Send'
const REASON = 'radius_km must be a number above 0, up to 20037.'
// a value for each of the form's fields
const TYPED = {
  name: 'Flu clinics', county_fips: '36107', available_doses: 1000, mobile_units: 3,
  max_sites: 5, radius_km: 2.5, objective: 'max_coverage',
}

// the box of the field with this name
function box(name) {
  return screen.getByLabelText(FIELDS.find((field) => field.fld_nm === name).question)
}

async function fill(user, values) {
  for (const [name, value] of Object.entries(values)) {
    if (box(name).tagName === 'SELECT') {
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
    const first = Object.keys(field.choices ?? { '': '' })[0]
    expect(box(field.fld_nm).value).toBe(String(field.default ?? first))
  }
})

test('starts with the given values', () => {
  renderForm({ values: TYPED })
  for (const [name, value] of Object.entries(TYPED)) {
    expect(box(name).value).toBe(String(value))
  }
})

test('shows a value that is not one of the choices as it is', async () => {
  const { onSubmit, user } = renderForm({ values: { ...TYPED, county_fips: '99999' } })
  expect(box('county_fips').selectedOptions[0].text).toBe('99999')
  // and the real choices stay as they are
  expect([...box('objective').options].map(({ text }) => text)).toEqual(
    Object.values(FIELDS.find((field) => field.fld_nm === 'objective').choices))
  await submit(user)
  expect(onSubmit).toHaveBeenCalledWith({ ...TYPED, county_fips: '99999' }, {})
})

test('passes what was typed, with numbers as numbers', async () => {
  const { onSubmit, user } = renderForm()
  await fill(user, TYPED)
  await submit(user)
  const { objective: _, ...changed } = TYPED
  expect(onSubmit.mock.calls).toEqual([[TYPED, changed]])
})

// the backend refuses these, or would take an empty box as 0
test.each([
  ['name', ''],
  ['radius_km', ''],
  ...FIELDS.filter((field) => field.typecast === 'int').flatMap(({ fld_nm: name }) => [
    [name, ''], [name, '2.5'], [name, '-1'],
  ]),
])('does not send %s as "%s"', async (name, value) => {
  const { onSubmit, user } = renderForm()
  await fill(user, { ...TYPED, [name]: value })
  await submit(user)
  expect(onSubmit).not.toHaveBeenCalled()
})

test('0 is allowed', async () => {
  const { onSubmit, user } = renderForm()
  const zeros = { available_doses: 0, mobile_units: 0, max_sites: 0 }
  await fill(user, { ...TYPED, ...zeros })
  await submit(user)
  expect(onSubmit.mock.calls[0][0]).toEqual({ ...TYPED, ...zeros })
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
    expect(box(name).value).toBe(String(value))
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
