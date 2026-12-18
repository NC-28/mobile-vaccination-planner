import { useMemo } from 'react'
import { Link, useParams } from 'react-router-dom'
import { countyName } from '../answer.js'
import { getCampaign, getCandidateSites, getCounties, getRoute } from '../api/client.js'
import LoadError from '../components/LoadError.jsx'
import { NO_UNITS_MSG, Timetable, unitLoad } from '../components/RouteView.jsx'
import StopMap, { useCountyMap } from '../components/StopMap.jsx'
import Title from '../components/Title.jsx'
import { SHEETS, resultsPath } from '../pages.js'
import useBaseLabel from '../useBaseLabel.js'
import useLoad from '../useLoad.js'

export const INTRO = "One sheet for each mobile unit, for its crew. They're worked out with the mobile units and opening hours as they are now."
export const PRINT_BUTTON = 'Print the sheets'
export const BACK_LINK = 'Back to the results'
export const NO_RESULTS_MSG = 'This campaign has no results yet, so there are no sheets.'
export const SHEET_NOTE = 'Distances are straight lines from the last stop. Nobody has asked these places yet, so call before you go.'
export const LOADING_MSG = 'Loading the sheets…'
export const ERROR_MSG = 'Could not load the sheets'
const MAP_HIGH = 420 // px, so that a sheet of the sample fits on a page of letter paper
export const noSheet = (unit) => `${unit} has no visits, so it has no sheet.`

// the campaign, its results, and who goes where
async function loadSheets(id) {
  const { campaign, results } = await getCampaign(id)
  return { campaign, results, route: results && await getRoute(results.id) }
}

// the sheet of one unit: unitRoute is its part of the route, county the campaign's county by name, base
// where it starts in words, results the plan, and map what useCountyMap gives
export function RouteSheet({ unitRoute, campaign, county, base, results, map }) {
  return (
    <section className="route-sheet" aria-label={unitRoute.unit.name}>
      <h2>{unitRoute.unit.name}</h2>
      <p>{[campaign.name, county && countyName(county)].filter(Boolean).join(', ')}</p>
      <p>{`Base: ${base}`}</p>
      <p>{unitLoad(unitRoute)}</p>
      <StopMap
        map={map}
        run={results}
        county={county}
        still
        own={new Set(unitRoute.visits.map(({ site_id: site }) => site))}
        high={MAP_HIGH}
      />
      <Timetable visits={unitRoute.visits} chosen={results.selected_sites} grid={map?.grid} distance={false} />
      <p>{SHEET_NOTE}</p>
    </section>
  )
}

const loadCandidates = (county) => (county ? getCandidateSites(county) : Promise.resolve(null))

// one printed page for the crew of each mobile unit: where it starts, its stops on the map and in a
// timetable. without the areas or either kind of sites, a sheet has no map and no squares, and everything else
function SheetsPage() {
  const { id } = useParams()
  const sheets = useLoad(loadSheets, id)
  const counties = useLoad(getCounties)
  const { campaign, results, route } = sheets.data ?? {}
  const candidates = useLoad(loadCandidates, campaign?.county_fips)
  const map = useCountyMap(!candidates.error && campaign?.county_fips, results?.settings.radius_km, candidates.data)
  const units = useMemo(() => route?.routes.map(({ unit }) => unit), [route])
  const base = useBaseLabel(units, counties.data)
  const county = counties.data?.find(({ fips }) => fips === campaign?.county_fips)?.name

  return (
    <section className="sheets-page">
      <div className="sheets-intro">
        <Title>{SHEETS.title}</Title>
        <p>{INTRO}</p>
        <p className="actions">
          {route?.routes.some(({ visits }) => visits.length > 0) && (
            <button type="button" className="main" onClick={() => window.print()}>{PRINT_BUTTON}</button>
          )}
          <Link to={resultsPath(id)}>{BACK_LINK}</Link>
        </p>
        {sheets.error && <LoadError what={ERROR_MSG} loaded={sheets} />}
        {!sheets.data && sheets.loading && <p className="waiting">{LOADING_MSG}</p>}
        {sheets.data && !results && <p>{NO_RESULTS_MSG}</p>}
        {route?.routes.length === 0 && <p>{NO_UNITS_MSG}</p>}
        {route?.routes.filter(({ visits }) => visits.length === 0).map(({ unit }) => (
          <p key={unit.id}>{noSheet(unit.name)}</p>
        ))}
      </div>
      {route?.routes.filter(({ visits }) => visits.length > 0).map((unitRoute) => (
        <RouteSheet
          key={unitRoute.unit.id}
          unitRoute={unitRoute}
          campaign={campaign}
          county={county}
          base={base(unitRoute.unit.base_location)}
          results={results}
          map={map}
        />
      ))}
    </section>
  )
}

export default SheetsPage
