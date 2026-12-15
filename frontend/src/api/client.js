// backend url, set in .env.development (online) or .env.localapi (local)
export const API_URL = import.meta.env.VITE_API_URL
// just the server name, like vaccination-planner-api.vercel.app
export const API_HOST = new URL(API_URL).host

// paths and query arg match the endpoints in server/
export const HELLO_PATH = '/hello'
export const STATES_PATH = '/states'
export const SITES_PATH = '/vaccination-sites'
export const FORM_PATH = '/campaigns/form'
export const COUNTY_ARG = 'county'

// key the sites list comes under, SITES_RESP in server/site_endpoints.py
export const SITES_KEY = 'Sites'
// key the campaign form comes under, FORM_RESP in server/campaign_endpoints.py
export const FORM_KEY = 'Form'

const NO_CONTENT = 204

// what to show when the backend gives no reason itself
export const NO_ANSWER_MSG = "The API can't be reached"
export const NO_REASON_MSG = 'The API answered with an error'

// send a request to the backend and return its answer, or null if it's empty
// if it fails, the error's message is the reason to show
export async function send(method, path, body) {
  const options = { method }
  if (body !== undefined) {
    options.headers = { 'Content-Type': 'application/json' }
    options.body = JSON.stringify(body)
  }
  let resp
  try {
    resp = await fetch(`${API_URL}${path}`, options)
  } catch {
    throw new Error(NO_ANSWER_MSG)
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

export function getHello() {
  return getJson(HELLO_PATH)
}

export function getStates() {
  return getJson(STATES_PATH)
}

// sites in one county, county is a 5 digit fips code like 36061
export async function getSites(county) {
  const data = await getJson(`${SITES_PATH}?${COUNTY_ARG}=${county}`)
  return data[SITES_KEY]
}

// the fields of the campaign form, with every county a campaign can be in
export async function getForm() {
  const data = await getJson(FORM_PATH)
  return data[FORM_KEY]
}
