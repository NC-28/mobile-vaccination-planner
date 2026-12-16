import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'
import { API_URL, UNITS_KEY } from '../api/client.js'
import { FROM, LATITUDE, LONGITUDE, TO } from '../components/FieldsForm.jsx'
import { EDIT_BUTTON, SAVE_BUTTON } from '../components/Records.jsx'
import { answer, fakeApi } from '../testdata/fakeApi.js'
import unitsAnswer from '../testdata/units.json'
import UnitsPage, { NOT_READY, READY, TEXTS } from './UnitsPage.jsx'

const UNITS = unitsAnswer[UNITS_KEY].map((unit, i) => ({ ...unit, active: i !== 1 }))
const { id: _, ...NEW } = { ...UNITS[0], name: 'Van 4', dose_capacity: 750 }
// UNITS_EP in server/mobile_unit_endpoints.py
const UNITS_PATH = '/mobile-units'
const LIST = `GET ${UNITS_PATH}`

let fetchMock

async function open(answers = {}, units = UNITS) {
  fetchMock = fakeApi({ [LIST]: { [UNITS_KEY]: units }, ...answers })
  render(<UnitsPage />)
  await screen.findByText(units.length ? units[0].name : TEXTS.none)
  return userEvent.setup()
}

function sent() {
  return fetchMock.mock.calls.filter(([, { method }]) => method !== 'GET').map(
    ([url, { method, body }]) => [`${method} ${url.replace(API_URL, '')}`, JSON.parse(body)])
}

function box(label) {
  return screen.getAllByLabelText(label).find((found) => !found.closest('[hidden]'))
}

function typeIn(label, value) {
  fireEvent.change(box(label), { target: { value } })
}

afterEach(() => {
  vi.unstubAllGlobals()
})

test('lists the mobile units', async () => {
  await open()
  const rows = screen.getAllByRole('row').slice(1)
  expect(rows.map((row) => [...row.cells].slice(0, -1).map((cell) => cell.textContent))).toEqual(
    UNITS.map(({ name, dose_capacity: doses, active, base_location: { coordinates: [lon, lat] } }) => [
      name, String(doses), active ? READY : NOT_READY, 'Mon, Tue, Wed, Thu, Fri 09:00–17:00', `${lat}, ${lon}`]))
})

test('adds a unit with exactly the fields the backend takes', async () => {
  const user = await open({ [`POST ${UNITS_PATH}`]: () => answer(201, {}) }, [])
  const add = () => user.click(screen.getByRole('button', { name: TEXTS.add }))
  typeIn('Name', NEW.name)
  typeIn('Doses for a campaign', NEW.dose_capacity)
  typeIn(LONGITUDE, NEW.base_location.coordinates[0])
  typeIn(LATITUDE, NEW.base_location.coordinates[1])
  // a unit always has working hours
  await add()
  expect(sent()).toEqual([])
  for (const day of NEW.operating_window.days) {
    await user.click(box(day))
  }
  typeIn(FROM, NEW.operating_window.start)
  typeIn(TO, NEW.operating_window.end)
  await add()
  expect(sent()).toEqual([[`POST ${UNITS_PATH}`, NEW]])
  await waitFor(() => expect(fetchMock).toHaveBeenCalledTimes(3))
})

// a unit that carries nothing, and one that never works
test.each([['Doses for a campaign', '0'], ['Doses for a campaign', '2.5'], [FROM, ''], [TO, '']])(
  'does not save %s as "%s"', async (label, value) => {
    const user = await open()
    await user.click(within(screen.getByText(UNITS[0].name).closest('tr')).getByRole('button', { name: EDIT_BUTTON }))
    typeIn(label, value)
    await user.click(screen.getByRole('button', { name: SAVE_BUTTON }))
    expect(sent()).toEqual([])
    expect(screen.getByRole('button', { name: SAVE_BUTTON })).toBeTruthy()
  })

test('a unit that breaks down can be kept home', async () => {
  const [unit] = UNITS
  const request = `PUT ${UNITS_PATH}/${unit.id}`
  const user = await open({ [request]: {} })
  await user.click(within(screen.getByText(unit.name).closest('tr')).getByRole('button', { name: EDIT_BUTTON }))
  await user.click(box('Can be sent out'))
  await user.click(screen.getByRole('button', { name: SAVE_BUTTON }))
  expect(sent()).toEqual([[request, { active: false }]])
})
