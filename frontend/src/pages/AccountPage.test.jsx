import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { getAccount, setAccount } from '../account.js'
import { CAMPAIGNS_KEY, CAMPAIGNS_PATH, NO_ANSWER_MSG, UNITS_KEY, UNITS_PATH } from '../api/client.js'
import { RETRY_BUTTON } from '../components/LoadError.jsx'
import { noProblems } from '../testdata/axe.js'
import campaignsAnswer from '../testdata/campaigns.json'
import { fakeApi } from '../testdata/fakeApi.js'
import login from '../testdata/login.json'
import unitsAnswer from '../testdata/units.json'
import AccountPage from './AccountPage.jsx'

const ANSWERS = { [`GET ${CAMPAIGNS_PATH}`]: campaignsAnswer, [`GET ${UNITS_PATH}`]: unitsAnswer }

beforeEach(() => setAccount(login))

afterEach(() => {
  setAccount(null)
  vi.unstubAllGlobals()
})

function open() {
  const { container } = render(<MemoryRouter><AccountPage /></MemoryRouter>)
  return { container, user: userEvent.setup() }
}

// each fact of the list, as it reads, with a space after its name
const facts = () => screen.getAllByRole('term').map((term) => term.parentElement.textContent)

test('says what the account has, of the most it may have', async () => {
  fakeApi(ANSWERS)
  const { container } = open()
  expect(document.title).toBe('Your account | Mobile Vaccination Planner')
  await screen.findByText(`${campaignsAnswer[CAMPAIGNS_KEY].length} of 20`)
  expect(facts()).toEqual([
    `Username: ${login.username}`, `Campaigns: ${campaignsAnswer[CAMPAIGNS_KEY].length} of 20`,
    `Mobile units: ${unitsAnswer[UNITS_KEY].length} of 20`])
  expect(container.textContent).toContain('You can also add up to 100 vaccination sites and 100 candidate sites.')
  expect(container.textContent).toContain('Your login ends 7 days after you logged in.')
  expect(await noProblems(container)).toEqual([])
})

test('an account without anything has 0 of each', async () => {
  fakeApi({ [`GET ${CAMPAIGNS_PATH}`]: { [CAMPAIGNS_KEY]: [] }, [`GET ${UNITS_PATH}`]: { [UNITS_KEY]: [] } })
  open()
  await vi.waitFor(() => expect(facts().slice(1)).toEqual(['Campaigns: 0 of 20', 'Mobile units: 0 of 20']))
})

test('says what could not be loaded, and tries again', async () => {
  vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Failed to fetch')))
  const { user } = open()
  expect(await screen.findByText(`Could not load the campaigns: ${NO_ANSWER_MSG}`)).toBeTruthy()
  expect(await screen.findByText(`Could not load the mobile units: ${NO_ANSWER_MSG}`)).toBeTruthy()
  expect(facts()).toEqual([`Username: ${login.username}`, 'Campaigns: not loaded', 'Mobile units: not loaded'])
  fakeApi(ANSWERS)
  for (const button of screen.getAllByRole('button', { name: RETRY_BUTTON })) {
    await user.click(button)
  }
  expect(await screen.findByText(`${unitsAnswer[UNITS_KEY].length} of 20`)).toBeTruthy()
})

test('log out ends the login in this browser', async () => {
  fakeApi(ANSWERS)
  const { user } = open()
  await user.click(screen.getByRole('button', { name: 'Log out' }))
  expect(getAccount()).toBeNull()
})
