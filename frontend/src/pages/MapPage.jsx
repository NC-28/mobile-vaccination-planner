import { Link, useSearchParams } from 'react-router-dom'
import { useAccount } from '../account.js'
import { countyName } from '../answer.js'
import { getCampaign, getCampaigns } from '../api/client.js'
import AccessMap from '../components/AccessMap.jsx'
import FieldsForm from '../components/FieldsForm.jsx'
import LoadError from '../components/LoadError.jsx'
import Title from '../components/Title.jsx'
import { formatRadius } from '../format.js'
import { CAMPAIGNS, MAP, MAP_TITLE, SIGNUP, resultsPath } from '../pages.js'
import useLoad from '../useLoad.js'
import { NO_RESULTS_MSG } from './ResultsPage.jsx'

export const LOADING_MSG = 'Loading…'
export const FORM_ERROR = 'Could not load the settings form'
export const CAMPAIGNS_ERROR = 'Could not load the campaigns'
export const CAMPAIGN_ERROR = 'Could not load the campaign'
export const CAMPAIGN_LABEL = 'Campaign'
export const NO_CAMPAIGN = 'None, show access today'
export const RADIUS_BUTTON = 'Change radius'

// what's picked stands in the address, like /map?campaign=1 or /map?county=36047&radius=3
export const CAMPAIGN_PARAM = 'campaign'
export const RADIUS_PARAM = 'radius'

// MAX_DISTANCE_KM in geo/distance.py, halfway round the earth
const MOST_KM = 20037
const MILES_A_KM = 0.621371
const PLACE_HINT =
  ' The map opens on Broome County: many pharmacies in the city, few outside it.'

// a radius that the backend takes
const isRadius = (km) => km > 0 && km <= MOST_KM

function radiusHint(km) {
  if (!isRadius(km)) {
    return `The radius has to be above 0 and at most ${formatRadius(MOST_KM)}.`
  }
  const miles = (km * MILES_A_KM).toLocaleString('en-US', { maximumFractionDigits: 1 })
  return `${formatRadius(km)} is about ${miles} miles.`
}

function loadPicked(id) {
  return id ? getCampaign(id) : Promise.resolve(null)
}

function loadCampaigns(loggedIn) {
  return loggedIn ? getCampaigns() : Promise.resolve([])
}

// a map of who has access, for a county or for a campaign. a visitor has no
// campaigns, so they only get the first, whatever the address says. first says that it's the county that
// the map opens on
function MapPage({ form, county, countyPicker, first }) {
  const [params, setParams] = useSearchParams()
  const loggedIn = useAccount() !== null
  const campaignId = (loggedIn && params.get(CAMPAIGN_PARAM)) || ''
  const campaigns = useLoad(loadCampaigns, loggedIn)
  const picked = useLoad(loadPicked, campaignId)

  if (!form.data) {
    return (
      <div className="sheet">
        <div className="answer">
          <Title tab={MAP.title}>{MAP_TITLE}</Title>
          {form.error ? <LoadError what={FORM_ERROR} loaded={form} /> : <p className="waiting">{LOADING_MSG}</p>}
        </div>
      </div>
    )
  }

  const radiusField = form.data.find((field) => field.fld_nm === 'radius_km')
  const counties = form.data.find((field) => field.fld_nm === 'county_fips').choices
  const asked = Number(params.get(RADIUS_PARAM))
  const radius = isRadius(asked) ? asked : radiusField.default
  const { campaign, results } = picked.data ?? {}
  // the results keep the settings they came from
  const shown = results?.settings ?? campaign
  const withResults = (campaigns.data ?? []).filter((one) => one.deployment_id)

  function changeRadius(km) {
    setParams((now) => {
      now.set(RADIUS_PARAM, km)
      return now
    }, { replace: true })
  }

  const campaignBox = loggedIn && (
    <>
      <label className="campaign-picker">
        {CAMPAIGN_LABEL}
        <select
          value={campaignId}
          onChange={(e) => setParams(e.target.value ? { [CAMPAIGN_PARAM]: e.target.value } : {})}
        >
          <option value="">{NO_CAMPAIGN}</option>
          {withResults.map(({ id, name }) => <option key={id} value={id}>{name}</option>)}
          {/* one without results, or that doesn't exist */}
          {campaignId && !withResults.some(({ id }) => id === campaignId) && (
            <option value={campaignId}>{campaign?.name ?? campaignId}</option>
          )}
        </select>
      </label>
      {campaigns.error && <LoadError what={CAMPAIGNS_ERROR} loaded={campaigns} />}
    </>
  )

  // a campaign has a county and a radius of its own, once it's loaded
  const [fips, km] = campaignId ? [shown?.county_fips, shown?.radius_km] : [county, radius]
  const name = counties[fips] ?? fips
  const [next, where] = !loggedIn ? ['Sign up to plan clinics', SIGNUP.path]
    : !campaignId ? [`Plan clinics for ${countyName(name)}`, CAMPAIGNS.path]
      : results ? ['See the results', resultsPath(campaignId)] : ['Go to the campaigns', CAMPAIGNS.path]

  return (
    <AccessMap
      county={fips}
      name={name}
      radius={km}
      results={results}
      controls={(
        <>
          {campaignBox}
          {!campaignId && (
            <div className="place">
              {countyPicker}
              <FieldsForm
                key={radius}
                fields={[radiusField]}
                values={{ radius_km: radius }}
                submitLabel={RADIUS_BUTTON}
                main={false}
                hints={(typed) => <p>{radiusHint(Number(typed.radius_km))}</p>}
                onSubmit={async (values) => isRadius(values.radius_km) && changeRadius(values.radius_km)}
              />
            </div>
          )}
          {picked.error && <LoadError what={CAMPAIGN_ERROR} loaded={picked} />}
          {campaignId && !campaign && picked.loading && <p className="waiting">{LOADING_MSG}</p>}
        </>
      )}
      note={campaign && !results ? NO_RESULTS_MSG : undefined}
      action={fips && <Link className="button main" to={where}>{next}</Link>}
      more={!campaignId && first && PLACE_HINT}
    />
  )
}

export default MapPage
