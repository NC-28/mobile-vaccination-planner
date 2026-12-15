// backend url, set in .env.development (online) or .env.localapi (local)
export const API_URL = import.meta.env.VITE_API_URL
// just the server name, like vaccination-planner-api.vercel.app
export const API_HOST = new URL(API_URL).host

// paths and query arg match the endpoints in server/
export const HELLO_PATH = '/hello'
export const STATES_PATH = '/states'
export const SITES_PATH = '/vaccination-sites'
export const COUNTY_ARG = 'county'

// key the sites list comes under, SITES_RESP in server/site_endpoints.py
export const SITES_KEY = 'Sites'

// get json from the backend, throws if the request fails
export async function getJson(path) {
  const resp = await fetch(`${API_URL}${path}`)
  if (!resp.ok) {
    throw new Error(`GET ${path} failed with status ${resp.status}`)
  }
  return resp.json()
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
