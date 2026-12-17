import { useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { useAccount } from '../account.js'
import { getCampaign, getCampaigns } from '../api/client.js'
import AccessMap from '../components/AccessMap.jsx'
import FieldsForm from '../components/FieldsForm.jsx'
import LoadError from '../components/LoadError.jsx'
import Title from '../components/Title.jsx'
import { MAP } from '../pages.js'
import useLoad from '../useLoad.js'
import { NO_RESULTS_MSG } from './ResultsPage.jsx'

export const LOADING_MSG = 'Loading…'
export const FORM_ERROR = 'Could not load the settings form'
export const CAMPAIGNS_ERROR = 'Could not load the campaigns'
export const CAMPAIGN_ERROR = 'Could not load the campaign'
export const CAMPAIGN_LABEL = 'Campaign'
export const NO_CAMPAIGN = 'None, show access today'
export const RADIUS_BUTTON = 'Change radius'

// the picked campaign in the address, like /map?campaign=1
export const CAMPAIGN_PARAM = 'campaign'

function loadPicked(id) {
  return id ? getCampaign(id) : Promise.resolve(null)
}

function loadCampaigns(loggedIn) {
  return loggedIn ? getCampaigns() : Promise.resolve([])
}

// a map of who has access, for a county or for a campaign. a visitor has no
// campaigns, so they only get the first, whatever the address says
function MapPage({ form, county, countyPicker }) {
  const [params, setParams] = useSearchParams()
  const loggedIn = useAccount() !== null
  const campaignId = (loggedIn && params.get(CAMPAIGN_PARAM)) || ''
  const campaigns = useLoad(loadCampaigns, loggedIn)
  const picked = useLoad(loadPicked, campaignId)
  const [typedRadius, setTypedRadius] = useState(null)

  if (!form.data) {
    return (
      <section>
        <Title>{MAP.title}</Title>
        {form.error ? <LoadError what={FORM_ERROR} loaded={form} /> : <p className="waiting">{LOADING_MSG}</p>}
      </section>
    )
  }

  const radiusField = form.data.find((field) => field.fld_nm === 'radius_km')
  const counties = form.data.find((field) => field.fld_nm === 'county_fips').choices
  const radius = typedRadius ?? radiusField.default
  const { campaign, results } = picked.data ?? {}
  // the results keep the settings they came from
  const shown = results?.settings ?? campaign
  const withResults = (campaigns.data ?? []).filter((one) => one.deployment_id)

  return (
    <section>
      <Title>{MAP.title}</Title>
      {campaigns.error && <LoadError what={CAMPAIGNS_ERROR} loaded={campaigns} />}
      {loggedIn && (
        <label className="county-picker">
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
      )}
      {!campaignId && (
        <>
          {countyPicker}
          <FieldsForm
            key={radius}
            fields={[radiusField]}
            values={{ radius_km: radius }}
            submitLabel={RADIUS_BUTTON}
            onSubmit={async (values) => setTypedRadius(values.radius_km)}
          />
          <AccessMap county={county} radius={radius} />
        </>
      )}
      {picked.error && <LoadError what={CAMPAIGN_ERROR} loaded={picked} />}
      {campaignId && !picked.data && picked.loading && <p className="waiting">{LOADING_MSG}</p>}
      {campaign && (
        <>
          <p>{`${counties[shown.county_fips] ?? shown.county_fips} · ${shown.radius_km} km`}</p>
          {!results && <p>{NO_RESULTS_MSG}</p>}
          <AccessMap county={shown.county_fips} radius={shown.radius_km} results={results} />
        </>
      )}
    </section>
  )
}

export default MapPage
