// every page: its address, and its name in the menu and in the browser's tab. the build reads this file
// too, so it has no jsx. what only the build and the pages loaded later need is in pageWords.js, so that the
// first script stays small

export const SITE_NAME = 'Reach'
// where the site is, for search engines and shared links
export const SITE_URL = 'https://vaccination-planner.vercel.app'
// the map's county in its address, like /map?county=36047
export const COUNTY_PARAM = 'county'

// the map page's heading, until it has its answer
export const MAP_TITLE = 'Which areas have no vaccination site nearby, and how many people live there?'

export const HOME_TITLE = 'Plan where mobile vaccination clinics should go'

// only here, the tab says what the site is for
export const HOME = {
  path: '/',
  title: `${SITE_NAME}: plan mobile vaccination clinics in New York State`,
  lead: 'See which areas of New York State have no vaccination site nearby. Then add your mobile units and get a plan: which places, how many doses, and who goes where on which day.',
}
export const MAP = {
  path: '/map',
  title: 'Map',
}
// the two sentences that open the page Sites
export const SITES_FIRST = "Vaccination sites are the pharmacies in Medicare's drug plan networks"
export const SITES_REST = 'Candidate sites are places that could host a clinic for a day.'
export const SITES = {
  path: '/sites',
  title: 'Sites',
}
// what both forms say first
const PRIVATE = 'Campaigns and mobile units are private to whoever makes them, so they need an account.'
export const LOGIN = {
  path: '/login',
  title: 'Log in',
  lead: PRIVATE,
}
export const SIGNUP = {
  path: '/signup',
  title: 'Sign up',
  lead: PRIVATE,
}
export const HOW = {
  path: '/how-it-works',
  title: 'How it works',
}
export const DATA = {
  path: '/data',
  title: 'Data and limits',
}
export const EXAMPLE = {
  path: '/example',
  title: 'Example plan',
}
export const PRIVACY = {
  path: '/privacy',
  title: 'Privacy and terms',
}
export const ACCESSIBILITY = {
  path: '/accessibility',
  title: 'Accessibility',
}
// the link to it on the home page and the map
export const EXAMPLE_LINK = 'See an example plan'
export const PAGES = [HOME, MAP, SITES, LOGIN, SIGNUP, HOW, DATA, EXAMPLE, PRIVACY, ACCESSIBILITY]

// these need an account
export const CAMPAIGNS = { path: '/campaigns', title: 'Campaigns' }
// its title is the campaign's name, once that's known
export const RESULTS = { path: '/campaigns/:id/results', title: 'Results' }
export const SHEETS = { path: '/campaigns/:id/sheets', title: 'Route sheets' }
export const UNITS = { path: '/units', title: 'Mobile units' }
export const ACCOUNT = { path: '/account', title: 'Your account' }
export const PRIVATE_PATHS = [CAMPAIGNS, RESULTS, SHEETS, UNITS, ACCOUNT].map(({ path }) => path)

export const countyPath = (fips) => `${MAP.path}?${COUNTY_PARAM}=${fips}`
export const resultsPath = (id) => RESULTS.path.replace(':id', id)
export const sheetsPath = (id) => SHEETS.path.replace(':id', id)

// any other address
export const NOT_FOUND_TITLE = "There's no page at this address"
export const NOT_FOUND = { title: 'Page not found', heading: NOT_FOUND_TITLE, lead: 'The address may have a typo.' }
