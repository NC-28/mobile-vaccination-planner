import { useEffect, useRef, useState } from 'react'
import { Link, useLocation, useNavigate, useParams } from 'react-router-dom'
import { countyName } from '../answer.js'
import { getResults, getUnits, simulate } from '../api/client.js'
import LoadError from '../components/LoadError.jsx'
import RunDetails from '../components/RunDetails.jsx'
import { useCountyMap } from '../components/StopMap.jsx'
import RunsTable, { COMPARE_TITLE } from '../components/RunsTable.jsx'
import StatusScale from '../components/StatusScale.jsx'
import Title from '../components/Title.jsx'
import { CAMPAIGNS, MAP, RESULTS, SHEETS, sheetsPath } from '../pages.js'
import useLoad from '../useLoad.js'

export const LOADING_MSG = 'Loading results…'
export const ERROR_MSG = 'Could not load the results'
export const FORM_ERROR = 'Could not load the settings form'
export const NO_RESULTS_MSG =
  "This campaign has no results: it hasn't been optimized since it was created, changed or reopened."
export const RESULTS_NAME = 'Campaign results'
export const MAP_LINK = 'Show on the map'
export const SCENARIO_NAME = 'Scenario'
// MAX_SCENARIOS in deployments/query.py, the backend deletes the older ones
const MAX_SCENARIOS = 20
export const KEPT_MSG = `Only the newest ${MAX_SCENARIOS} scenarios of a campaign are kept.`

// the settings a simulation can change, CAN_CHANGE in deployments/optimize.py.
// the sites to leave out are the other one
const CAN_CHANGE = ['available_doses', 'unit_ids', 'first_day', 'last_day', 'radius_km']

// what the optimizer picked for one campaign, and what-if scenarios of it. fresh says that it was just
// optimized, so the rings of its map fill in
function CampaignResults({ id, form, fresh }) {
  const loaded = useLoad(getResults, id)
  // only the form needs them, so the results show without them too
  const units = useLoad(getUnits)
  const [added, setAdded] = useState([])
  const [shownId, setShownId] = useState(null)
  const [waiting, setWaiting] = useState(false)
  const runHeading = useRef(null)
  // a press on a run or on Run scenario: its button can be gone, so the focus goes to the run's heading
  const pressed = useRef(false)
  // the rings fill in only the first time the results are shown, until something is pressed
  const [moved, setMoved] = useState(false)

  const { campaign, results, scenarios, sites } = loaded.data ?? {}
  const runs = []
  if (campaign) {
    // ones from before the campaign moved to another county can't be compared
    runs.push(...[...scenarios, ...added].slice(-MAX_SCENARIOS)
      .filter(({ settings }) => settings.county_fips === campaign.county_fips)
      .map((scenario, i) => ({ ...scenario, name: `${SCENARIO_NAME} ${i + 1}` })))
    if (results) {
      runs.unshift({ ...results, name: RESULTS_NAME })
    }
  }
  const shown = runs.find((run) => run.id === shownId) ?? (results ? runs[0] : null)
  // the same for every run of the same radius, and nothing without one
  const map = useCountyMap(shown && campaign.county_fips, shown?.settings.radius_km, sites)

  useEffect(() => {
    if (pressed.current) {
      pressed.current = false
      runHeading.current?.focus()
    }
  }, [shown?.id])

  if (form.error || loaded.error || !loaded.data || !form.data) {
    return (
      <section>
        <Title>{RESULTS.title}</Title>
        {form.error && <LoadError what={FORM_ERROR} loaded={form} />}
        {!form.error && loaded.error && <LoadError what={ERROR_MSG} loaded={loaded} />}
        {!form.error && !loaded.error && <p className="waiting">{LOADING_MSG}</p>}
      </section>
    )
  }

  const fields = form.data.filter((field) => CAN_CHANGE.includes(field.fld_nm))
  const county = form.data.find((field) => field.fld_nm === 'county_fips').choices[campaign.county_fips] ?? campaign.county_fips

  function show(runId) {
    pressed.current = true
    setMoved(true)
    setShownId(runId)
  }

  // each one is saved, so this only runs when the button is pressed
  async function runScenario(changes) {
    setWaiting(true)
    try {
      const scenario = await simulate(campaign, changes)
      setAdded((current) => [...current, scenario])
      show(scenario.id)
    } finally {
      setWaiting(false)
    }
  }

  return (
    <section className="results-page">
      <Title>{campaign.name}</Title>
      <p className="campaign-line">
        <span>{countyName(county)}</span>
        <StatusScale status={campaign.status} />
        {results && <Link to={`${MAP.path}?campaign=${campaign.id}`}>{MAP_LINK}</Link>}
        {results && <Link to={sheetsPath(campaign.id)}>{SHEETS.title}</Link>}
      </p>
      {!results && (
        <p>
          {`${NO_RESULTS_MSG} `}
          <Link to={CAMPAIGNS.path}>Go to the campaigns</Link>
        </p>
      )}
      {shown && <h2 ref={runHeading} tabIndex={-1}>{shown.name}</h2>}
      <RunDetails
        key={shown?.id}
        run={shown}
        settings={shown?.settings ?? { ...campaign, unavailable_site_ids: [] }}
        fields={fields}
        name={county}
        sites={sites}
        map={map}
        units={units}
        fresh={fresh && !moved}
        onSimulate={runScenario}
      >
        {runs.length > (results ? 1 : 0) && (
          <>
            <h2>{COMPARE_TITLE}</h2>
            {/* the form goes away with its run, so stay on it until the answer comes */}
            <RunsTable runs={runs} fields={fields} shown={shown} disabled={waiting} onShow={show} />
            <p>{KEPT_MSG}</p>
          </>
        )}
      </RunDetails>
    </section>
  )
}

// starts fresh for each campaign. right after Optimize, the address has the state fresh: it's taken out
// at once, so a reload doesn't fill the rings in again
function ResultsPage({ form }) {
  const { id } = useParams()
  const { pathname, state } = useLocation()
  const navigate = useNavigate()
  // the campaign that was just optimized
  const [fresh] = useState(state?.fresh ? id : null)

  useEffect(() => {
    if (state?.fresh) {
      navigate(pathname, { replace: true, state: null })
    }
  }, [state, pathname, navigate])

  return <CampaignResults key={id} id={id} form={form} fresh={fresh === id} />
}

export default ResultsPage
