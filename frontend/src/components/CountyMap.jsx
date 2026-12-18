import { useEffect, useId, useRef, useState } from 'react'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import '../styles/map.css'
import { NUMBER_SIZE, ROOM, insideRadius } from '../dots.js'
import { formatRadius } from '../format.js'
import { LETTERS } from '../grid.js'
import { GrayStreets, Square } from '../marks.js'
import { COPYRIGHT, STREETS_URL } from '../streets.js'
import useMedia, { PHONE } from '../useMedia.js'
import MapButtons from './MapButtons.jsx'
import MapFrame from './MapFrame.jsx'

// the streets behind the dots. the map works without them too
export { STREETS_URL }
export const STREETS_CREDIT =
  `&copy; <a href="${COPYRIGHT}">OpenStreetMap</a> contributors`
const DESCRIPTION = 'Arrow keys move the map, plus and minus zoom. The list after it has the same areas in words.'
export const MIDDLE_BUTTON = 'Set it to the middle of the map'
const MIN_ZOOM = 6
const MAX_ZOOM = 19
// in pixels, around dots without squares
const PADDING = [20, 20]
const REACH = 22 // how far from a mark a press still counts for it
const SMALLEST_NAME = 24 // a square with less in view has no name there
const CORNER = 12 // no tick this close to a corner
const MARGIN = 40 // around a picked mark
const DETAILS = 360 // how far the details reach over the map, from its left side
const LONG = 20 // squares. the lines go on beyond the county
const SCALE = { least: 12, most: 60 } // in pixels, the most only on a phone. elsewhere it's half the map
const PLACES = ['vaccination', 'candidate', 'point']

// geojson has the longitude first, leaflet the latitude
const latLng = ({ coordinates: [lon, lat] }) => [lat, lon]

// a dot has a kind (its css class, which gives its color), a location, a label
// to show on hover, and a radius in pixels or a number to show instead
function draw({ kind, location, label, radius, number }) {
  const mark = number
    ? L.marker(latLng(location), {
      icon: L.divIcon({ className: kind, html: String(number), iconSize: [NUMBER_SIZE, NUMBER_SIZE] }),
      keyboard: false, bubblingMouseEvents: true,
    })
    : new (PLACES.includes(kind) ? Square : L.CircleMarker)(latLng(location), { radius, className: `dot ${kind}` })
  // leaflet takes text as html, and anyone can name a site
  const text = document.createElement('span')
  text.textContent = label
  return mark.bindTooltip(text)
}

// the squares' lines, one under the other
function drawLines({ west, north, width, height, cols, rows }) {
  const lats = [north + LONG * height, north - (rows + LONG) * height]
  const lons = [west - LONG * width, west + (cols + LONG) * width]
  return L.polyline([
    ...Array.from({ length: cols + 1 }, (_, i) => lats.map((lat) => [lat, west + i * width])),
    ...Array.from({ length: rows + 1 }, (_, i) => lons.map((lon) => [north - i * height, lon])),
  ], { pane: 'squares', className: 'square-line', interactive: false })
}

// the part of each square that's in view, between these lines, in a map of this size
function pieces(lines, size, names) {
  const inside = (at) => (at < CORNER ? 0 : at > size - CORNER ? size : at)
  return lines.slice(1).map((to, i) => [Math.max(0, lines[i]), Math.min(size, to), names[i]])
    .filter(([from, to]) => to > from)
    .map(([from, to, name]) => ({
      from: inside(from) / size, to: inside(to) / size, text: to - from < SMALLEST_NAME ? '' : name }))
}

const NOTHING_SEEN = { across: [], down: [], whole: true, more: {}, scale: 0, closer: true, farther: true }

// what's in view now. free is how much of the right side something else covers
function look(map, { grid, radius, phone }, free) {
  const { x: width, y: height } = map.getSize()
  const zoom = { closer: map.getZoom() < MAX_ZOOM, farther: map.getZoom() > MIN_ZOOM }
  if (!grid || !width) {
    return { ...NOTHING_SEEN, ...zoom }
  }
  const at = (lat, lon) => map.latLngToContainerPoint([lat, lon])
  const xs = Array.from({ length: grid.cols + 1 }, (_, i) => at(grid.north, grid.west + i * grid.width).x)
  const ys = Array.from({ length: grid.rows + 1 }, (_, i) => at(grid.north - i * grid.height, grid.west).y)
  const more = {
    north: ys[0] < -1, south: ys.at(-1) > height + 1, west: xs[0] < -1, east: xs.at(-1) > width - free + 1 }
  // as long as the radius
  const scale = radius / grid.step * (xs[1] - xs[0])
  return {
    ...zoom,
    across: pieces(xs, width, LETTERS),
    down: pieces(ys, height, ys.map((_, i) => String(i + 1))),
    more,
    whole: !Object.values(more).includes(true),
    scale: scale < SCALE.least || scale > (phone ? SCALE.most : width / 2) ? 0 : scale,
  }
}

