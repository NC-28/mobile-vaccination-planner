// the numbers of the example plan, worked out from plan.json here, without the app's own code, so that the
// tests of its pages can compare
import plan from '../example/plan.json'
import route from '../example/route.json'

export const { areas, grid } = plan
export { route }
export const { campaigns: [campaign], deployments: [results, scenario], mobile_units: units } = plan.demo

const reached = new Set(results.selected_sites.flatMap(({ new_area_ids: ids }) => ids))
const groups = {
  served: areas.filter((area) => area.has_access),
  without: areas.filter((area) => !area.has_access),
  gains: areas.filter((area) => !area.has_access && reached.has(area.id)),
  none: areas.filter((area) => !area.has_access && !reached.has(area.id)),
}
const sum = (list) => list.reduce((total, { population }) => total + population, 0)
// how many areas each group has, and how many people live in them
export const areaCount = Object.fromEntries(Object.entries(groups).map(([kind, list]) => [kind, list.length]))
export const peopleIn = Object.fromEntries(Object.entries(groups).map(([kind, list]) => [kind, sum(list)]))

// like 1,500
export const count = (n) => n.toLocaleString('en-US')
// the text of an element, with plain spaces
export const words = (element) => element.textContent.replaceAll(' ', ' ')
