import { fireEvent, render, screen } from '@testing-library/react'
import L from 'leaflet'
import { afterEach, expect, test, vi } from 'vitest'
import CountyMap, { STREETS_URL } from './CountyMap.jsx'

const point = (lon, lat) => ({ type: 'Point', coordinates: [lon, lat] })
const DOTS = [
  { kind: 'served', location: point(-75.9, 42.1), radius: 9, label: 'An area' },
  { kind: 'vaccination', location: point(-75.8, 42.2), radius: 4, label: '<b>Pharmacy</b>' },
  { kind: 'chosen', location: point(-75.7, 42.3), number: 1, label: 'A clinic' },
]

afterEach(() => {
  vi.restoreAllMocks()
})

// the latitude and longitude of each mark, in order
function places(spy) {
  return spy.mock.calls.map(([latLng]) => latLng)
}

test('draws each dot in its place, with its look', () => {
  const circles = vi.spyOn(L, 'circleMarker')
  const markers = vi.spyOn(L, 'marker')
  const { container } = render(<CountyMap place="1" dots={DOTS} />)
  // leaflet takes the latitude first
  expect([...places(circles), ...places(markers)]).toEqual(
    DOTS.map(({ location: { coordinates: [lon, lat] } }) => [lat, lon]))
  expect([...container.querySelectorAll('path.dot')].map((path) => path.classList[1]))
    .toEqual(['served', 'vaccination'])
  expect(circles.mock.calls.map(([, { radius }]) => radius)).toEqual([9, 4])
  expect(container.querySelector('.chosen').textContent).toBe('1')
})

test('shows a label on hover, as plain text', () => {
  const { container } = render(<CountyMap place="1" dots={DOTS} />)
  fireEvent.mouseOver(container.querySelector('path.vaccination'))
  // a name from the backend never becomes part of the page
  expect(container.querySelector('.leaflet-tooltip').textContent).toBe(DOTS[1].label)
})

test('credits openstreetmap and uses its streets', () => {
  const tiles = vi.spyOn(L, 'tileLayer')
  render(<CountyMap place="1" dots={DOTS} />)
  expect(tiles.mock.calls[0][0]).toBe(STREETS_URL)
  expect(screen.getByRole('link', { name: 'OpenStreetMap' }).getAttribute('href'))
    .toBe('https://www.openstreetmap.org/copyright')
})

test('moves to the dots of a new place only', () => {
  const move = vi.spyOn(L.Map.prototype, 'fitBounds')
  const { container, rerender } = render(<CountyMap place="1" dots={[]} />)
  expect(move).not.toHaveBeenCalled()
  rerender(<CountyMap place="1" dots={DOTS} />)
  expect(move).toHaveBeenCalledTimes(1)
  for (const { location: { coordinates: [lon, lat] } } of DOTS) {
    expect(move.mock.calls[0][0].contains([lat, lon])).toBe(true)
  }
  // the same place with other dots, like when a kind is hidden
  rerender(<CountyMap place="1" dots={DOTS.slice(0, 1)} />)
  expect(move).toHaveBeenCalledTimes(1)
  expect(container.querySelectorAll('path.dot')).toHaveLength(1)
  expect(container.querySelector('.chosen')).toBeNull()
  rerender(<CountyMap place="2" dots={DOTS} />)
  expect(move).toHaveBeenCalledTimes(2)
})

// leaflet fails if its map goes away during one
test('has no zoom animation', () => {
  const maps = vi.spyOn(L, 'map')
  render(<CountyMap place="1" dots={DOTS} />)
  expect(maps.mock.results[0].value.options.zoomAnimation).toBe(false)
})

test('cleans up when the page closes', () => {
  const remove = vi.spyOn(L.Map.prototype, 'remove')
  render(<CountyMap place="1" dots={DOTS} />).unmount()
  expect(remove).toHaveBeenCalledTimes(1)
})
