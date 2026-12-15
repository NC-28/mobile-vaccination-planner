import { act, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test, vi } from 'vitest'
import { FORM_KEY } from '../api/client.js'
import formAnswer from '../testdata/form.json'
import FieldsForm, { CANCEL_BUTTON } from './FieldsForm.jsx'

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
  expect(onSubmit).toHaveBeenCalledWith({ ...TYPED, county_fips: '99999' })
})

test('passes what was typed, with numbers as numbers', async () => {
  const { onSubmit, user } = renderForm()
  await fill(user, TYPED)
  await submit(user)
  expect(onSubmit.mock.calls).toEqual([[TYPED]])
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
  expect(onSubmit).toHaveBeenCalledWith({ ...TYPED, ...zeros })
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
