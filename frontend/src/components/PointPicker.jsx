import { Suspense, lazy } from 'react'
import ErrorPage from './ErrorPage.jsx'
import MapFrame from './MapFrame.jsx'
import Message from './Message.jsx'

export const PICKER_NAME = 'Map to pick the place'
const DESCRIPTION = 'Arrow keys move the map, plus and minus zoom. The button below it sets the place to the middle.'
export const NO_PICKER_MSG = "The map couldn't be loaded. The two boxes work without it."
export const POINT_LABEL = 'The place'
// the whole state, latitude first as leaflet wants it
const STATE = [[40.49, -79.77], [45.02, -71.85]]
const CLOSE = 14 // the zoom a set place opens at
const SIZE = 6 // half of its square, in pixels
const NOWHERE = []

// leaflet is as big as the rest of the app, and only a form with a place needs it here
const CountyMap = lazy(() => import('./CountyMap.jsx'))

// about 10 cm, more than anyone can point at
const six = (n) => Number(n.toFixed(6))

// a map to set a place on, by a press or with the button below it. value is [lon, lat] or null, around
// has the points to show while there's none, and onChange gets the new [lon, lat]
function PointPicker({ value, around = NOWHERE, onChange }) {
  const start = value ? { center: [value[1], value[0]], zoom: CLOSE }
    // one place alone isn't shown closer than a set one
    : { bounds: around.length > 0 ? around.map(({ coordinates: [lon, lat] }) => [lat, lon]) : STATE, zoom: CLOSE }
  const dots = value
    ? [{ key: 'point', kind: 'point', location: { type: 'Point', coordinates: value }, radius: SIZE, label: POINT_LABEL }]
    : NOWHERE
  return (
    <div className="point-picker">
      <ErrorPage instead={<Message error>{NO_PICKER_MSG}</Message>}>
        {/* an empty frame, since the page has only one text that's waiting */}
        <Suspense fallback={<MapFrame across={NOWHERE} down={NOWHERE} />}>
          <CountyMap
            place={around}
            dots={dots}
            start={start}
            name={PICKER_NAME}
            description={DESCRIPTION}
            onPoint={(point) => onChange(point.map(six))}
          />
        </Suspense>
      </ErrorPage>
    </div>
  )
}

export default PointPicker
