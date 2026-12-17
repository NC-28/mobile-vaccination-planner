// the example plan that everyone can see: the sample campaign in data/bkup/demo.json with its route, the
// areas of its county and their squares, as the api gave them. it's fixed, so it doesn't change when the
// data does
import { countPeople, sitesOfAreas } from '../dots.js'
import plan from './plan.json'

export const { route, areas, grid } = plan
export const { mobile_units: units, campaigns: [campaign], deployments: [results, scenario] } = plan.demo
// the name of its county
export const COUNTY = 'Broome'
export const stops = results.selected_sites

export const gaining = sitesOfAreas(results)
// how many areas have access, gain it and are still without, and how many people live there
export const { areas: counts, people } = countPeople(areas, gaining)

const WORDS = ['no', 'one', 'two', 'three', 'four', 'five', 'six']
export const inWords = (n) => WORDS[n] ?? String(n)
