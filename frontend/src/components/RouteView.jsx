import { formatDate } from '../dates.js'
import { formatCount, formatKm, formatName, formatTime } from '../format.js'
import { squareOf } from '../grid.js'
import Message from './Message.jsx'
import { StopMark } from './SelectedSitesTable.jsx'
import { Cell, Row, Table } from './Table.jsx'

export const DISTANCES_HINT =
  'Distances are in a straight line from the last stop, or from the base for the first one, without the trip home.'
export const ROUTE_HINT = `Planned with the mobile units and opening hours as they are now. ${DISTANCES_HINT}`
export const NO_VISITS_MSG = 'No visits'
export const NO_UNITS_MSG = 'None of its mobile units can be sent out.'
// the columns of a timetable
const STOP = 'Stop'
const DAY = 'Day'
const HOURS = 'Hours'
const PLACE = 'Place'
const SQUARE = 'Square'
const DOSES = 'Doses'
const DISTANCE = 'Distance'

// how much a unit carries and how far it goes, like 500 doses, 29.8 km in a straight line
export const unitLoad = ({ doses, distance_km: km }) => `${formatCount(doses)} doses, ${formatKm(km)} in a straight line`

// the chosen sites that no mobile unit visits, which the coverage counts too.
// another site may reach some of the same people, so their number is a limit
export function NoVisitWarning({ unassigned, chosen }) {
  const people = unassigned.reduce((sum, site) => sum + site.gain, 0)
  return (
    <Message alert>
      <p>
        {`${unassigned.length} of the ${chosen} selected sites get no visit, so up to ${formatCount(people)} of the people above don't get access:`}
      </p>
      <ul>
        {unassigned.map((site) => <li key={site.site_id}>{`${formatName(site.name)}: ${site.reason}`}</li>)}
      </ul>
    </Message>
  )
}

// the visits of one unit, in order. a stop's number is its place in the plan's sites, chosen, and empty
// if the run didn't choose it. the column Square needs the county's grid, and Distance is left out on paper
export function Timetable({ visits, chosen, grid, distance = true }) {
  const number = (id) => chosen.findIndex(({ site_id: own }) => own === id) + 1
  const head = [STOP, DAY, HOURS, PLACE, ...(grid ? [SQUARE] : []), DOSES, ...(distance ? [DISTANCE] : [])]
  return (
    <Table head={head} numbers={[DOSES, DISTANCE]}>
      {visits.map((visit) => (
        <Row key={`${visit.site_id} ${visit.date}`}>
          <Cell mark>{number(visit.site_id) > 0 && <StopMark>{number(visit.site_id)}</StopMark>}</Cell>
          <Cell label={DAY}>{formatDate(visit.date)}</Cell>
          <Cell label={HOURS}>{`${formatTime(visit.start)}–${formatTime(visit.end)}`}</Cell>
          <Cell name>
            {formatName(visit.name)}
            <span className="address">{formatName(visit.address)}</span>
          </Cell>
          {grid && <Cell label={SQUARE}>{squareOf(grid, visit.location)}</Cell>}
          <Cell label={DOSES} number>{formatCount(visit.doses)}</Cell>
          {distance && <Cell label={DISTANCE} number>{formatKm(visit.distance_km)}</Cell>}
        </Row>
      ))}
    </Table>
  )
}

// where each mobile unit goes, and when. chosen are the run's sites. hint says how it was planned, and
// heading is the level of each unit's name
function RouteView({ routes, chosen, grid, hint = ROUTE_HINT, heading: Heading = 'h4' }) {
  if (routes.length === 0) {
    return <p>{NO_UNITS_MSG}</p>
  }

  return (
    <>
      <p>{hint}</p>
      <div className="timetables">
        {routes.map((route) => (
          <section key={route.unit.id} aria-label={route.unit.name}>
            <Heading>{route.unit.name}</Heading>
            <p>{unitLoad(route)}</p>
            {route.visits.length === 0 ? <p>{NO_VISITS_MSG}</p> : <Timetable visits={route.visits} chosen={chosen} grid={grid} />}
          </section>
        ))}
      </div>
    </>
  )
}

export default RouteView
