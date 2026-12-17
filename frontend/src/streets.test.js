import { render } from '@testing-library/react'
import { createElement } from 'react'
import { expect, test } from 'vitest'
import DotMap from './components/DotMap.jsx'
import { ROOM } from './dots.js'
import { areas, gaining, grid, stops } from './example/example.js'
import { STREETS_URL, tilesFor } from './streets.js'

const { near: NEAR, far: FAR } = ROOM

function tilesAt(wide) {
  const square = (wide - NEAR - FAR) / grid.cols
  const size = { square, left: NEAR, top: NEAR, width: wide, height: NEAR + FAR + grid.rows * square }
  return { ...size, tiles: tilesFor(grid, size) }
}

// the corner of a picture on the earth, from the rules of openstreetmap's addresses
function corner(url) {
  const [zoom, x, y] = url.match(/\d+/g).map(Number)
  const n = 2 ** zoom
  return { lon: x / n * 360 - 180, lat: Math.atan(Math.sinh(Math.PI * (1 - 2 * y / n))) * 180 / Math.PI }
}

test.each([[640, 9], [480, 9], [358, 4]])('at %s pixels, %s pictures cover the whole map', (wide, count) => {
  const { tiles, width, height } = tilesAt(wide)
  expect(tiles).toHaveLength(count)
  expect(Math.min(...tiles.map(({ left }) => left))).toBeLessThanOrEqual(0)
  expect(Math.min(...tiles.map(({ top }) => top))).toBeLessThanOrEqual(0)
  expect(Math.max(...tiles.map((tile) => tile.left + tile.width))).toBeGreaterThanOrEqual(width)
  expect(Math.max(...tiles.map((tile) => tile.top + tile.height))).toBeGreaterThanOrEqual(height)
  // without a gap between them
  const area = tiles.reduce((sum, tile) => sum + tile.width * tile.height, 0)
  const [right, bottom] = [tiles.at(-1).left + tiles.at(-1).width, tiles.at(-1).top + tiles.at(-1).height]
  expect(area).toBeCloseTo((right - tiles[0].left) * (bottom - tiles[0].top), 3)
})

test('a picture lies where the map has the same point', () => {
  const { container } = render(createElement(DotMap, { grid, areas, stops, gaining, planned: true, label: 'Map' }))
  const numbers = [...container.querySelectorAll('.stop text')].map((text) => ['x', 'y'].map((at) => Number(text.getAttribute(at))))
  // the pixel of a longitude (0) or a latitude (1), from two sites that the map has drawn. over a county
  // the map is as good as flat
  const drawnAt = (axis, degrees) => {
    const [a, b] = [0, 1].map((i) => stops[i].location.coordinates[axis])
    const [from, to] = [0, 1].map((i) => numbers[i][axis])
    return from + (degrees - a) / (b - a) * (to - from)
  }
  const pictures = [...container.querySelectorAll('canvas')]
  const { tiles } = tilesAt(640 - 2 * 1.5) // without the line of the frame
  expect(pictures).toHaveLength(tiles.length)
  tiles.forEach(({ url }, i) => {
    const { lon, lat } = corner(url)
    expect(parseFloat(pictures[i].style.left)).toBeCloseTo(drawnAt(0, lon), 3)
    expect(parseFloat(pictures[i].style.top)).toBeCloseTo(drawnAt(1, lat), 3)
    expect(url.startsWith(STREETS_URL.split('{z}')[0])).toBe(true)
  })
})
