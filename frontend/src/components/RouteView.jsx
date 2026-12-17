import { formatDate } from '../dates.js'
import { formatCount, formatKm } from '../format.js'

export const ROUTE_HINT =
  "Planned with the mobile units and opening hours as they are now. Distances are in a straight line from the last stop, or from the unit's base for the first one, without the trip home."
export const NO_VISITS_MSG = 'No visits'
export const NO_UNITS_MSG = 'None of its mobile units can be sent out.'

// the chosen sites that no mobile unit visits, which the coverage counts too.
// another site may reach some of the same people, so their number is a limit
export function NoVisitWarning({ unassigned, chosen }) {
  const people = unassigned.reduce((sum, site) => sum + site.gain, 0)
  return (
    <div className="warning" role="alert">
      <p>
        {`${unassigned.length} of the ${chosen} selected sites get no visit, so up to ${formatCount(people)} of the people above aren't reached:`}
      </p>
      <ul>
        {unassigned.map((site) => <li key={site.site_id}>{`${site.name}: ${site.reason}`}</li>)}
      </ul>
    </div>
  )
}

// where each mobile unit goes, and when
function RouteView({ routes }) {
  if (routes.length === 0) {
    return <p>{NO_UNITS_MSG}</p>
  }

  return (
    <>
      <p>{ROUTE_HINT}</p>
      {routes.map(({ unit, doses, distance_km: distance, visits }) => (
        <section key={unit.id} aria-label={unit.name}>
          <h3>{`${unit.name} · ${formatCount(doses)} doses · ${formatKm(distance)}`}</h3>
          {visits.length === 0 ? <p>{NO_VISITS_MSG}</p> : (
            <table className="data-table">
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Hours</th>
                  <th>Site</th>
                  <th>Doses</th>
                  <th>Distance</th>
                </tr>
              </thead>
              <tbody>
                {visits.map((visit) => (
                  <tr key={visit.site_id}>
                    <td>{formatDate(visit.date)}</td>
                    <td>{`${visit.start}–${visit.end}`}</td>
                    <td>{visit.name}</td>
                    <td>{formatCount(visit.doses)}</td>
                    <td>{formatKm(visit.distance_km)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>
      ))}
    </>
  )
}

export default RouteView
