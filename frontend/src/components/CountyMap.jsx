import { useEffect, useRef } from 'react'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'

// the streets behind the dots. the map works without them too
export const STREETS_URL = 'https://tile.openstreetmap.org/{z}/{x}/{y}.png'
export const STREETS_CREDIT =
  '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
const MAX_ZOOM = 19
const NUMBER_SIZE = 24
// in pixels, so the dots at the edge aren't cut off
const PADDING = [20, 20]

// a dot has a kind (its css class, which gives its color), a location, a label
// to show on hover, and a radius in pixels or a number to show instead
function draw({ kind, location, label, radius, number }) {
  // geojson has the longitude first, leaflet the latitude
  const [lon, lat] = location.coordinates
  const mark = number
    ? L.marker([lat, lon], {
      icon: L.divIcon({ className: kind, html: String(number), iconSize: [NUMBER_SIZE, NUMBER_SIZE] }),
    })
    : L.circleMarker([lat, lon], { radius, className: `dot ${kind}` })
  // leaflet takes text as html, and anyone can name a site
  const text = document.createElement('span')
  text.textContent = label
  return mark.bindTooltip(text)
}

// a map of these dots, the first at the bottom. it moves to them when place
// changes, and stays where it is when only the dots do
function CountyMap({ place, dots }) {
  const box = useRef(null)
  const map = useRef(null)
  const layer = useRef(null)
  const shownPlace = useRef(null)

  useEffect(() => {
    // leaflet 1.9 fails if the page closes during a zoom animation
    map.current = L.map(box.current, { zoomAnimation: false })
    L.tileLayer(STREETS_URL, { attribution: STREETS_CREDIT, maxZoom: MAX_ZOOM }).addTo(map.current)
    layer.current = L.layerGroup().addTo(map.current)
    return () => {
      map.current.remove()
      shownPlace.current = null
    }
  }, [])

  useEffect(() => {
    layer.current.clearLayers()
    const marks = dots.map(draw)
    if (marks.length > 0 && shownPlace.current !== place) {
      const bounds = L.latLngBounds(marks.map((mark) => mark.getLatLng()))
      map.current.fitBounds(bounds, { padding: PADDING })
      shownPlace.current = place
    }
    for (const mark of marks) {
      layer.current.addLayer(mark)
    }
  }, [place, dots])

  return <div className="map" ref={box} />
}

export default CountyMap
