import { useMemo, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { KM_A_DEGREE } from '../grid.js'
import { countyPath } from '../pages.js'
import { COPYRIGHT, tilesFor } from '../streets.js'
import useMedia, { PHONE } from '../useMedia.js'
import { COUNTY_LABEL } from './CountyPicker.jsx'

export const OPEN_BUTTON = 'Open the map of this county'

const WIDTH = 560
const ROOM = 40 // around the dots, for the names at the edge
const SMALLEST = 2.6
const YELLOW = { phone: 9, else: 5 } // the least for the one that's pointed at. on a phone, all of it is smaller
// a name in pixels, so that it fits its room with bigger text too: the list has it as well, and grows. a
// letter is at most this wide
const SIZE = 14
const LETTER = 8.4
const HIGH = 16
const GAP = 3
const GRAY = 'key-map-gray' // the filter that takes the color out of the streets

const sizeOf = ({ population }) => Math.max(SMALLEST, Math.sqrt(population) / 130)
const apart = (a, b) => a.left >= b.right || a.right <= b.left || a.top >= b.bottom || a.bottom <= b.top

// the counties as dots on a flat map, with their names beside them where there's room. the biggest ones
// choose first. behind them the real map, whose pictures lie in the same straight lines of longitude and
// latitude as the dots
function draw(counties) {
  const lons = counties.map(({ location }) => location.coordinates[0])
  const lats = counties.map(({ location }) => location.coordinates[1])
  const [west, east] = [Math.min(...lons), Math.max(...lons)]
  const [south, north] = [Math.min(...lats), Math.max(...lats)]
  const narrower = Math.cos((south + north) / 2 * Math.PI / 180)
  const scale = (WIDTH - 2 * ROOM) / ((east - west) * narrower)
  const height = (north - south) * scale + 2 * ROOM
  const dots = counties.map((county) => ({
    ...county,
    r: sizeOf(county),
    x: ROOM + (county.location.coordinates[0] - west) * narrower * scale,
    y: ROOM + (north - county.location.coordinates[1]) * scale,
  }))
  const taken = dots.map(({ x, y, r }) => ({ left: x - r, right: x + r, top: y - r, bottom: y + r }))
  for (const dot of dots.toSorted((a, b) => b.population - a.population)) {
    const { x, y, r, name } = dot
    const wide = name.length * LETTER
    const away = Math.max(r, YELLOW.else) + GAP // also once it's yellow
    // right of it, left of it, above, below
    const label = [
      { anchor: 'start', at: x + away, left: x + away, top: y - HIGH / 2 },
      { anchor: 'end', at: x - away, left: x - away - wide, top: y - HIGH / 2 },
      { anchor: 'middle', at: x, left: x - wide / 2, top: y - away - HIGH },
      { anchor: 'middle', at: x, left: x - wide / 2, top: y + away },
    ].map((side) => ({ ...side, right: side.left + wide, bottom: side.top + HIGH }))
      .find((box) => box.left >= 0 && box.right <= WIDTH && box.top >= 0 && box.bottom <= height
        && taken.every((other) => apart(box, other)))
    if (label) {
      taken.push(label)
      dot.label = label
    }
  }
  const tiles = tilesFor(
    { west, north, width: 1 / (narrower * scale), height: 1 / scale, step: KM_A_DEGREE / scale },
    { square: 1, left: ROOM, top: ROOM, width: WIDTH, height },
  )
  return { dots, height, tiles }
}

// leads to the map of any county: a map of all of them, and their names. a name and its dot belong
// together. on a phone, where a dot is too small to hit, there's a box to pick from
function KeyMap({ counties }) {
  const navigate = useNavigate()
  const phone = useMedia(PHONE)
  const [pointed, setPointed] = useState(null)
  const [picked, setPicked] = useState(counties[0].fips)
  const { dots, height, tiles } = useMemo(() => draw(counties), [counties])
  const yellow = phone ? picked : pointed
  const point = (fips) => {
    const [on, off] = [() => setPointed(fips), () => setPointed(null)]
    return { onMouseEnter: on, onMouseLeave: off, onFocus: on, onBlur: off }
  }

  return (
    <div className="key-map">
      <figure>
        {/* the list has the same links, so this is only for the mouse */}
        <svg viewBox={`0 0 ${WIDTH} ${height}`} fontSize={SIZE} aria-hidden="true">
          <defs>
            <filter id={GRAY}>
              <feColorMatrix type="saturate" values="0" />
            </filter>
          </defs>
          <g className="streets" filter={`url(#${GRAY})`}>
            {tiles.map(({ url, left, top, width, height: high }) => (
              <image key={url} href={url} x={left} y={top} width={width} height={high} preserveAspectRatio="none" />
            ))}
          </g>
          <rect className="ground" width={WIDTH} height={height} />
          {dots.map(({ fips, x, y, r }) => (
            <circle
              key={fips}
              className={fips === yellow ? 'county pointed' : 'county'}
              cx={x}
              cy={y}
              r={fips === yellow ? Math.max(r, phone ? YELLOW.phone : YELLOW.else) : r}
              onClick={() => (phone ? setPicked(fips) : navigate(countyPath(fips)))}
              {...point(fips)}
            />
          ))}
          {!phone && dots.map(({ fips, name, label }) => label && (
            <text key={fips} className={fips === yellow ? 'pointed' : undefined} x={label.at} y={label.bottom - 4} textAnchor={label.anchor}>
              {name}
            </text>
          ))}
        </svg>
        <figcaption>© <a href={COPYRIGHT}>OpenStreetMap</a> contributors</figcaption>
      </figure>
      {phone ? (
        <form
          onSubmit={(event) => {
            event.preventDefault()
            navigate(countyPath(picked))
          }}
        >
          <label>
            {COUNTY_LABEL}
            <select value={picked} onChange={(e) => setPicked(e.target.value)}>
              {counties.map(({ fips, name }) => <option key={fips} value={fips}>{name}</option>)}
            </select>
          </label>
          <button type="submit">{OPEN_BUTTON}</button>
        </form>
      ) : (
        <ul>
          {counties.map(({ fips, name }) => (
            <li key={fips}>
              <Link className={fips === yellow ? 'pointed' : undefined} to={countyPath(fips)} {...point(fips)}>{name}</Link>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}

export default KeyMap
