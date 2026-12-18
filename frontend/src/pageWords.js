// what only the build and the pages loaded later need, so the first script stays small: each page's
// description for search engines, the heading and lead in its own file (the words there before the script)
// and how large they are (kind), whether search engines may list it, and the heading and lead of the pages
// that come with their own script
import { COUNTY } from './example/county.js'
import {
  ACCESSIBILITY, DATA, EXAMPLE, HOME, HOME_TITLE, HOW, LOGIN, MAP, MAP_TITLE, NOT_FOUND, PRIVACY, SIGNUP, SITES,
  SITES_FIRST, SITES_REST, SITE_NAME,
} from './pages.js'

export const HOW_LEAD = `The app looks for areas without a vaccination site nearby, and picks the places where a mobile clinic gives the most people access. Here's how, with ${COUNTY} County as the example.`
export const DATA_LEAD = "Where the numbers come from, how old they are, and what they can't tell you."
export const EXAMPLE_HEADING = `An example plan: flu clinics in ${COUNTY} County`
export const EXAMPLE_LEAD = "This is what you get for a campaign of your own. It's fixed, so it doesn't change when the data does."
export const PRIVACY_LEAD = "This is a personal project. It isn't a government site, and no health department runs it."
// the month and year of the last check by hand
export const CHECKED = 'December 2026'
export const ACCESSIBILITY_LEAD = `The goal is level AA of WCAG 2.2. The app was checked in ${CHECKED} with automatic tests, with the keyboard alone and in Chrome, by its maker. No outside expert has checked it.`

// by the page's address. chunk is the file of the page's script that its own file loads early
export const WORDS = {
  [HOME.path]: { kind: 'home', heading: HOME_TITLE, lead: HOME.lead, description: 'See which areas of New York State have no vaccination site nearby, and plan where mobile clinics should go to give the most people access.' },
  [MAP.path]: { kind: 'map', heading: MAP_TITLE, chunk: 'CountyMap', description: 'Pick a county of New York State and see which areas have no vaccination site nearby, and how many people live there.' },
  // for a visitor. with an account, the first sentence says ", and those you add" too
  [SITES.path]: { kind: 'tool', heading: SITES.title, lead: `${SITES_FIRST}. ${SITES_REST}`, description: 'The pharmacies that count as vaccination sites in New York State, and the places that could host a clinic, county by county.' },
  [LOGIN.path]: { kind: 'form', heading: LOGIN.title, lead: LOGIN.lead, hidden: true, description: 'Log in to see your campaigns, your mobile units and the sites you added.' },
  [SIGNUP.path]: { kind: 'form', heading: SIGNUP.title, lead: SIGNUP.lead, hidden: true, description: 'Make an account with a username and a password to plan mobile vaccination clinics.' },
  [HOW.path]: { kind: 'text', chunk: 'HowPage', heading: HOW.title, lead: HOW_LEAD, description: `How the app finds areas without a vaccination site nearby, picks places for mobile clinics and plans who goes where, with ${COUNTY} County as the example.` },
  [DATA.path]: { kind: 'text', chunk: 'DataPage', heading: DATA.title, lead: DATA_LEAD, description: 'Where the numbers of the Mobile Vaccination Planner come from, how old they are, and what they can\'t tell you.' },
  [EXAMPLE.path]: { kind: 'plan', chunk: 'ExamplePage', heading: EXAMPLE_HEADING, lead: EXAMPLE_LEAD, description: `A finished plan for ${COUNTY} County: which places three mobile units visit in two days, and how many more people get access.` },
  [PRIVACY.path]: { kind: 'text', chunk: 'PrivacyPage', heading: PRIVACY.title, lead: PRIVACY_LEAD, description: 'What the Mobile Vaccination Planner stores, what others get to see, and what it\'s for.' },
  [ACCESSIBILITY.path]: { kind: 'text', chunk: 'AccessibilityPage', heading: ACCESSIBILITY.title, lead: ACCESSIBILITY_LEAD, description: 'How the Mobile Vaccination Planner works with a keyboard and a screen reader, and what doesn\'t work yet.' },
}

// the build's two other files: one for the private pages, and one for every address without a page
export const OTHERS = [
  { file: 'app.html', kind: 'tool', title: SITE_NAME, lead: 'Loading…' },
  { ...NOT_FOUND, file: '404.html', kind: 'text' },
]
// the file of a page in the build: with Vercel's clean addresses, map.html answers /map
export const fileOf = ({ path, file }) => file ?? (path === '/' ? 'index.html' : `${path.slice(1)}.html`)
