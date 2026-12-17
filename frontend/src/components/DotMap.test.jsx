import { act, fireEvent, render } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import { areas, gaining, grid, stops } from '../example/example.js'
import DotMap from './DotMap.jsx'

afterEach(() => {
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

const draw = (props) => render(
  <DotMap grid={grid} areas={areas} stops={stops} gaining={gaining} planned={false} label="Map" {...props} />)
const svg = (container) => container.querySelector('svg')

test('fits its place, also once the window has another size', () => {
  const room = vi.spyOn(HTMLElement.prototype, 'clientWidth', 'get').mockReturnValue(1000)
  const { container } = draw()
  // at most 640 pixels, with a line of 1.5 on each side
  expect(svg(container).getAttribute('width')).toBe('637')
  room.mockReturnValue(358)
  act(() => fireEvent(window, new Event('resize')))
  expect(svg(container).getAttribute('width')).toBe('355')
})

test('a county that is higher than wide is at most 600 pixels high', () => {
  const { container } = draw({ grid: { ...grid, cols: 3, rows: 8 } })
  expect(svg(container).getAttribute('height')).toBe('597')
  expect(Number(svg(container).getAttribute('width'))).toBeLessThan(300)
})

test('with a plan, the bigger circles still lie below the smaller ones', () => {
  const { container } = draw({ planned: true })
  const sizes = [...container.querySelectorAll('.dot')].map((dot) => Number(dot.getAttribute('r')))
  expect(sizes).toEqual(sizes.toSorted((a, b) => b - a))
})

test('a picture of the streets that comes too late breaks nothing', () => {
  const pictures = []
  vi.stubGlobal('Image', class { constructor() { pictures.push(this) } })
  const pen = { drawImage: vi.fn(), fillRect: vi.fn() }
  vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue(pen)
  const { unmount } = draw()
  const arrive = pictures[0].onload
  unmount()
  arrive()
  expect(pen.drawImage).toHaveBeenCalledOnce()
})