// a county's map: these dots, the first at the bottom, over the gray streets. it moves to a new place,
// and stays where it is when only the dots change. label is the place's name, radius how far a site
// reaches, in km, and picked the key of the dot that's picked. onPick gets the key of another, or null.
// with onPoint, a press gives its point instead, [lon, lat], and so does a button for the middle. start
// is where to look at a new place instead of the dots: { center, zoom } or { bounds } with zoom as the
// closest, latitude first
function CountyMap({
  place, dots, grid = null, label = '', radius = 0, picked = null, onPick, onPoint, start,
  name = `Map of ${label}`, description = DESCRIPTION,
}) {
  const id = useId()
  const box = useRef(null)
  const map = useRef(null)
  const layer = useRef(null)
  const marks = useRef(new Map())
  const shownPlace = useRef(null)
  // what the events of the map need of the latest render
  const now = useRef({})
  // the button that was pressed last, which can go away
  const pressed = useRef(null)
  const [view, setView] = useState(NOTHING_SEEN)
  const phone = useMedia(PHONE)

  useEffect(() => {
    now.current = { dots, grid, radius, phone, onPick, onPoint, view }
  })

  // a length from the css. asked of the map, since it can still move for a moment when react has let go of
  // the box
  const css = (name) => parseFloat(getComputedStyle(map.current.getContainer()).getPropertyValue(name)) || 0
  // how much of the map's right side the answer covers
  const free = () => css('--free-right')

  function showAll() {
    const { west, north, width, height, cols, rows } = now.current.grid
    map.current.fitBounds([[north - rows * height, west], [north, west + cols * width]], {
      paddingTopLeft: [ROOM.near, ROOM.near], paddingBottomRight: [ROOM.far + free(), ROOM.far], animate: false,
    })
  }

  useEffect(() => {
    const still = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    map.current = L.map(box.current, {
      // leaflet 1.9 fails if the page closes during a zoom animation
      zoomAnimation: false, fadeAnimation: !still, inertia: !still, zoomControl: false, zoomSnap: 0.25,
      minZoom: MIN_ZOOM, maxZoom: MAX_ZOOM,
      // one finger scrolls the page, and two move the map
      dragging: !window.matchMedia('(pointer: coarse)').matches,
      // only while the map has the focus, or it would catch everyone who scrolls the page
      scrollWheelZoom: false,
      // resize() does that
      trackResize: false,
    })
    const shown = map.current
    shown.attributionControl.setPrefix(false)
    new GrayStreets(STREETS_URL, { attribution: STREETS_CREDIT, maxZoom: MAX_ZOOM }).addTo(shown)
    // above the streets, below the dots
    shown.createPane('squares').style.zIndex = 300
    // the same is in the list, in words
    for (const pane of ['overlayPane', 'markerPane', 'squares']) {
      shown.getPane(pane).ariaHidden = 'true'
    }
    layer.current = L.layerGroup().addTo(shown)
    shown.on('focus', () => shown.scrollWheelZoom.enable())
    shown.on('blur', () => shown.scrollWheelZoom.disable())
    if (still) {
      const { panBy } = shown
      shown.panBy = (offset, options) => panBy.call(shown, offset, { ...options, animate: false })
    }
    const see = () => setView(look(shown, now.current, free()))
    shown.on('move zoomend', see)
    // around the middle of the part that's free. leaflet would take the one of the whole map
    shown.keyboard._zoomKeys = {}
    shown.on('keydown', ({ originalEvent: { key } }) => {
      if ('+=-_'.includes(key)) {
        zoom('+='.includes(key) ? 1 : -1)
      }
    })
    // a county that was in view as a whole stays so in a map of another size
    const resize = () => {
      const { clientWidth, clientHeight } = shown.getContainer()
      // a phone's window also changes when its address bar goes away
      if (shown.getSize().equals([clientWidth, clientHeight])) {
        return
      }
      const all = now.current.grid && now.current.view.whole
      shown.invalidateSize({ animate: false, pan: !all })
      if (all) {
        showAll()
      }
      see()
    }
    window.addEventListener('resize', resize)
    // a press counts for the nearest mark, so that nobody has to hit a small one
    shown.on('click', ({ originalEvent }) => {
      if (now.current.onPoint) {
        // not while its form is off
        if (shown.getContainer().closest('fieldset:disabled')) {
          return
        }
        const { lat, lng } = shown.mouseEventToLatLng(originalEvent)
        now.current.onPoint([lng, lat])
        return
      }
      // leaflet's own point is the middle of the mark that was hit
      const point = shown.mouseEventToContainerPoint(originalEvent)
      let nearest = null
      let least = REACH
      for (const { key, location, radius: size = NUMBER_SIZE / 2 } of now.current.dots) {
        const away = Math.max(0, shown.latLngToContainerPoint(latLng(location)).distanceTo(point) - size)
        // the later ones lie on top
        if (away <= least) {
          nearest = key
          least = away
        }
      }
      now.current.onPick?.(nearest)
    })
    return () => {
      window.removeEventListener('resize', resize)
      shown.remove()
      shownPlace.current = null
    }
  }, [])

  // the squares of another county, or the first ones
  useEffect(() => {
    if (!grid) {
      return undefined
    }
    const lines = drawLines(grid).addTo(map.current)
    return () => lines.remove()
  }, [grid])

  useEffect(() => {
    layer.current.clearLayers()
    const drawn = dots.map(draw)
    marks.current = new Map(drawn.map((mark, i) => [dots[i].key, mark]))
    if ((drawn.length > 0 || start) && shownPlace.current !== place) {
      shownPlace.current = place
      if (start?.center) {
        map.current.setView(start.center, start.zoom, { animate: false })
      } else if (start) {
        map.current.fitBounds(start.bounds, { padding: PADDING, maxZoom: start.zoom })
      } else if (grid) {
        showAll()
      } else {
        map.current.fitBounds(L.latLngBounds(drawn.map((mark) => mark.getLatLng())), { padding: PADDING })
      }
    }
    dots.forEach(({ kind, location, radius: size }, i) => {
      layer.current.addLayer(drawn[i])
      if (kind === 'gains') {
        layer.current.addLayer(L.circleMarker(latLng(location), {
          radius: insideRadius(size), className: 'gains-in', interactive: false }))
      }
    })
  }, [place, dots, grid, start])

  useEffect(() => {
    setView(look(map.current, now.current, free()))
  }, [grid, radius, phone])

  // the picked one, and how far a site there reaches
  useEffect(() => {
    const mark = picked && marks.current.get(picked)
    if (!mark) {
      return undefined
    }
    mark.getElement().classList.add('picked')
    const reach = L.circle(mark.getLatLng(), {
      radius: radius * 1000, pane: 'squares', className: 'reach', interactive: false }).addTo(map.current)
    return () => {
      mark.getElement()?.classList.remove('picked')
      reach.remove()
    }
  }, [dots, picked, radius])

  // it can be out of view, or under its own details
  useEffect(() => {
    const at = picked && marks.current.get(picked)?.getLatLng()
    if (at) {
      const under = map.current.latLngToContainerPoint(at).x < DETAILS ? css('--details') : 0
      map.current.panInside(at, {
        paddingTopLeft: [MARGIN, MARGIN], paddingBottomRight: [MARGIN + free(), MARGIN + under] })
    }
  }, [picked])

  // the focus goes to the map if its button is gone or off
  useEffect(() => {
    const button = pressed.current
    if (button && (!button.isConnected || button.disabled)) {
      pressed.current = null
      if ([button, document.body].includes(document.activeElement)) {
        box.current.focus({ preventScroll: true })
      }
    }
  }, [view])

  function zoom(by) {
    pressed.current = document.activeElement
    const { x, y } = map.current.getSize()
    // a point in pixels. an array would be a latitude and longitude
    map.current.setZoomAround(L.point((x - free()) / 2, y / 2), Math.round(map.current.getZoom() + by), { animate: false })
  }

  function move(side) {
    pressed.current = document.activeElement
    const { x, y } = map.current.getSize()
    map.current.panBy({
      north: [0, -y / 2], south: [0, y / 2], west: [-(x - free()) / 2, 0], east: [(x - free()) / 2, 0] }[side])
  }

  function middle() {
    const { lat, lng } = map.current.getCenter()
    onPoint([lng, lat])
  }

  function whole() {
    showAll()
    // the button goes away
    box.current.focus()
  }

  return (
    <>
      <MapFrame across={view.across} down={view.down}>
        <div
          ref={box}
          className="map"
          role="application"
          aria-label={name}
          aria-describedby={id}
        />
        <p id={id} hidden>{description}</p>
        {view.scale > 0 && (
          <div className="scale" aria-hidden="true">
            <svg width={view.scale} height="10">
              <path d={`M.75 1v8.25h${view.scale - 1.5}V1M${view.scale / 2} 4v5`} />
            </svg>
            {formatRadius(radius)}
          </div>
        )}
        <MapButtons view={view} label={label} onZoom={zoom} onWhole={whole} onMove={move} />
      </MapFrame>
      {onPoint && <button type="button" className="middle" onClick={middle}>{MIDDLE_BUTTON}</button>}
    </>
  )
}

export default CountyMap
