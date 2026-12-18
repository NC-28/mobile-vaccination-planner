import { fireEvent, render, screen } from '@testing-library/react'
import L from 'leaflet'
import { afterEach, expect, test, vi } from 'vitest'
import { SITES_KEY } from '../api/client.js'
import candidatesAnswer from '../testdata/candidateSites.json'
import { noProblems } from '../testdata/axe.js'
import { MIDDLE_BUTTON } from './CountyMap.jsx'
import PointPicker, { PICKER_NAME } from './PointPicker.jsx'

const [LIBRARY, OTHER] = candidatesAnswer[SITES_KEY]
const STATE = [[40.49, -79.77], [45.02, -71.85]]

afterEach(() => {
  vi.restoreAllMocks()
})

// a map in jsdom has no size of its own
function giveSize() {
  vi.spyOn(HTMLElement.prototype, 'clientWidth', 'get').mockReturnValue(600)
  vi.spyOn(HTMLElement.prototype, 'clientHeight', 'get').mockReturnValue(320)
}

// what the map gave is the place, to a tenth of a meter, with six decimals at most
function expectNear(given, [lon, lat]) {
  expect(given).toHaveLength(2)
  expect(Math.abs(given[0] - lon)).toBeLessThan(5e-7)
  expect(Math.abs(given[1] - lat)).toBeLessThan(5e-7)
  for (const n of given) {
    expect(String(n).split('.')[1].length).toBeLessThanOrEqual(6)
  }
}

test('a press on the map sets the place there, with the longitude first', async () => {
  giveSize()
  const maps = vi.spyOn(L, 'map')
  const onChange = vi.fn()
  render(<PointPicker value={null} around={[LIBRARY.location, OTHER.location]} onChange={onChange} />)
  const box = await screen.findByRole('application', { name: PICKER_NAME })
  const map = maps.mock.results[0].value
  const [lon, lat] = LIBRARY.location.coordinates
  // a press lands on a whole pixel
  const at = map.latLngToContainerPoint([lat, lon]).round()
  fireEvent.click(box, { clientX: at.x, clientY: at.y })
  const { lat: y, lng: x } = map.containerPointToLatLng(at)
  expectNear(onChange.mock.lastCall[0], [x, y])
  // and that pixel is the place's
  expect(map.latLngToContainerPoint([y, x]).distanceTo(map.latLngToContainerPoint([lat, lon]))).toBeLessThan(1)
})

test('the button sets the place to the middle of the map', async () => {
  giveSize()
  const onChange = vi.fn()
  render(<PointPicker value={OTHER.location.coordinates} onChange={onChange} />)
  fireEvent.click(await screen.findByRole('button', { name: MIDDLE_BUTTON }))
  expectNear(onChange.mock.lastCall[0], OTHER.location.coordinates)
})

test('opens close to a place that is set, else around the others, else on the whole state', async () => {
  const view = vi.spyOn(L.Map.prototype, 'setView')
  const fit = vi.spyOn(L.Map.prototype, 'fitBounds')
  const [lon, lat] = LIBRARY.location.coordinates
  const { unmount } = render(<PointPicker value={[lon, lat]} onChange={() => {}} />)
  await screen.findByRole('application')
  expect(view.mock.calls[0].slice(0, 2)).toEqual([[lat, lon], 14])
  unmount()
  const second = render(<PointPicker value={null} around={[LIBRARY.location, OTHER.location]} onChange={() => {}} />)
  await screen.findByRole('application')
  expect(fit.mock.lastCall[0]).toEqual([LIBRARY, OTHER].map(({ location: { coordinates: [x, y] } }) => [y, x]))
  second.unmount()
  render(<PointPicker value={null} onChange={() => {}} />)
  await screen.findByRole('application')
  expect(fit.mock.lastCall[0]).toEqual(STATE)
})

test('the place that is set is a square on the map, and axe finds nothing wrong', async () => {
  const { container } = render(<PointPicker value={LIBRARY.location.coordinates} onChange={() => {}} />)
  await screen.findByRole('application')
  expect(container.querySelectorAll('path.dot.point')).toHaveLength(1)
  expect(await noProblems(container)).toEqual([])
})

test('one place alone is shown as close as a set one, not closer', async () => {
  giveSize()
  const maps = vi.spyOn(L, 'map')
  render(<PointPicker value={null} around={[LIBRARY.location]} onChange={() => {}} />)
  await screen.findByRole('application')
  expect(maps.mock.results[0].value.getZoom()).toBe(14)
})

test('a press on the map changes nothing while its form is off', async () => {
  giveSize()
  const onChange = vi.fn()
  render(<fieldset disabled><PointPicker value={null} around={[LIBRARY.location, OTHER.location]} onChange={onChange} /></fieldset>)
  fireEvent.click(await screen.findByRole('application', { name: PICKER_NAME }), { clientX: 300, clientY: 160 })
  expect(onChange).not.toHaveBeenCalled()
})
