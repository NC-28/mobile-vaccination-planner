import { useEffect, useLayoutEffect, useRef, useState } from 'react'
import { NUMBER_SIZE, ROOM, areaRadius, insideRadius, kindOf } from '../dots.js'
import { LETTERS } from '../grid.js'
import { COPYRIGHT, drawGray, tilesFor } from '../streets.js'
import useMedia, { PHONE } from '../useMedia.js'
import MapFrame from './MapFrame.jsx'

// in pixels
const MOST = { width: 640, height: 600 }
const LINE = 1.5 // of the frame
const PICTURE = 256 // a picture of the streets

// the pieces of the edge, one for each square. the last one ends so close to the corner that it has no tick
function pieces(names, square, whole) {
  return names.map((text, i) => ({
    text,
    from: (ROOM.near + i * square) / whole,
    to: i === names.length - 1 ? 1 : (ROOM.near + (i + 1) * square) / whole,
  }))
}

// one picture of the streets, in gray once it's there
function Street({ url, left, top, width, height }) {
  const canvas = useRef(null)

  useEffect(() => {
    // the canvas itself: react empties the ref before it cleans up, and a picture can arrive in between
    const tile = canvas.current
    const image = new Image()
    image.onload = () => drawGray(tile, image)
    image.src = url
    return () => { image.onload = null }
  }, [url])

  return <canvas ref={canvas} width={PICTURE} height={PICTURE} style={{ left, top, width, height }} />
}

// a county drawn from its own dots, over the streets. it can't be moved, and it needs no leaflet. grid are
// its squares, areas its areas, stops the sites of a plan, and gaining has the areas that get access from
// one. planned shows the plan, and its rings fill in unless it's still. own has the ids of the stops that
// are filled, if not all are: the others are outlines. high is the most it may be high. label says in
// words what's on it
function DotMap({ grid, areas, stops, gaining, planned, still, own, high = MOST.height, label }) {
  const phone = useMedia(PHONE)
  const box = useRef(null)
  const [measured, setRoom] = useState(null)
  const room = measured ?? MOST.width

  useLayoutEffect(() => {
    // 0 in a place without a layout
    const measure = () => setRoom(Math.min(MOST.width, box.current.clientWidth || MOST.width))
    measure()
    window.addEventListener('resize', measure)
    return () => window.removeEventListener('resize', measure)
  }, [])

  const around = ROOM.near + ROOM.far
  const square = Math.min(
    (room - 2 * LINE - around) / grid.cols, (high - 2 * LINE - around) / grid.rows)
  const [width, height] = [around + grid.cols * square, around + grid.rows * square]
  const place = ({ coordinates: [lon, lat] }) => ({
    x: ROOM.near + (lon - grid.west) / grid.width * square,
    y: ROOM.near + (grid.north - lat) / grid.height * square,
  })
  // the biggest at the bottom
  const dots = areas.toSorted((a, b) => b.population - a.population).map((area) => ({
    ...place(area.location), id: area.id, kind: kindOf(area, gaining), r: areaRadius(area.population, phone) }))
  const lines = [
    ...Array.from({ length: grid.cols + 1 }, (_, i) => `M${ROOM.near + i * square} 0V${height}`),
    ...Array.from({ length: grid.rows + 1 }, (_, i) => `M0 ${ROOM.near + i * square}H${width}`),
  ]

  return (
    <div className="dot-map" ref={box}>
      <figure style={{ width: width + 2 * LINE, height: height + 2 * LINE }}>
        <MapFrame
          across={pieces(LETTERS.slice(0, grid.cols).split(''), square, width)}
          down={pieces(Array.from({ length: grid.rows }, (_, i) => String(i + 1)), square, height)}
        >
          <div className="streets" aria-hidden="true">
            {measured && tilesFor(grid, { square, left: ROOM.near, top: ROOM.near, width, height }).map((tile) => (
              <Street key={tile.url} {...tile} />
            ))}
          </div>
          <svg className="dots" width={width} height={height} role="img" aria-label={label}>
            <path className="square-line" d={lines.join('')} />
            {dots.map(({ id, kind, x, y, r }) => (planned && kind === 'gains' ? (
              <g key={id}>
                {!still && <circle className="dot none leaves" cx={x} cy={y} r={r} />}
                <circle className={still ? 'dot gains' : 'dot gains arrives'} cx={x} cy={y} r={r} />
                <circle className={still ? 'gains-in' : 'gains-in grows'} cx={x} cy={y} r={insideRadius(r)} />
              </g>
            ) : (
              <circle key={id} className={`dot ${kind === 'gains' ? 'none' : kind}`} cx={x} cy={y} r={r} />
            )))}
            {planned && stops.map(({ site_id: id, location }, i) => {
              const { x, y } = place(location)
              return (
                <g key={id} className={own && !own.has(id) ? 'stop other' : 'stop'}>
                  <rect x={x - NUMBER_SIZE / 2} y={y - NUMBER_SIZE / 2} width={NUMBER_SIZE} height={NUMBER_SIZE} rx="3" />
                  <text x={x} y={y} dy="5">{i + 1}</text>
                </g>
              )
            })}
          </svg>
        </MapFrame>
        <figcaption>© <a href={COPYRIGHT}>OpenStreetMap</a> contributors</figcaption>
      </figure>
    </div>
  )
}

export default DotMap
