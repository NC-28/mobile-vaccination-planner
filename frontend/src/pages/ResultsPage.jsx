import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { getResults, getUnits, simulate } from '../api/client.js'
import LoadError from '../components/LoadError.jsx'
import RunDetails from '../components/RunDetails.jsx'
import RunsTable from '../components/RunsTable.jsx'
import Title from '../components/Title.jsx'
import { CAMPAIGNS, MAP, RESULTS } from '../pages.js'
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

// what the optimizer picked for one campaign, and what-if scenarios of it
function CampaignResults({ id, form }) {
  const loaded = useLoad(getResults, id)
  // only the form needs them, so the results show without them too
  const units = useLoad(getUnits)
  const [added, setAdded] = useState([])
  const [shownId, setShownId] = useState(null)
  const [waiting, setWaiting] = useState(false)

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

  const { campaign, results, scenarios, sites } = loaded.data
  const fields = form.data.filter((field) => CAN_CHANGE.includes(field.fld_nm))
  const counties = form.data.find((field) => field.fld_nm === 'county_fips').choices
  // ones from before the campaign moved to another county can't be compared
  const runs = [...scenarios, ...added].slice(-MAX_SCENARIOS)
    .filter(({ settings }) => settings.county_fips === campaign.county_fips)
    .map((scenario, i) => ({ ...scenario, name: `${SCENARIO_NAME} ${i + 1}` }))
  if (results) {
    runs.unshift({ ...results, name: RESULTS_NAME })
  }
  const shown = runs.find((run) => run.id === shownId) ?? (results ? runs[0] : null)

  // each one is saved, so this only runs when the button is pressed
  async function runScenario(changes) {
    setWaiting(true)
    try {
      const scenario = await simulate(campaign, changes)
      setAdded((current) => [...current, scenario])
      setShownId(scenario.id)
    } finally {
      setWaiting(false)
    }
  }

  return (
    <section>
      <Title>{campaign.name}</Title>
      <p>{`${counties[campaign.county_fips] ?? campaign.county_fips} · ${campaign.status}`}</p>
      {results ? <p><Link to={`${MAP.path}?campaign=${campaign.id}`}>{MAP_LINK}</Link></p> : (
        <p>
          {`${NO_RESULTS_MSG} `}
          <Link to={CAMPAIGNS.path}>Go to the campaigns</Link>
        </p>
      )}
      {runs.length > (results ? 1 : 0) && (
        <>
          {/* the form goes away with its run, so stay on it until the answer comes */}
          <RunsTable
            runs={runs}
            fields={fields}
            shown={shown}
            disabled={waiting}
            onShow={setShownId}
          />
          <p>{KEPT_MSG}</p>
        </>
      )}
      {shown && <h2>{shown.name}</h2>}
      <RunDetails
        key={shown?.id}
        run={shown}
        settings={shown?.settings ?? { ...campaign, unavailable_site_ids: [] }}
        fields={fields}
        sites={sites}
        units={units}
        onSimulate={runScenario}
      />
    </section>
  )
}

// starts fresh for each campaign
function ResultsPage({ form }) {
  const { id } = useParams()
  return <CampaignResults key={id} id={id} form={form} />
}

export default ResultsPage
