import { act, render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { Link, MemoryRouter, useLocation } from 'react-router-dom'
import { afterEach, expect, test, vi } from 'vitest'
import {
  API_URL, CAMPAIGNS_KEY, CAMPAIGNS_PATH, FORM_KEY, UNDERSERVED_PATH, UNITS_KEY, UNITS_PATH,
  VERSION_ARG, areasQuery,
} from '../api/client.js'
import { CANCEL_BUTTON } from '../components/FieldsForm.jsx'
import { RETRY_BUTTON } from '../components/LoadError.jsx'
import campaignsAnswer from '../testdata/campaigns.json'
import { answer, fakeApi } from '../testdata/fakeApi.js'
import { formatDate } from '../dates.js'
import { formatCount } from '../format.js'
import formAnswer from '../testdata/form.json'
import { noProblems } from '../testdata/axe.js'
import { answerWith, asked } from '../testdata/question.js'
import underservedAnswer from '../testdata/underserved.json'
import unitsAnswer from '../testdata/units.json'
import { CANNOT_GO, DELETED, UNITS_ERROR, unitLabel } from '../units.js'
import CampaignsPage, {
  CAMPAIGNS_ERROR, CLEARS_RESULTS_MSG, CREATE_BUTTON, DELETE_BUTTON, DELETE_QUESTION, EDIT_BUTTON,
  FORM_ERROR, LOADING_MSG, NO_CAMPAIGNS_MSG, NO_UNITS_MSG, QUESTIONS, RESULTS_LINK, SAVE_BUTTON,
  UNITS_LINK, actionLabel,
} from './CampaignsPage.jsx'

const FIELDS = formAnswer[FORM_KEY]
const FORM = { data: FIELDS, error: null, loading: false }
const COUNTY = '36107'
const UNITS = unitsAnswer[UNITS_KEY]
// one campaign in every status
const CAMPAIGNS = campaignsAnswer[CAMPAIGNS_KEY]
const withStatus = (status) => CAMPAIGNS.find((campaign) => campaign.status === status)
const DRAFT = withStatus('Draft')
const OPTIMIZED = withStatus('Optimized')
const EVERY_ACTION = CAMPAIGNS.flatMap(
  (campaign) => campaign.actions.map((action) => [action, campaign.status]))
const LIST = `GET ${CAMPAIGNS_PATH}`
const READ_UNITS = `GET ${UNITS_PATH}`
const underservedIn = (county) => `GET ${UNDERSERVED_PATH}?${areasQuery(county, 5)}`
const CHANGED = 'Someone changed or deleted this campaign after it was read'
const CONFLICT = 409
const ELSEWHERE = 'Another page'
const BACK = 'Back to the campaigns'

const put = ({ id, version }) => `PUT ${CAMPAIGNS_PATH}/${id}?${VERSION_ARG}=${version}`
const post = ({ id, version }, action) => (
  `POST ${CAMPAIGNS_PATH}/${id}/${action}?${VERSION_ARG}=${version}`)
const remove = ({ id, version }) => `DELETE ${CAMPAIGNS_PATH}/${id}?${VERSION_ARG}=${version}`
const refuse = () => answer(CONFLICT, { message: CHANGED })

let fetchMock

// the page, and where a link or button leads
function Page({ form = FORM }) {
  const { pathname } = useLocation()
  return (
    <>
      <Link to="/elsewhere">{ELSEWHERE}</Link>
      <Link to="/campaigns">{BACK}</Link>
      <output>{pathname}</output>
      {pathname === '/campaigns' && <CampaignsPage form={form} county={COUNTY} />}
    </>
  )
}

function address() {
  return screen.getByRole('status').textContent
}

function page(form) {
  return <MemoryRouter initialEntries={['/campaigns']}><Page form={form} /></MemoryRouter>
}

// what was sent, without the reads: ['PUT /path', body]
function sent() {
  return fetchMock.mock.calls
    .map(([url, { method, body }]) => [
      `${method} ${url.replace(API_URL, '')}`, body && JSON.parse(body)])
    .filter(([request]) => !request.startsWith('GET'))
}

// how often the campaigns were read
function listed() {
  return fetchMock.mock.calls.filter(([url, { method }]) => (
    `${method} ${url.replace(API_URL, '')}` === LIST)).length
}

// show the page, with these campaigns and answers to changes
async function open(answers = {}, campaigns = CAMPAIGNS) {
  fetchMock = fakeApi({
    [LIST]: { [CAMPAIGNS_KEY]: campaigns },
    [READ_UNITS]: unitsAnswer,
    [underservedIn(COUNTY)]: underservedAnswer,
    [underservedIn(DRAFT.county_fips)]: underservedAnswer,
    ...answers,
  })
  render(page())
  await (campaigns.length ? screen.findByText(campaigns[0].name) : screen.findByText(NO_CAMPAIGNS_MSG))
  await waitFor(() => expect(screen.queryByText(LOADING_MSG)).toBeNull())
  return userEvent.setup()
}

function rowOf(campaign) {
  return screen.getByRole('row', { name: new RegExp(campaign.name) })
}

function button(campaign, name) {
  return within(rowOf(campaign)).getByRole('button', { name })
}

// the box in the form that shows
function box(name) {
  const { question } = FIELDS.find((field) => field.fld_nm === name)
  return screen.getAllByLabelText(question).find((found) => !found.closest('[hidden]'))
}

// the units in the list of the form that shows, as [text, ticked]
function unitList() {
  return screen.getAllByRole('group', { name: 'Mobile units' }).find((found) => !found.closest('[hidden]'))
}

function offered() {
  return within(unitList()).queryAllByRole('checkbox').map((found) => [found.labels[0].textContent, found.checked])
}

const tick = (user, unit) => user.click(within(unitList()).getByLabelText(unitLabel(unit)))

// the rest of a new campaign's settings
async function fillIn(user) {
  for (const [name, value] of Object.entries({ name: 'Mine', available_doses: 1, first_day: '2027-01-11', last_day: '2027-01-11' })) {
    await retype(user, name, value)
  }
  await tick(user, UNITS[0])
}

async function retype(user, name, value) {
  await user.clear(box(name))
  await user.type(box(name), String(value))
}

afterEach(() => {
  vi.unstubAllGlobals()
})

test('lists each campaign with its county, limits and status', async () => {
  await open()
  const counties = FIELDS.find((field) => field.fld_nm === 'county_fips').choices
  for (const campaign of CAMPAIGNS) {
    const cells = within(rowOf(campaign)).getAllByRole('cell').map((cell) => cell.textContent)
    expect(cells.slice(0, -1)).toEqual([
      campaign.name, counties[campaign.county_fips], formatCount(campaign.available_doses),
      String(campaign.unit_ids.length), formatDate(campaign.first_day), formatDate(campaign.last_day),
      String(campaign.radius_km),
      campaign.status])
  }
})

test('says so when there are no campaigns', async () => {
  await open({}, [])
  expect(screen.queryByRole('table')).toBeNull()
})

test.each(CAMPAIGNS.map(({ status }) => status))('has the right buttons for %s', async (status) => {
  await open()
  const campaign = withStatus(status)
  const names = within(rowOf(campaign)).getAllByRole('button').map(({ textContent }) => textContent)
  const editable = !['Deployed', 'Archived'].includes(status)
  expect(names).toEqual([
    ...campaign.actions.map(actionLabel), ...(editable ? [EDIT_BUTTON] : []), DELETE_BUTTON])
})

test.each(EVERY_ACTION)('%s a campaign that is %s', async (action, status) => {
  const campaign = withStatus(status)
  const user = await open({ [post(campaign, action)]: {} })
  await user.click(button(campaign, actionLabel(action)))
  // only asks first if it can't be undone
  if (QUESTIONS[action]) {
    expect(asked()).toContain(QUESTIONS[action].title)
    expect(asked()).toContain(QUESTIONS[action].text)
    expect(sent()).toEqual([])
    await answerWith(user, QUESTIONS[action].yes)
  } else {
    expect(asked()).toBeUndefined()
  }
  expect(sent()).toEqual([[post(campaign, action), undefined]])
  await waitFor(() => expect(listed()).toBe(2))
  // optimizing opens the results
  await waitFor(() => expect(address()).toBe(
    action === 'optimize' ? `/campaigns/${campaign.id}/results` : '/campaigns'))
})

test('optimizing does not take back someone who left the page', async () => {
  let finish
  const user = await open({
    [post(DRAFT, 'optimize')]: () => new Promise((resolve) => { finish = resolve }) })
  await user.click(button(DRAFT, actionLabel('optimize')))
  await user.click(screen.getByRole('link', { name: ELSEWHERE }))
  await waitFor(() => expect(address()).toBe('/elsewhere'))
  await act(async () => finish(answer(201, {})))
  expect(address()).toBe('/elsewhere')
})

test('a refused optimize stays on the page', async () => {
  const user = await open({ [post(DRAFT, 'optimize')]: refuse })
  await user.click(button(DRAFT, actionLabel('optimize')))
  expect(await screen.findByText(CHANGED)).toBeTruthy()
  expect(address()).toBe('/campaigns')
})

test('links to the results of each campaign', async () => {
  await open()
  for (const campaign of CAMPAIGNS) {
    const link = within(rowOf(campaign)).getByRole('link', { name: RESULTS_LINK })
    expect(link.getAttribute('href')).toBe(`/campaigns/${campaign.id}/results`)
  }
})

test('asks before everything that ends a campaign', () => {
  // none of these can be reopened
  expect(Object.keys(QUESTIONS).sort()).toEqual(['archive', 'deploy'])
})

test('deletes a campaign', async () => {
  const user = await open({ [remove(DRAFT)]: () => new Response(null, { status: 204 }) })
  await user.click(button(DRAFT, DELETE_BUTTON))
  expect(asked()).toContain(DRAFT.name)
  expect(asked()).toContain(DELETE_QUESTION)
  expect(sent()).toEqual([])
  await answerWith(user, DELETE_BUTTON)
  expect(sent()).toEqual([[remove(DRAFT), undefined]])
  await waitFor(() => expect(listed()).toBe(2))
})

test.each([DELETE_BUTTON, actionLabel('archive')])('sends nothing if the answer is no: %s', async (name) => {
  const user = await open()
  await user.click(button(DRAFT, name))
  expect(asked()).toBeTruthy()
  await answerWith(user, CANCEL_BUTTON)
  expect(asked()).toBeUndefined()
  expect(sent()).toEqual([])
  expect(button(DRAFT, name).disabled).toBe(false)
})

test('shows why an action was refused, and the campaigns as they are now', async () => {
  const theirs = { ...OPTIMIZED, name: 'Renamed by someone else' }
  const user = await open({ [post(OPTIMIZED, 'approve')]: refuse })
  fetchMock.mockClear()
  const later = fakeApi({
    [LIST]: { [CAMPAIGNS_KEY]: [theirs] }, [READ_UNITS]: unitsAnswer, [post(OPTIMIZED, 'approve')]: refuse })
  await user.click(button(OPTIMIZED, actionLabel('approve')))
  expect(await screen.findByText(CHANGED)).toBeTruthy()
  expect(await screen.findByText(theirs.name)).toBeTruthy()
  expect(later).toHaveBeenCalledTimes(3)
  // the next thing that works clears the message
  fetchMock = fakeApi({ [LIST]: { [CAMPAIGNS_KEY]: [theirs] }, [post(theirs, 'approve')]: {} })
  await user.click(button(theirs, actionLabel('approve')))
  expect(screen.queryByText(CHANGED)).toBeNull()
})

test('one thing at a time, until the list is read again', async () => {
  let finishAction
  let finishList
  const user = await open({
    [post(OPTIMIZED, 'approve')]: () => new Promise((resolve) => { finishAction = resolve }),
  })
  await user.click(button(OPTIMIZED, actionLabel('approve')))
  const allDisabled = () => CAMPAIGNS.every(
    (campaign) => within(rowOf(campaign)).getAllByRole('button').every(({ disabled }) => disabled))
  expect(allDisabled()).toBe(true)
  // a new campaign has to wait too
  const create = screen.getByRole('button', { name: CREATE_BUTTON })
  expect(create.matches(':disabled')).toBe(true)
  fakeApi({ [LIST]: () => new Promise((resolve) => { finishList = resolve }) })
  await act(async () => finishAction(answer(200, {})))
  // the buttons still show the old status
  expect(allDisabled()).toBe(true)
  await act(async () => finishList(answer(200, { [CAMPAIGNS_KEY]: CAMPAIGNS })))
  expect(button(DRAFT, actionLabel('optimize')).disabled).toBe(false)
  expect(create.matches(':disabled')).toBe(false)
})

test('no other button works while a new campaign is being sent', async () => {
  let finish
  const user = await open({
    [`POST ${CAMPAIGNS_PATH}`]: () => new Promise((resolve) => { finish = resolve }),
  })
  await fillIn(user)
  await user.click(screen.getByRole('button', { name: CREATE_BUTTON }))
  expect(button(DRAFT, EDIT_BUTTON).disabled).toBe(true)
  // so if it's refused, the reason shows
  await act(async () => finish(refuse()))
  expect(screen.getByText(CHANGED)).toBeTruthy()
  expect(button(DRAFT, EDIT_BUTTON).disabled).toBe(false)
})

test('no button works on a list that could not be read again', async () => {
  const user = await open()
  fakeApi({ [LIST]: refuse, [READ_UNITS]: unitsAnswer, [post(OPTIMIZED, 'approve')]: {} })
  await user.click(button(OPTIMIZED, actionLabel('approve')))
  expect(await screen.findByText(`${CAMPAIGNS_ERROR}: ${CHANGED}`)).toBeTruthy()
  expect(button(DRAFT, actionLabel('optimize')).disabled).toBe(true)
  fakeApi({ [LIST]: { [CAMPAIGNS_KEY]: CAMPAIGNS } })
  await user.click(screen.getByRole('button', { name: RETRY_BUTTON }))
  expect(button(DRAFT, actionLabel('optimize')).disabled).toBe(false)
})

test('creates a campaign in the picked county', async () => {
  const user = await open({ [`POST ${CAMPAIGNS_PATH}`]: () => answer(201, {}) }, [])
  expect(box('county_fips').value).toBe(COUNTY)
  const campaign = {
    name: 'Flu clinics', county_fips: COUNTY, available_doses: 1000, unit_ids: [UNITS[0].id, UNITS[2].id],
    first_day: '2027-01-11', last_day: '2027-01-15', radius_km: 2.5,
  }
  await tick(user, UNITS[2])
  await tick(user, UNITS[0])
  for (const name of ['name', 'available_doses', 'first_day', 'last_day', 'radius_km']) {
    await retype(user, name, campaign[name])
  }
  await user.click(screen.getByRole('button', { name: CREATE_BUTTON }))
  expect(sent()).toEqual([[`POST ${CAMPAIGNS_PATH}`, campaign]])
  await waitFor(() => expect(listed()).toBe(2))
})

test('an edit sends only what changed, with the version that was shown', async () => {
  const user = await open({ [put(OPTIMIZED)]: {} })
  await user.click(button(OPTIMIZED, EDIT_BUTTON))
  for (const { fld_nm: name, multiple } of FIELDS) {
    if (!multiple) {
      expect(box(name).value).toBe(String(OPTIMIZED[name]))
    }
  }
  expect(offered()).toEqual(UNITS.map((unit) => [unitLabel(unit), OPTIMIZED.unit_ids.includes(unit.id)]))
  await retype(user, 'available_doses', 500)
  await user.click(screen.getByRole('button', { name: SAVE_BUTTON }))
  expect(sent()).toEqual([[put(OPTIMIZED), { available_doses: 500 }]])
  // back to the form for a new one
  expect(await screen.findByRole('button', { name: CREATE_BUTTON })).toBeTruthy()
  expect(box('name').value).toBe('')
})

test.each([SAVE_BUTTON, CANCEL_BUTTON])('an edit that changes nothing sends nothing: %s', async (name) => {
  const user = await open()
  await user.click(button(DRAFT, EDIT_BUTTON))
  // the other campaigns wait until the edit is done
  expect(button(OPTIMIZED, EDIT_BUTTON).disabled).toBe(true)
  await user.click(screen.getByRole('button', { name }))
  expect(sent()).toEqual([])
  expect(await screen.findByRole('button', { name: CREATE_BUTTON })).toBeTruthy()
})

test('an edit does not lose what was typed for a new campaign', async () => {
  const user = await open()
  await retype(user, 'name', 'Half done')
  await user.click(button(DRAFT, EDIT_BUTTON))
  expect(box('name').value).toBe(DRAFT.name)
  expect(screen.queryByRole('button', { name: CREATE_BUTTON })).toBeNull()
  await user.click(screen.getByRole('button', { name: CANCEL_BUTTON }))
  expect(box('name').value).toBe('Half done')
})

test('warns that an edit clears the results, if there are any', async () => {
  const user = await open()
  await user.click(button(OPTIMIZED, EDIT_BUTTON))
  expect(screen.getByText(CLEARS_RESULTS_MSG)).toBeTruthy()
  await user.click(screen.getByRole('button', { name: CANCEL_BUTTON }))
  await user.click(button(DRAFT, EDIT_BUTTON))
  expect(screen.queryByText(CLEARS_RESULTS_MSG)).toBeNull()
})

test('an edit refused because of a colleague keeps what was typed, and stays refused', async () => {
  const theirs = { ...DRAFT, last_day: '2027-01-15', version: 'newer' }
  const user = await open()
  await user.click(button(DRAFT, EDIT_BUTTON))
  await retype(user, 'available_doses', 500)
  fetchMock = fakeApi({ [LIST]: { [CAMPAIGNS_KEY]: [theirs] }, [put(DRAFT)]: refuse, [put(theirs)]: {} })
  const save = () => user.click(screen.getByRole('button', { name: SAVE_BUTTON }))
  await save()
  expect(await screen.findByText(CHANGED)).toBeTruthy()
  expect(box('available_doses').value).toBe('500')
  // their change shows in the list
  expect(within(rowOf(theirs)).getByText(formatDate(theirs.last_day))).toBeTruthy()
  await save()
  expect(sent().map(([request]) => request)).toEqual([put(DRAFT), put(DRAFT)])
  // opened again, it's an edit of their version
  await user.click(screen.getByRole('button', { name: CANCEL_BUTTON }))
  await user.click(button(theirs, EDIT_BUTTON))
  expect(box('last_day').value).toBe(theirs.last_day)
  await retype(user, 'available_doses', 500)
  await save()
  expect(sent().at(-1)).toEqual([put(theirs), { available_doses: 500 }])
})

test('shows hints about a new campaign, and about the one being edited', async () => {
  const user = await open()
  // the new one has no units or dates yet, but a county
  expect(await screen.findByText(/people in Tioga have no vaccination site/)).toBeTruthy()
  expect(screen.queryByText(/in all = up to/)).toBeNull()
  await fillIn(user)
  expect(screen.getByText(/^1 unit works 1 day in all/)).toBeTruthy()
  await user.click(button(DRAFT, EDIT_BUTTON))
  const shown = (text) => screen.queryAllByText(text).filter((found) => !found.closest('[hidden]'))
  await waitFor(() => expect(shown(/people in Broome have no vaccination site/)).toHaveLength(1))
  expect(shown(/^3 units work 6 days in all/)).toHaveLength(1)
  expect(shown(/Tioga have|^1 unit works/)).toEqual([])
})

const [FIRST, SECOND] = UNITS
const broken = (unit) => ({ ...unit, active: false })

test('only offers units that can be sent out, and none is ticked to start with', async () => {
  await open({ [READ_UNITS]: { [UNITS_KEY]: [broken(FIRST), SECOND] } })
  expect(offered()).toEqual([[unitLabel(SECOND), false]])
  expect(unitLabel(SECOND)).toBe('Van 2, Mon to Fri, 9:00 AM–5:00 PM, 500 doses')
})

test('a unit that cannot go anymore stays in its campaign, and can be unticked', async () => {
  // the third one was deleted
  const user = await open({ [READ_UNITS]: { [UNITS_KEY]: [broken(FIRST), SECOND] }, [put(DRAFT)]: {} })
  await user.click(button(DRAFT, EDIT_BUTTON))
  expect(offered()).toEqual([
    [expect.stringContaining(CANNOT_GO), true], [unitLabel(SECOND), true], [DELETED, true]])
  await tick(user, broken(FIRST))
  await user.click(within(unitList()).getByLabelText(DELETED))
  await user.click(screen.getByRole('button', { name: SAVE_BUTTON }))
  expect(sent()).toEqual([[put(DRAFT), { unit_ids: [SECOND.id] }]])
})

test.each([['none', []], ['none that can go', [broken(FIRST)]]])('without mobile units, it says what to do: %s', async (_, units) => {
  await open({ [READ_UNITS]: { [UNITS_KEY]: units } })
  expect(screen.getByText(new RegExp(NO_UNITS_MSG))).toBeTruthy()
  expect(screen.getByRole('link', { name: UNITS_LINK }).getAttribute('href')).toBe('/units')
  expect(screen.queryByRole('button', { name: CREATE_BUTTON })).toBeNull()
  // the campaigns there are can still be changed
  expect(button(DRAFT, EDIT_BUTTON).disabled).toBe(false)
})

test('a unit that broke down since the page opened is no longer offered after a refusal', async () => {
  const user = await open({ [`POST ${CAMPAIGNS_PATH}`]: refuse }, [])
  await fillIn(user)
  fakeApi({
    [LIST]: { [CAMPAIGNS_KEY]: [] }, [READ_UNITS]: { [UNITS_KEY]: [broken(FIRST), SECOND] }, [`POST ${CAMPAIGNS_PATH}`]: refuse })
  await user.click(screen.getByRole('button', { name: CREATE_BUTTON }))
  await waitFor(() => expect(offered()).toEqual([[unitLabel(SECOND), false]]))
  expect(screen.getByText(CHANGED)).toBeTruthy()
})

test('a campaign from before there were units and dates can still be deleted', async () => {
  const { unit_ids: _, first_day: __, last_day: ___, ...older } = DRAFT
  const user = await open({ [remove(older)]: () => new Response(null, { status: 204 }) }, [older])
  await user.click(button(older, DELETE_BUTTON))
  await answerWith(user, DELETE_BUTTON)
  expect(sent()).toEqual([[remove(older), undefined]])
})

test('the units are read again each time the page opens', async () => {
  const user = await open({ [READ_UNITS]: { [UNITS_KEY]: [] } })
  fakeApi({ [LIST]: { [CAMPAIGNS_KEY]: CAMPAIGNS }, [READ_UNITS]: unitsAnswer })
  await user.click(screen.getByRole('link', { name: ELSEWHERE }))
  await user.click(screen.getByRole('link', { name: BACK }))
  expect(await screen.findByRole('button', { name: CREATE_BUTTON })).toBeTruthy()
  expect(offered()).toHaveLength(UNITS.length)
})

test('the campaigns still show if the units cannot be loaded', async () => {
  const user = await open({ [READ_UNITS]: refuse })
  expect(screen.getByText(`${UNITS_ERROR}: ${CHANGED}`)).toBeTruthy()
  expect(button(DRAFT, EDIT_BUTTON).disabled).toBe(true)
  expect(screen.queryByText(new RegExp(NO_UNITS_MSG))).toBeNull()
  fakeApi({ [LIST]: { [CAMPAIGNS_KEY]: CAMPAIGNS }, [READ_UNITS]: unitsAnswer })
  await user.click(screen.getByRole('button', { name: RETRY_BUTTON }))
  expect(await screen.findByRole('button', { name: CREATE_BUTTON })).toBeTruthy()
})

test('shows that it is loading until the form, the campaigns and the units are there', async () => {
  fakeApi({ [LIST]: { [CAMPAIGNS_KEY]: CAMPAIGNS }, [READ_UNITS]: unitsAnswer })
  const shown = render(page({ data: null, error: null, loading: true }))
  // the campaigns come first
  await act(async () => {})
  expect(screen.getByText(LOADING_MSG)).toBeTruthy()
  shown.rerender(page())
  expect(await screen.findByText(DRAFT.name)).toBeTruthy()
  expect(screen.queryByText(LOADING_MSG)).toBeNull()
})

test('shows why the form or the campaigns could not be loaded, and can try again', async () => {
  const reload = vi.fn()
  fetchMock = fakeApi({ [LIST]: refuse, [READ_UNITS]: unitsAnswer })
  const user = userEvent.setup()
  render(page({ data: null, error: CHANGED, reload }))
  expect(await screen.findByText(`${CAMPAIGNS_ERROR}: ${CHANGED}`)).toBeTruthy()
  expect(screen.getByText(`${FORM_ERROR}: ${CHANGED}`)).toBeTruthy()
  const [retryForm, retryList] = screen.getAllByRole('button', { name: RETRY_BUTTON })
  await user.click(retryForm)
  expect(reload).toHaveBeenCalledTimes(1)
  await user.click(retryList)
  await waitFor(() => expect(listed()).toBe(2))
})

// the steps of a new account, each as its title and what it says, or null when they don't show
function steps() {
  if (!screen.queryByRole('heading', { name: 'Three steps to your first plan' })) return null
  return within(screen.getByRole('list')).getAllByRole('listitem').map((item) => item.textContent)
}

test.each([
  ['no unit and no campaign', [], [], [
    'Add a mobile unitGo to the mobile units', 'Create a campaignThe form comes once you have a mobile unit.']],
  ['a unit and no campaign', UNITS, [], ['Add a mobile unitDone', 'Create a campaignUse the form below.']],
  ['a unit and a draft', UNITS, [DRAFT], ['Add a mobile unitDone', 'Create a campaignDone']],
])('a new account sees three steps to its first plan: %s', async (_, units, campaigns, first) => {
  await open({ [READ_UNITS]: { [UNITS_KEY]: units } }, campaigns)
  expect(steps()).toEqual([...first, "Optimize itThe button is in the campaign's row."])
  if (units.length === 0) {
    expect(screen.getByRole('link', { name: 'Go to the mobile units' }).getAttribute('href')).toBe('/units')
    // the first thing to do is the main one of the page
    expect([...document.querySelectorAll('.main')].map(({ textContent }) => textContent)).toEqual(['Go to the mobile units'])
    // the steps say it already
    expect(screen.queryByText(new RegExp(NO_UNITS_MSG))).toBeNull()
  }
  // the button on top jumps to the form, once there's a campaign above it
  expect(screen.queryByRole('button', { name: 'New campaign' }) !== null).toBe(campaigns.length > 0 && units.length > 0)
  expect(await noProblems(document.body)).toEqual([])
})

test('the steps end once a campaign has results', async () => {
  await open({}, [DRAFT, OPTIMIZED])
  expect(steps()).toBeNull()
})

test.each([
  ['Draft', 'Optimize', ['Archive', 'Delete']],
  ['Optimized', 'Results', ['Reopen', 'Delete']],
  ['Approved', 'Results', ['Reopen', 'Delete']],
  ['Deployed', 'Results', ['Archive', 'Delete']],
  ['Archived', 'Results', ['Delete']],
])('a campaign that is %s has one main button, %s, and quiet ones', async (status, main, quiet) => {
  await open()
  const row = rowOf(withStatus(status))
  expect([...row.querySelectorAll('.main')].map(({ textContent }) => textContent)).toEqual([main])
  expect([...row.querySelectorAll('.quiet')].map(({ textContent }) => textContent)).toEqual(quiet)
})

test.each([
  ['2027-01-12', '2027-01-11', 'The last day is before the first day.'],
  ['2027-01-11', '2028-01-13', 'The last day can be at most 366 days after the first.'],
])('days that cannot be are not sent: %s to %s', async (first, last, said) => {
  const user = await open({ [`POST ${CAMPAIGNS_PATH}`]: () => answer(201, {}) }, [])
  await fillIn(user)
  await retype(user, 'first_day', first)
  await retype(user, 'last_day', last)
  await user.click(screen.getByRole('button', { name: CREATE_BUTTON }))
  // at the last day
  expect(screen.getByText(said).closest('[data-field]').dataset.field).toBe('last_day')
  expect(sent()).toEqual([])
})

test('a year and a day apart is sent', async () => {
  const user = await open({ [`POST ${CAMPAIGNS_PATH}`]: () => answer(201, {}) }, [])
  await fillIn(user)
  await retype(user, 'last_day', '2028-01-12')
  await user.click(screen.getByRole('button', { name: CREATE_BUTTON }))
  expect(sent()).toEqual([[`POST ${CAMPAIGNS_PATH}`, expect.objectContaining({ first_day: '2027-01-11', last_day: '2028-01-12' })]])
})

test('an edit with days that cannot be is not sent either', async () => {
  const user = await open()
  await user.click(button(DRAFT, EDIT_BUTTON))
  await retype(user, 'last_day', '2000-01-01')
  await user.click(screen.getByRole('button', { name: SAVE_BUTTON }))
  expect(screen.getByText('The last day is before the first day.')).toBeTruthy()
  expect(sent()).toEqual([])
})

const DID = { approve: 'approved', archive: 'archived', deploy: 'deployed', reopen: 'reopened' }

test.each(EVERY_ACTION.filter(([action]) => action !== 'optimize'))('says what %s did to a campaign that is %s', async (action, status) => {
  const campaign = withStatus(status)
  const user = await open({ [post(campaign, action)]: {} })
  await user.click(button(campaign, actionLabel(action)))
  if (QUESTIONS[action]) {
    await answerWith(user, QUESTIONS[action].yes)
  }
  expect(await screen.findByText(`${campaign.name} ${DID[action]}.`)).toBeTruthy()
})

test('says what was created, changed and deleted', async () => {
  const user = await open({
    [`POST ${CAMPAIGNS_PATH}`]: () => answer(201, {}),
    [put(DRAFT)]: {},
    [remove(DRAFT)]: () => new Response(null, { status: 204 }),
  })
  await fillIn(user)
  await user.click(screen.getByRole('button', { name: CREATE_BUTTON }))
  expect(await screen.findByText('Mine created.')).toBeTruthy()
  await waitFor(() => expect(button(DRAFT, EDIT_BUTTON).disabled).toBe(false))
  await user.click(button(DRAFT, EDIT_BUTTON))
  // a new action starts without the last one's message
  expect(screen.queryByText('Mine created.')).toBeNull()
  await retype(user, 'available_doses', 500)
  await user.click(screen.getByRole('button', { name: SAVE_BUTTON }))
  expect(await screen.findByText(`${DRAFT.name} changed.`)).toBeTruthy()
  await waitFor(() => expect(button(DRAFT, DELETE_BUTTON).disabled).toBe(false))
  await user.click(button(DRAFT, DELETE_BUTTON))
  await answerWith(user, DELETE_BUTTON)
  expect(await screen.findByText(`${DRAFT.name} deleted.`)).toBeTruthy()
})

test('the form says what the doses, the units and the radius mean', async () => {
  await open()
  const hint = (name) => document.getElementById(box(name).getAttribute('aria-describedby').split(' ')[0]).textContent
  expect(hint('available_doses')).toBe('All you have. A loaded site gets up to 250.')
  expect(within(unitList()).getByText('Each one visits one site a day.')).toBeTruthy()
  expect(hint('radius_km')).toBe('How far people should have to go at most.')
})

test('after an action the focus is on the main button of its row, and on the list if the row is gone', async () => {
  const approved = { ...OPTIMIZED, status: 'Approved', actions: ['deploy', 'reopen'] }
  const user = await open({ [post(OPTIMIZED, 'approve')]: {} })
  fakeApi({ [LIST]: { [CAMPAIGNS_KEY]: [DRAFT, approved] }, [READ_UNITS]: unitsAnswer, [post(OPTIMIZED, 'approve')]: {} })
  await user.click(button(OPTIMIZED, actionLabel('approve')))
  await waitFor(() => expect(document.activeElement).toBe(within(rowOf(approved)).getByRole('link', { name: RESULTS_LINK })))
  fakeApi({
    [LIST]: { [CAMPAIGNS_KEY]: [approved] }, [READ_UNITS]: unitsAnswer, [remove(DRAFT)]: () => new Response(null, { status: 204 }) })
  await user.click(button(DRAFT, DELETE_BUTTON))
  await answerWith(user, DELETE_BUTTON)
  await waitFor(() => expect(document.activeElement).toBe(screen.getByRole('heading', { name: 'Your campaigns' })))
})

test('an archived campaign without results keeps the steps', async () => {
  await open({}, [withStatus('Archived')])
  expect(steps()).toEqual(['Add a mobile unitDone', 'Create a campaignDone', "Optimize itThe button is in the campaign's row."])
})

test('the message about the days goes once they can be, not before', async () => {
  const user = await open({}, [])
  await fillIn(user)
  await retype(user, 'first_day', '2027-01-12')
  await user.click(screen.getByRole('button', { name: CREATE_BUTTON }))
  const said = () => screen.queryByText('The last day is before the first day.')
  expect(said()).toBeTruthy()
  await retype(user, 'name', 'Other')
  expect(said()).toBeTruthy()
  await retype(user, 'first_day', '2027-01-10')
  expect(said()).toBeNull()
  expect(box('last_day').getAttribute('aria-invalid')).not.toBe('true')
})

test('"New campaign" puts the focus in the first box of the form', async () => {
  const user = await open()
  await user.click(screen.getByRole('button', { name: 'New campaign' }))
  expect(document.activeElement).toBe(box('name'))
})

test('an edit starts at its heading, and afterwards the focus is back on the Edit of its row', async () => {
  const user = await open()
  await user.click(button(DRAFT, EDIT_BUTTON))
  expect(document.activeElement).toBe(screen.getByRole('heading', { name: `Edit ${DRAFT.name}` }))
  await user.click(screen.getByRole('button', { name: CANCEL_BUTTON }))
  await waitFor(() => expect(document.activeElement).toBe(button(DRAFT, EDIT_BUTTON)))
})

test('without its form, step 2 does not point to it', async () => {
  fetchMock = fakeApi({ [LIST]: { [CAMPAIGNS_KEY]: [] }, [READ_UNITS]: unitsAnswer })
  render(page({ data: null, error: CHANGED, reload() {} }))
  expect(await screen.findByText(`${FORM_ERROR}: ${CHANGED}`)).toBeTruthy()
  await waitFor(() => expect(steps()).toEqual(['Add a mobile unitDone', 'Create a campaign', "Optimize itThe button is in the campaign's row."]))
})
