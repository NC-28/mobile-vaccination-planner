// what only the build and the pages loaded later need, so the first script stays small: each page's
// description for search engines, and the heading and lead of the pages that come with their own file
import { ACCESSIBILITY, DATA, EXAMPLE, HOME, HOW, LOGIN, MAP, PRIVACY, SIGNUP, SITES } from './pages.js'

export const HOW_LEAD = "The app looks for areas without a vaccination site nearby, and picks the places where a mobile clinic gives the most people access. Here's how, with Broome County as the example."
export const DATA_LEAD = "Where the numbers come from, how old they are, and what they can't tell you."
export const EXAMPLE_HEADING = 'An example plan: flu clinics in Broome County'
export const EXAMPLE_LEAD = "This is what you get for a campaign of your own. It's fixed, so it doesn't change when the data does."
export const PRIVACY_LEAD = "This is a personal project. It isn't a government site, and no health department runs it."
// the month and year of the last check by hand
export const CHECKED = 'December 2026'
export const ACCESSIBILITY_LEAD = `The goal is level AA of WCAG 2.2. The app was checked in ${CHECKED} with automatic tests, with the keyboard alone and in Chrome, by its maker. No outside expert has checked it.`

// by the page's address
export const WORDS = {
  [HOME.path]: { description: 'See which areas of New York State have no vaccination site nearby, and plan where mobile clinics should go to give the most people access.' },
  [MAP.path]: { description: 'Pick a county of New York State and see which areas have no vaccination site nearby, and how many people live there.' },
  [SITES.path]: { description: 'The pharmacies that count as vaccination sites in New York State, and the places that could host a clinic, county by county.' },
  [LOGIN.path]: { description: 'Log in to see your campaigns, your mobile units and the sites you added.' },
  [SIGNUP.path]: { description: 'Make an account with a username and a password to plan mobile vaccination clinics.' },
  [HOW.path]: { heading: HOW.title, lead: HOW_LEAD, description: 'How the app finds areas without a vaccination site nearby, picks places for mobile clinics and plans who goes where, with Broome County as the example.' },
  [DATA.path]: { heading: DATA.title, lead: DATA_LEAD, description: 'Where the numbers of the Mobile Vaccination Planner come from, how old they are, and what they can\'t tell you.' },
  [EXAMPLE.path]: { heading: EXAMPLE_HEADING, lead: EXAMPLE_LEAD, description: 'A finished plan for Broome County: which places three mobile units visit in two days, and how many more people get access.' },
  [PRIVACY.path]: { heading: PRIVACY.title, lead: PRIVACY_LEAD, description: 'What the Mobile Vaccination Planner stores, what others get to see, and what it\'s for.' },
  [ACCESSIBILITY.path]: { heading: ACCESSIBILITY.title, lead: ACCESSIBILITY_LEAD, description: 'How the Mobile Vaccination Planner works with a keyboard and a screen reader, and what doesn\'t work yet.' },
}
