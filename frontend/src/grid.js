// a county's squares. they have the same size and the same names for everyone who looks at it
export const STEPS = [1, 2, 5, 10, 20, 50] // km
export const MOST = 8 // squares a side
const FAR = 15 // km. places farther than this from every area are mostly listed under the wrong county
export const KM_A_DEGREE = 111.32
export const LETTERS = 'ABCDEFGH'
const rad = (degrees) => degrees * Math.PI / 180

export function distanceKm([lon1, lat1], [lon2, lat2]) {
  const h = Math.sin(rad(lat2 - lat1) / 2) ** 2
    + Math.cos(rad(lat1)) * Math.cos(rad(lat2)) * Math.sin(rad(lon2 - lon1) / 2) ** 2
  return 2 * 6371 * Math.asin(Math.sqrt(h))
}

export function makeGrid(areas, places) {
  if (areas.length === 0) return null
  const homes = areas.map((area) => area.location.coordinates)
  // not a person's own sites, or their squares would differ from everyone else's
  const near = places.filter(({ owner }) => !owner).map((place) => place.location.coordinates)
    .filter((point) => homes.some((home) => distanceKm(home, point) <= FAR))
  const lons = [...homes, ...near].map(([lon]) => lon)
  const lats = [...homes, ...near].map(([, lat]) => lat)
  const middle = [(Math.min(...lons) + Math.max(...lons)) / 2, (Math.min(...lats) + Math.max(...lats)) / 2]
  const perLon = KM_A_DEGREE * Math.cos(rad(middle[1]))
  const wide = (Math.max(...lons) - Math.min(...lons)) * perLon
  const high = (Math.max(...lats) - Math.min(...lats)) * KM_A_DEGREE
  const step = STEPS.find((km) => Math.max(wide, high) / km <= MOST - 0.5)
  const [cols, rows] = [Math.ceil(wide / step + 0.4), Math.ceil(high / step + 0.4)]
  const [width, height] = [step / perLon, step / KM_A_DEGREE] // of a square, in degrees
  return { step, cols, rows, width, height, west: middle[0] - cols * width / 2, north: middle[1] + rows * height / 2 }
}

// like C4, or nothing outside the grid
export function squareOf(grid, { coordinates: [lon, lat] }) {
  if (!grid) return ''
  const [col, row] = [Math.floor((lon - grid.west) / grid.width), Math.floor((grid.north - lat) / grid.height)]
  return col >= 0 && col < grid.cols && row >= 0 && row < grid.rows ? `${LETTERS[col]}${row + 1}` : ''
}
