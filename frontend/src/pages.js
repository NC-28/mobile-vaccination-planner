// every page: its address, and its name in the menu and in the browser's tab. the build reads this file
// too, so it has no jsx. a public page's heading and lead are also in its own file of the build, so they're
// words that are there before the script: kind says how large. what only the build and the pages loaded
// later need is in pageWords.js, so that the first script stays small

export const SITE_NAME = 'Mobile Vaccination Planner'
// where the site is, for search engines and shared links
export const SITE_URL = 'https://vaccination-planner.vercel.app'
// the map's county in its address, like /map?county=36047
export const COUNTY_PARAM = 'county'

// the map page's heading, until it has its answer
export const MAP_TITLE = 'Which areas have no vaccination site nearby, and how many people live there?'

export const HOME_TITLE = 'Plan where mobile vaccination clinics should go'

// only here, the tab has the whole name
export const HOME = {
  path: '/',
  kind: 'home',
  heading: HOME_TITLE,
  title: `${SITE_NAME} for New York State`,
  lead: 'See which areas of New York State have no vaccination site nearby. Then add your mobile units and get a plan: which places, how many doses, and who goes where on which day.',
}
export const MAP = {
  path: '/map',
  kind: 'map',
  heading: MAP_TITLE,
  title: 'Map',
}
// the two sentences that open the page Sites
export const SITES_FIRST = "Vaccination sites are the pharmacies on the state's Medicaid list"
export const SITES_REST = 'Candidate sites are places that could host a clinic for a day.'
export const SITES = {
  path: '/sites',
  kind: 'tool',
  heading: 'Sites',
  title: 'Sites',
  // for a visitor. with an account, its first sentence says ", and those you add" too
  lead: `${SITES_FIRST}. ${SITES_REST}`,
}
// what both forms say first
const PRIVATE = 'Campaigns and mobile units are private to whoever makes them, so they need an account.'
export const LOGIN = {
  path: '/login',
  kind: 'form',
  heading: 'Log in',
  hidden: true,
  title: 'Log in',
  lead: PRIVATE,
}
export const SIGNUP = {
  path: '/signup',
  kind: 'form',
  heading: 'Sign up',
  hidden: true,
  title: 'Sign up',
  lead: PRIVATE,
}
export const HOW = {
  path: '/how-it-works',
  kind: 'text',
  title: 'How it works',
}
export const DATA = {
  path: '/data',
  kind: 'text',
  title: 'Data and limits',
}
export const EXAMPLE = {
  path: '/example',
  kind: 'plan',
  title: 'Example plan',
}
export const PRIVACY = {
  path: '/privacy',
  kind: 'text',
  title: 'Privacy and terms',
}
export const ACCESSIBILITY = {
  path: '/accessibility',
  kind: 'text',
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
// the build's two other files: one for the private pages, and one for every address without a page
export const APP_FILE = { file: 'app.html', kind: 'tool', title: SITE_NAME, lead: 'Loading…' }
export const NOT_FOUND = {
  file: '404.html', kind: 'text', title: 'Page not found', heading: NOT_FOUND_TITLE, lead: 'The address may have a typo.',
}
export const OTHERS = [APP_FILE, NOT_FOUND]
// the file of a page in the build: with Vercel's clean addresses, map.html answers /map
export const fileOf = ({ path, file }) => file ?? (path === '/' ? 'index.html' : `${path.slice(1)}.html`)
