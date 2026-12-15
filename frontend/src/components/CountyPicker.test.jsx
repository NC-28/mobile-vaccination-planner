import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test, vi } from 'vitest'
import { FORM_KEY } from '../api/client.js'
import formAnswer from '../testdata/form.json'
import CountyPicker, { COUNTIES_ERROR, COUNTY_LABEL, LOADING_OPTION } from './CountyPicker.jsx'
import { RETRY_BUTTON } from './LoadError.jsx'

const BROOME = '36007'
const LOADED = { data: formAnswer[FORM_KEY], error: null }
const COUNTIES = LOADED.data.find((field) => field.fld_nm === 'county_fips').choices
const REASON = 'no answer'

function picker() {
  return screen.getByLabelText(COUNTY_LABEL)
}

test('lists every county by name, in order, with the picked one chosen', () => {
  render(<CountyPicker form={LOADED} county={BROOME} onPick={vi.fn()} />)
  const names = [...picker().options].map((option) => option.text)
  // by fips code, which the census gives in alphabetical order
  expect(names).toEqual(Object.keys(COUNTIES).sort().map((fips) => COUNTIES[fips]))
  expect(picker().selectedOptions[0].text).toBe(COUNTIES[BROOME])
})

test('passes the code of the picked county to onPick', async () => {
  const onPick = vi.fn()
  render(<CountyPicker form={LOADED} county={BROOME} onPick={onPick} />)
  for (const [fips, name] of Object.entries(COUNTIES).slice(0, 3)) {
    await userEvent.selectOptions(picker(), name)
    expect(onPick).toHaveBeenLastCalledWith(fips)
  }
})

test('cannot be used before the counties are loaded', () => {
  render(<CountyPicker form={{ data: null, error: null }} county={BROOME} onPick={vi.fn()} />)
  expect(picker().disabled).toBe(true)
  expect(picker().selectedOptions[0].text).toBe(LOADING_OPTION)
})

test('never names a county that is not the picked one', () => {
  const { [BROOME]: _, ...others } = COUNTIES
  const form = { data: [{ fld_nm: 'county_fips', choices: others }], error: null }
  render(<CountyPicker form={form} county={BROOME} onPick={vi.fn()} />)
  expect(picker().selectedOptions[0].text).toBe(BROOME)
  expect(picker().options).toHaveLength(Object.keys(COUNTIES).length)
})

test('cannot be used if the form has no counties', () => {
  render(<CountyPicker form={{ data: [], error: null }} county={BROOME} onPick={vi.fn()} />)
  expect(picker().disabled).toBe(true)
  expect(picker().selectedOptions[0].text).toBe(BROOME)
})

test('shows why the counties could not be loaded, and can try again', async () => {
  const reload = vi.fn()
  render(<CountyPicker form={{ data: null, error: REASON, reload }} county={BROOME} onPick={vi.fn()} />)
  expect(screen.getByText(`${COUNTIES_ERROR}: ${REASON}`)).toBeTruthy()
  await userEvent.click(screen.getByRole('button', { name: RETRY_BUTTON }))
  expect(reload).toHaveBeenCalledTimes(1)
})
