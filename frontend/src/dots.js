// how a county is drawn, the same on the map page and on the maps that can't be moved

const SMALLEST = 4
// the ring of an area that gains access has a circle in it, this much smaller
const INSIDE = 4

// in pixels: around the squares, whose names need room at the top and the left, and a number of a plan
export const ROOM = { near: 28, far: 8 }
export const NUMBER_SIZE = 24

// in pixels, so that the size of the circle goes with its people. a bit smaller on a phone
export const areaRadius = (people, phone) => Math.max(SMALLEST, Math.sqrt(people) / (phone ? 6.5 : 5.5))
export const insideRadius = (radius) => Math.max(1, radius - INSIDE)

// which of a plan's sites gives each area access, by the area's id
export function sitesOfAreas(results) {
  return new Map((results?.selected_sites ?? []).flatMap(
    ({ new_area_ids: ids }, i) => ids.map((id) => [id, i + 1])))
}

export function kindOf({ id, has_access: hasAccess }, gaining) {
  return hasAccess ? 'served' : gaining.has(id) ? 'gains' : 'none'
}

// how many areas of each kind there are, and how many people live in them
export function countPeople(areas, gaining) {
  const found = { areas: { none: 0, gains: 0, served: 0 }, people: { none: 0, gains: 0, served: 0 } }
  for (const area of areas) {
    const kind = kindOf(area, gaining)
    found.areas[kind] += 1
    found.people[kind] += area.population
  }
  return found
}
