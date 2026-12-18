// every page: its address, its name in the menu and in the browser's tab, and what search engines show.
// the build will read this file too, so it has no jsx

export const SITE_NAME = 'Mobile Vaccination Planner'
// the map's county in its address, like /map?county=36047
export const COUNTY_PARAM = 'county'

// the map page's heading, until it has its answer
export const MAP_TITLE = 'Which areas have no vaccination site nearby, and how many people live there?'

export const HOME_TITLE = 'Plan where mobile vaccination clinics should go'

// only here, the tab has the whole name
export const HOME = {
  path: '/',
  title: `${SITE_NAME} for New York State`,
  description: 'See which areas of New York State have no vaccination site nearby, and plan where mobile clinics should go to give the most people access.',
  lead: 'See which areas of New York State have no vaccination site nearby. Then add your mobile units and get a plan: which places, how many doses, and who goes where on which day.',
}
export const MAP = {
  path: '/map',
  title: 'Map',
  description: 'Pick a county of New York State and see which areas have no vaccination site nearby, and how many people live there.',
}
export const SITES = {
  path: '/sites',
  title: 'Sites',
  description: 'The pharmacies that count as vaccination sites in New York State, and the places that could host a clinic, county by county.',
}
// what both forms say first
const PRIVATE = 'Campaigns and mobile units are private to whoever makes them, so they need an account.'
export const LOGIN = {
  path: '/login',
  title: 'Log in',
  description: 'Log in to see your campaigns, your mobile units and the sites you added.',
  lead: PRIVATE,
}
export const SIGNUP = {
  path: '/signup',
  title: 'Sign up',
  description: 'Make an account with a username and a password to plan mobile vaccination clinics.',
  lead: PRIVATE,
}
export const PAGES = [HOME, MAP, SITES, LOGIN, SIGNUP]

// these need an account
export const CAMPAIGNS = { path: '/campaigns', title: 'Campaigns' }
// its title is the campaign's name, once that's known
export const RESULTS = { path: '/campaigns/:id/results', title: 'Results' }
export const SHEETS = { path: '/campaigns/:id/sheets', title: 'Route sheets' }
export const UNITS = { path: '/units', title: 'Mobile units' }
export const PRIVATE_PATHS = [CAMPAIGNS, RESULTS, SHEETS, UNITS].map(({ path }) => path)

export const countyPath = (fips) => `${MAP.path}?${COUNTY_PARAM}=${fips}`
export const resultsPath = (id) => RESULTS.path.replace(':id', id)
export const sheetsPath = (id) => SHEETS.path.replace(':id', id)

// any other address
export const NOT_FOUND_TITLE = "There's no page at this address"
