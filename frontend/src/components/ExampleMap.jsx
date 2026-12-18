import { useState } from 'react'
import { countyName } from '../answer.js'
import { weekdays } from '../dates.js'
import {
  COUNTY, areas, campaign, counts, gaining, grid, inWords, people, stops, units,
} from '../example/example.js'
import { formatCount, formatRadius } from '../format.js'
import DotMap from './DotMap.jsx'
import { MapKey } from './Legend.jsx'
import PlanSwitch from './PlanSwitch.jsx'

const DAYS = `${inWords(weekdays(campaign.first_day, campaign.last_day).length)} days`
const UNITS = `${inWords(units.length)} mobile units`
export const WITH_PLAN = `With ${UNITS}`

// what's on the map of the example, in words
const onMap = (planned) => (planned
  ? `${countyName(COUNTY)} with ${UNITS}: ${counts.gains} more areas get access, ${counts.none} still don't.`
  : `${countyName(COUNTY)} today: ${counts.served} areas have access, ${counts.gains + counts.none} don't.`)

// the county of the example plan, framed, with its key and the switch between today and the plan. planned
// says which one shows first
function ExampleMap({ planned: first = false }) {
  const [planned, setPlanned] = useState(first)
  return (
    <div className="example">
      <DotMap grid={grid} areas={areas} stops={stops} gaining={gaining} planned={planned} label={onMap(planned)} />
      <MapKey />
      <p>Each circle is an area, sized by how many people live there.</p>
      <PlanSwitch planned={planned} onChange={setPlanned} label={WITH_PLAN}>
        {planned ? (
          <>
            {`${WITH_PLAN} out for ${DAYS}, `}
            <strong>{formatCount(people.gains)}</strong>
            {` more people in ${countyName(COUNTY)} have a vaccination site within ${formatRadius(campaign.radius_km)}. ${formatCount(people.none)} still have none.`}
          </>
        ) : (
          <>
            <strong>{formatCount(people.gains + people.none)}</strong>
            {` people in ${countyName(COUNTY)} have no vaccination site within ${formatRadius(campaign.radius_km)}.`}
          </>
        )}
      </PlanSwitch>
    </div>
  )
}

export default ExampleMap
