import { fireEvent, render, screen } from '@testing-library/react'
import L from 'leaflet'
import { afterEach, expect, test, vi } from 'vitest'
import { Square } from '../marks.js'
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

test('draws each dot in its place, with its look', () => {
  const add = vi.spyOn(L.LayerGroup.prototype, 'addLayer')
  const { container } = render(<CountyMap place="1" dots={DOTS} />)
  const marks = add.mock.calls.map(([mark]) => mark)
  expect(marks.map((mark) => mark.getLatLng()).map(({ lat, lng }) => [lng, lat])).toEqual(
    DOTS.map(({ location: { coordinates } }) => coordinates))
  // people are circles, places are squares
  expect(marks.map((mark) => mark.constructor)).toEqual([L.CircleMarker, Square, L.Marker])
  expect([...container.querySelectorAll('path.dot')].map((path) => path.classList[1]))
    .toEqual(['served', 'vaccination'])
  expect(marks.slice(0, 2).map((mark) => mark.getRadius())).toEqual([9, 4])
  expect(container.querySelector('.chosen').textContent).toBe('1')
})

test('shows a label on hover, as plain text', () => {
  const { container } = render(<CountyMap place="1" dots={DOTS} />)
  fireEvent.mouseOver(container.querySelector('path.vaccination'))
  // a name from the backend never becomes part of the page
  expect(container.querySelector('.leaflet-tooltip').textContent).toBe(DOTS[1].label)
})

test('credits openstreetmap and uses its streets', () => {
  const tiles = vi.spyOn(L.TileLayer.prototype, 'initialize')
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

test('the wheel only zooms while the map has the focus', () => {
  const maps = vi.spyOn(L, 'map')
  render(<CountyMap place="1" dots={DOTS} label="Broome County" />)
  const wheel = maps.mock.results[0].value.scrollWheelZoom
  expect(wheel.enabled()).toBe(false)
  const box = screen.getByRole('application', { name: 'Map of Broome County' })
  box.focus()
  expect(wheel.enabled()).toBe(true)
  box.blur()
  expect(wheel.enabled()).toBe(false)
})

test('the marks are no stops for the keyboard, and hidden from screen readers', () => {
  const listen = vi.spyOn(EventTarget.prototype, 'addEventListener')
  const { container } = render(<CountyMap place="1" dots={DOTS} />)
  expect(container.querySelectorAll('[tabindex]')).toHaveLength(1)
  // in chrome, a shape that listens for the focus is one too
  const listening = listen.mock.contexts.filter((_, i) => listen.mock.calls[i][0] === 'focus')
  expect(listening.filter((target) => target instanceof SVGElement)).toEqual([])
  for (const mark of container.querySelectorAll('path.dot, .chosen')) {
    expect(mark.closest('[aria-hidden="true"]')).toBeTruthy()
  }
})

// jsdom has no sizes
function giveSize() {
  vi.spyOn(HTMLElement.prototype, 'clientWidth', 'get').mockReturnValue(600)
  vi.spyOn(HTMLElement.prototype, 'clientHeight', 'get').mockReturnValue(400)
}

test('a press counts for the nearest mark, if one is close', () => {
  giveSize()
  const maps = vi.spyOn(L, 'map')
  const onPick = vi.fn()
  const dots = DOTS.map((dot, i) => ({ ...dot, key: `dot-${i}` }))
  // on top of the first, and smaller
  const onTop = { ...dots[1], key: 'on top', location: dots[0].location }
  render(<CountyMap place="1" dots={[...dots, onTop]} onPick={onPick} />)
  const map = maps.mock.results[0].value
  const press = ({ location: { coordinates: [lon, lat] } }, x, y = 0) => {
    const at = map.latLngToContainerPoint([lat, lon])
    fireEvent.click(screen.getByRole('application'), { clientX: at.x + x, clientY: at.y + y })
    return onPick.mock.lastCall[0]
  }
  expect(press(dots[1], 0)).toBe('dot-1')
  // 15 pixels beside its edge, and then too far away
  expect(press(dots[1], dots[1].radius + 15)).toBe('dot-1')
  expect(press(dots[1], dots[1].radius + 30)).toBeNull()
  expect(press(dots[2], 0)).toBe('dot-2')
  // where two lie on each other, it's the upper one, and beside it the lower one
  expect(press(dots[0], 2)).toBe('on top')
  expect(press(dots[0], 7)).toBe('dot-0')
})

test('a press on a small mark counts where it was, not in the middle of the mark', () => {
  giveSize()
  const maps = vi.spyOn(L, 'map')
  const onPick = vi.fn()
  // a site on top of the middle of a small area
  const dots = [{ ...DOTS[0], key: 'area' }, { ...DOTS[1], key: 'site', location: DOTS[0].location }]
  const { container } = render(<CountyMap place="1" dots={[...dots, DOTS[2]]} onPick={onPick} />)
  const { coordinates: [lon, lat] } = DOTS[0].location
  const at = maps.mock.results[0].value.latLngToContainerPoint([lat, lon])
  fireEvent.click(container.querySelector('path.served'), { clientX: at.x + 7, clientY: at.y })
  expect(onPick.mock.calls).toEqual([['area']])
})

const GRID = { step: 10, cols: 2, rows: 2, width: 0.12, height: 0.09, west: -75.92, north: 42.32 }

test('with squares, it can be zoomed and moved without dragging, and shown as a whole again', () => {
  giveSize()
  const { container } = render(<CountyMap place="1" dots={DOTS} grid={GRID} label="Broome County" radius={5} />)
  const names = () => [...container.querySelectorAll('.edge text')].map((text) => text.textContent)
  const buttons = () => screen.getAllByRole('button').map((button) => button.getAttribute('aria-label') ?? button.textContent)
  const press = (name) => fireEvent.click(screen.getByRole('button', { name }))
  expect(names()).toEqual(['A', 'B', '1', '2'])
  expect(buttons()).toEqual(['Zoom in', 'Zoom out'])
  press('Zoom in')
  press('Zoom in')
  expect(buttons()).toEqual(['Zoom in', 'Zoom out', 'Show all of Broome County',
    'Move the map north', 'Move the map east', 'Move the map south', 'Move the map west'])
  press('Show all of Broome County')
  expect(buttons()).toEqual(['Zoom in', 'Zoom out'])
  expect(names()).toEqual(['A', 'B', '1', '2'])
  // its button is gone
  expect(document.activeElement).toBe(screen.getByRole('application'))
})

test('shows how far a site at the picked place reaches', () => {
  giveSize()
  const circle = vi.spyOn(L, 'circle')
  const { container, rerender } = render(<CountyMap place="1" dots={DOTS.map((dot) => ({ ...dot, key: dot.kind }))} radius={5} picked="served" />)
  expect(circle.mock.calls[0][1].radius).toBe(5000) // in meters
  expect(container.querySelectorAll('.picked')).toHaveLength(1)
  rerender(<CountyMap place="1" dots={DOTS} radius={5} picked={null} />)
  expect(container.querySelector('.picked, .reach')).toBeNull()
})
