import { getAccount, setAccount } from '../account.js'
import { formatName } from '../format.js'
import { FORM_PATH } from './paths.js'

// backend url, set in .env.development (online) or .env.localapi (local)
export const API_URL = import.meta.env.VITE_API_URL

// paths and query arg match the endpoints in server/
export const HELLO_PATH = '/hello'
export const STATES_PATH = '/states'
export const SITES_PATH = '/vaccination-sites'
export const CANDIDATES_PATH = '/candidate-sites'
export const CAMPAIGNS_PATH = '/campaigns'
export { FORM_PATH }
export const AREAS_PATH = '/areas'
export const UNDERSERVED_PATH = '/access/underserved'
export const UNITS_PATH = '/mobile-units'
export const DEPLOYMENTS_PATH = '/deployments'
export const LOGIN_PATH = '/login'
export const SIGNUP_PATH = '/signup'
export const COUNTY_ARG = 'county'
export const RADIUS_ARG = 'radius'
export const VERSION_ARG = 'version'

// key the sites list comes under, SITES_RESP in server/site_endpoints.py
export const SITES_KEY = 'Sites'
// AREAS_RESP in server/area_endpoints.py
export const AREAS_KEY = 'Areas'
// keys from server/campaign_endpoints.py, CAMPAIGNS_RESP and FORM_RESP
export const CAMPAIGNS_KEY = 'Campaigns'
export const FORM_KEY = 'Form'
// UNITS_RESP in server/mobile_unit_endpoints.py
export const UNITS_KEY = 'Units'
// SCENARIOS_RESP in server/deployment_endpoints.py
export const SCENARIOS_KEY = 'Scenarios'
// COUNTIES_RESP in server/area_endpoints.py
export const COUNTIES_KEY = 'Counties'

// the only state with areas and sites
const STATE = 'NY'
export const COUNTIES_PATH = `${STATES_PATH}/${STATE}/counties`

const NO_CONTENT = 204
const UNAUTHORIZED = 401

// what to show when the backend gives no reason itself
export const NO_ANSWER_MSG = "The planner's server can't be reached. Check your internet connection."
export const NO_REASON_MSG = "The planner's server answered with an error"

// send a request to the backend, with the login if there's one, and return its
// answer, or null if it's empty
// if it fails, the error's message is the reason to show
export async function send(method, path, body) {
  const options = { method }
  const account = getAccount()
  if (account) {
    options.headers = { Authorization: `Bearer ${account.token}` }
  }
  if (body !== undefined) {
    options.headers = { ...options.headers, 'Content-Type': 'application/json' }
    options.body = JSON.stringify(body)
  }
  let resp
  try {
    resp = await fetch(`${API_URL}${path}`, options)
  } catch {
    throw new Error(NO_ANSWER_MSG)
  }
  // the login has ended, so go on as a visitor. but not if the person has logged
  // in again since, or sent none: then a password was wrong
  if (resp.status === UNAUTHORIZED && account && getAccount()?.token === account.token) {
    setAccount(null, { ended: true })
  }
  if (resp.status === NO_CONTENT) {
    return null
  }
  // an error page is html, not json
  const data = await resp.json().catch(() => null)
  if (!resp.ok || data === null) {
    throw new Error(data?.message || `${NO_REASON_MSG} (${resp.status})`)
  }
  return data
}

export function getJson(path) {
  return send('GET', path)
}

// both give the account, {username, token}
export function logIn(username, password) {
  // a phone's keyboard can add a space after the name
  return send('POST', LOGIN_PATH, { username: username.trim(), password })
}

// proof is what turnstile gave the person, and works once
export function signUp(username, password, proof) {
  return send('POST', SIGNUP_PATH, { username: username.trim(), password, captcha_token: proof })
}

export function getHello() {
  return getJson(HELLO_PATH)
}

export function getStates() {
  return getJson(STATES_PATH)
}

// every county of the state, with the point in the middle of its population
export async function getCounties() {
  const data = await getJson(COUNTIES_PATH)
  return data[COUNTIES_KEY]
}

// sites in one county, county is a 5 digit fips code like 36061
export async function getSites(county) {
  const data = await getJson(`${SITES_PATH}?${COUNTY_ARG}=${county}`)
  return data[SITES_KEY]
}

