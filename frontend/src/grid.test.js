import { expect, test } from 'vitest'
import { AREAS_KEY, SITES_KEY } from './api/client.js'
import { MOST, STEPS, distanceKm, makeGrid, squareOf } from './grid.js'
import areasAnswer from './testdata/areas.json'
import candidatesAnswer from './testdata/candidateSites.json'
import sitesAnswer from './testdata/vaccinationSites.json'

const AREAS = areasAnswer[AREAS_KEY]
const PLACES = [...sitesAnswer[SITES_KEY], ...candidatesAnswer[SITES_KEY]]
const GRID = makeGrid(AREAS, PLACES)
const squares = (grid, list) => list.map(({ location }) => squareOf(grid, location))

test('every area of a county has a square, from A1 on', () => {
  expect(squares(GRID, AREAS).every((square) => /^[A-H][1-8]$/.test(square))).toBe(true)
  expect(STEPS).toContain(GRID.step)
  expect(Math.max(GRID.cols, GRID.rows)).toBeLessThanOrEqual(MOST)
})

test('letters go east and numbers go south', () => {
  const [lon, lat] = [GRID.west + GRID.width / 2, GRID.north - GRID.height / 2]
  const square = (east, south) => squareOf(GRID, { coordinates: [lon + east * GRID.width, lat - south * GRID.height] })
  expect([square(0, 0), square(2, 0), square(0, 2), square(2, 3)]).toEqual(['A1', 'C1', 'A3', 'C4'])
  // and outside there's none
  expect([square(-1, 0), square(0, -1), square(GRID.cols, 0), square(0, GRID.rows)]).toEqual(['', '', '', ''])
})

test('a square is as wide and as high as its step', () => {
  const corner = [GRID.west, GRID.north - GRID.rows * GRID.height / 2]
  expect(distanceKm(corner, [GRID.west + GRID.width, corner[1]])).toBeCloseTo(GRID.step, 0)
  expect(distanceKm(corner, [GRID.west, corner[1] - GRID.height])).toBeCloseTo(GRID.step, 0)
})

test('what someone added, or a place listed under the wrong county, changes no square', () => {
  const [lon, lat] = AREAS[0].location.coordinates
  const at = (coordinates, more) => ({ location: { type: 'Point', coordinates }, ...more })
  // about 80 km north of everything
  const far = at([lon, lat + 80 / 111])
  const mine = at([GRID.west, GRID.north], { owner: 'planner' })
  expect(makeGrid(AREAS, [...PLACES, far, mine])).toEqual(GRID)
})

test('without areas there are no squares', () => {
  expect(makeGrid([], PLACES)).toBeNull()
  expect(squareOf(null, AREAS[0].location)).toBe('')
})
