import { act, render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, useLocation } from 'react-router-dom'
import { afterEach, expect, test, vi } from 'vitest'
import { COUNTIES_KEY, COUNTIES_PATH, NO_ANSWER_MSG } from '../api/client.js'
import { COUNTIES_ERROR, COUNTY_LABEL } from '../components/CountyPicker.jsx'
import { OPEN_BUTTON } from '../components/KeyMap.jsx'
import { RETRY_BUTTON } from '../components/LoadError.jsx'
import { noProblems } from '../testdata/axe.js'
import countiesAnswer from '../testdata/counties.json'
import { fakeApi } from '../testdata/fakeApi.js'
import HomePage from './HomePage.jsx'

const COUNTIES = countiesAnswer[COUNTIES_KEY]
const WITH_PLAN = 'With three mobile units'

afterEach(() => {
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

function Address() {
  const { pathname, search } = useLocation()
  return <output>{pathname + search}</output>
}

function open(answers = { [`GET ${COUNTIES_PATH}`]: countiesAnswer }) {
  fakeApi(answers)
  const { container } = render(<MemoryRouter><HomePage /><Address /></MemoryRouter>)
  return { container, user: userEvent.setup() }
}

// what the page says below the map, with a plain space before km
const said = (container) => container.querySelector('.plan-switch p').textContent.replace('\u00a0', ' ')
const map = () => screen.getByRole('img').getAttribute('aria-label')

test('shows the example today and with its plan', async () => {
  const { container, user } = open()
  expect(document.title).toBe('Reach: plan mobile vaccination clinics in New York State')
  expect(said(container)).toBe('45,007 people in Broome County have no vaccination site within 5 km.')
  expect(map()).toBe("Broome County today: 45 areas have access, 12 don't.")
  expect(container.querySelectorAll('.dots .dot.none')).toHaveLength(12)
  expect(container.querySelector('.dots .gains, .dots .stop')).toBeNull()
  // the first number stands for all of them
  expect([...container.querySelectorAll('.key li')].map((item) => item.textContent)).toEqual([
    'Area without access', 'Area with access', 'Area that gains access', "1This plan's sites, in the order they were chosen"])
  await user.click(screen.getByRole('button', { name: WITH_PLAN, pressed: false }))
  expect(said(container)).toBe('With three mobile units out for two days, 32,422 more people in Broome County have a vaccination site within 5 km. 12,585 still have none.')
  expect(map()).toBe("Broome County with three mobile units: 7 more areas get access, 5 still don't.")
  expect(container.querySelectorAll('.dots .dot.gains')).toHaveLength(7)
  expect([...container.querySelectorAll('.dots .stop')].map((stop) => stop.textContent)).toEqual(['1', '2', '3', '4', '5', '6'])
  await user.click(screen.getByRole('button', { name: 'Today', pressed: false }))
  expect(container.querySelector('.dots .gains, .dots .stop')).toBeNull()
})

test('leads to the map of every county, in the order of the list', async () => {
  const { container } = open()
  const albany = await screen.findByRole('link', { name: 'Albany' })
  const links = within(albany.closest('ul')).getAllByRole('link')
  expect(links.map((link) => [link.textContent, link.getAttribute('href')])).toEqual(
    COUNTIES.map(({ name, fips }) => [name, `/map?county=${fips}`]))
  expect(screen.getByText(/^All 62 counties of New York State\./)).toBeTruthy()
  expect(await noProblems(container)).toEqual([])
})

test('a name and its dot belong together', async () => {
  const { container, user } = open()
  const last = COUNTIES.length - 1
  await user.hover(await screen.findByRole('link', { name: COUNTIES[last].name }))
  const dots = [...container.querySelectorAll('.county')]
  expect(dots.filter((dot) => dot.classList.contains('pointed'))).toEqual([dots[last]])
  // the same with the keyboard
  act(() => screen.getByRole('link', { name: COUNTIES[5].name }).focus())
  expect(dots.filter((dot) => dot.classList.contains('pointed'))).toEqual([dots[5]])
  await user.hover(dots[3])
  expect(screen.getByRole('link', { name: COUNTIES[3].name }).className).toBe('pointed')
  await user.click(dots[3])
  expect(screen.getByRole('status').textContent).toBe(`/map?county=${COUNTIES[3].fips}`)
})

test('a state without counties does not break the page', async () => {
  const { container } = open({ [`GET ${COUNTIES_PATH}`]: { [COUNTIES_KEY]: [] } })
  await waitFor(() => expect(container.querySelector('.waiting')).toBeNull())
  expect(container.querySelector('.key-map')).toBeNull()
  expect(said(container)).toContain('45,007')
})

test('on a phone, there is a box to pick a county from', async () => {
  vi.spyOn(window, 'matchMedia').mockImplementation((media) => ({
    media, matches: media === '(max-width: 719px)', addEventListener() {}, removeEventListener() {} }))
  const { container, user } = open()
  await user.selectOptions(await screen.findByLabelText(COUNTY_LABEL), 'St. Lawrence')
  expect(await noProblems(container)).toEqual([])
  await user.click(screen.getByRole('button', { name: OPEN_BUTTON }))
  expect(screen.getByRole('status').textContent).toBe('/map?county=36089')
})

test('the credit of the streets stands below the map, not in it', () => {
  const { container } = open()
  const credit = screen.getByRole('link', { name: 'OpenStreetMap' })
  expect(credit.getAttribute('href')).toBe('https://www.openstreetmap.org/copyright')
  expect(credit.parentElement.textContent).toBe('© OpenStreetMap contributors')
  expect(container.querySelector('.frame').contains(credit)).toBe(false)
})

test('without the API, only the counties are missing', async () => {
  vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Failed to fetch')))
  const { container } = render(<MemoryRouter><HomePage /></MemoryRouter>)
  expect(await screen.findByText(`${COUNTIES_ERROR}: ${NO_ANSWER_MSG}`)).toBeTruthy()
  expect(screen.getByText(/^All counties of New York State\./)).toBeTruthy()
  expect(said(container)).toContain('45,007')
  expect(container.querySelectorAll('.steps li')).toHaveLength(3)
  fakeApi({ [`GET ${COUNTIES_PATH}`]: countiesAnswer })
  await userEvent.click(screen.getByRole('button', { name: RETRY_BUTTON }))
  expect(await screen.findByRole('link', { name: 'Albany' })).toBeTruthy()
})

test('leads to the example plan, and to where the data comes from', () => {
  open()
  expect(screen.getByRole('link', { name: 'See an example plan' }).getAttribute('href')).toBe('/example')
  expect(screen.getByRole('link', { name: 'Data and limits' }).getAttribute('href')).toBe('/data')
})