// places in one county that could host a clinic
export async function getCandidateSites(county) {
  const data = await getJson(`${CANDIDATES_PATH}?${COUNTY_ARG}=${county}`)
  return data[SITES_KEY]
}

// every site of either kind in a county
export async function getAllSites(county) {
  return (await Promise.all([getCandidateSites(county), getSites(county)])).flat()
}

// every site of either kind in a county, to pick where a mobile unit starts: its
// point by its name and address, since some share a name. the few that share the
// address too are next to each other, so any of them will do. names in capitals are
// written normally, but not what someone typed
export async function getPlaces(county) {
  const sites = await getAllSites(county)
  return new Map(sites.map(({ name, address, location, owner }) => (
    [[name, address].filter(Boolean).map((text) => (owner ? text : formatName(text))).join(', '), location]))
    .sort(([a], [b]) => a.localeCompare(b)))
}

// a county's areas, and if each has a vaccination site within the radius. query
// is what areasQuery gives
export async function getAreas(query) {
  const data = await getJson(`${AREAS_PATH}?${query}`)
  return data[AREAS_KEY]
}

// how far the nearest open vaccination site is from an area: distance_km
export function getNearest(areaId) {
  return getJson(`${AREAS_PATH}/${areaId}/nearest-provider`)
}

// only the areas without one
export async function getUnderserved(query) {
  const data = await getJson(`${UNDERSERVED_PATH}?${query}`)
  return data[AREAS_KEY]
}

export function areasQuery(county, radius) {
  return `${COUNTY_ARG}=${county}&${RADIUS_ARG}=${radius}`
}

// the fields of the campaign form, with every county a campaign can be in
export async function getForm() {
  const data = await getJson(FORM_PATH)
  return data[FORM_KEY]
}

export async function getCampaigns() {
  const data = await getJson(CAMPAIGNS_PATH)
  return data[CAMPAIGNS_KEY]
}

export function addCampaign(campaign) {
  return send('POST', CAMPAIGNS_PATH, campaign)
}

// the version says which one the person saw, so the backend can refuse a
// change to a campaign that someone else has changed since
export function updateCampaign({ id, version }, changes) {
  return send('PUT', `${CAMPAIGNS_PATH}/${id}?${VERSION_ARG}=${version}`, changes)
}

// action is one of the campaign's actions, like optimize
export function runAction({ id, version }, action) {
  return send('POST', `${CAMPAIGNS_PATH}/${id}/${action}?${VERSION_ARG}=${version}`)
}

export function deleteCampaign({ id, version }) {
  return send('DELETE', `${CAMPAIGNS_PATH}/${id}?${VERSION_ARG}=${version}`)
}

// a campaign and its results, null if it has none
export async function getCampaign(id) {
  const path = `${CAMPAIGNS_PATH}/${encodeURIComponent(id)}`
  const campaign = await getJson(path)
  const results = campaign.deployment_id ? await getJson(`${path}/deployment`) : null
  return { campaign, results }
}

// what the results page shows: also its scenarios, and its county's candidate
// sites
export async function getResults(id) {
  const { campaign, results } = await getCampaign(id)
  const [scenarios, sites] = await Promise.all([
    getJson(`${CAMPAIGNS_PATH}/${campaign.id}/scenarios`),
    getCandidateSites(campaign.county_fips),
  ])
  return { campaign, results, scenarios: scenarios[SCENARIOS_KEY], sites }
}

// run the optimizer with other settings, which saves a scenario and returns it
export function simulate({ id }, changes) {
  return send('POST', `${CAMPAIGNS_PATH}/${id}/simulate`, changes)
}

export async function getUnits() {
  const data = await getJson(UNITS_PATH)
  return data[UNITS_KEY]
}

// which mobile unit visits each chosen site, and when. id is the one of a
// campaign's results or of a scenario
export function getRoute(id) {
  return getJson(`${DEPLOYMENTS_PATH}/${id}/route`)
}

// add, change or delete a site or mobile unit, path is the one of its list
export function addRecord(path, record) {
  return send('POST', path, record)
}

export function updateRecord(path, { id }, changes) {
  return send('PUT', `${path}/${id}`, changes)
}

export function deleteRecord(path, { id }) {
  return send('DELETE', `${path}/${id}`)
}
