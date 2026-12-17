// every page: its address, its name in the menu and in the browser's tab, and what search engines show.
// the build will read this file too, so it has no jsx

export const SITE_NAME = 'Mobile Vaccination Planner'

// the map page's heading, until it has its answer
export const MAP_TITLE = 'Which areas have no vaccination site nearby, and how many people live there?'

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
export const PAGES = [MAP, SITES, LOGIN, SIGNUP]

// these need an account
export const CAMPAIGNS = { path: '/campaigns', title: 'Campaigns' }
// its title is the campaign's name, once that's known
export const RESULTS = { path: '/campaigns/:id/results', title: 'Results' }
export const UNITS = { path: '/units', title: 'Mobile units' }
export const PRIVATE_PATHS = [CAMPAIGNS, RESULTS, UNITS].map(({ path }) => path)

export const resultsPath = (id) => RESULTS.path.replace(':id', id)

// any other address
export const NOT_FOUND_TITLE = "There's no page at this address"
