import { CAMPAIGNS_KEY, FORM_KEY, UNITS_KEY } from '../api/client.js'
import CampaignHints from '../components/CampaignHints.jsx'
import StatusScale from '../components/StatusScale.jsx'
import campaignsAnswer from '../testdata/campaigns.json'
import formAnswer from '../testdata/form.json'
import unitsAnswer from '../testdata/units.json'
import { CampaignsTable } from './CampaignsPage.jsx'

const CAMPAIGNS = campaignsAnswer[CAMPAIGNS_KEY]
const FIELDS = formAnswer[FORM_KEY]
const UNITS = unitsAnswer[UNITS_KEY]
const LONG = 'Broome flu clinics with a very long name '.padEnd(200, 'that goes on and on ')
const NOTHING = () => {}
// three units, two days. without a radius, so it asks the api for nothing
const TYPED = {
  county_fips: '36007', available_doses: '1500', unit_ids: UNITS.map(({ id }) => id),
  first_day: '2027-01-11', last_day: '2027-01-12', radius_km: '',
}

function table(campaigns, disabled) {
  return (
    <CampaignsTable
      campaigns={campaigns}
      fields={FIELDS}
      disabled={disabled}
      onAction={NOTHING}
      onEdit={NOTHING}
      onDelete={NOTHING}
    />
  )
}

// the parts of the campaigns, for the page Parts
export const CAMPAIGN_PARTS = {
  'K57 Campaign row': table([...CAMPAIGNS, { ...CAMPAIGNS[0], id: 'long', name: LONG }]),
  'K57 Campaign row, while something is sent': table(CAMPAIGNS.slice(0, 2), true),
  'K58 Status': CAMPAIGNS.map(({ status }) => <p key={status}><StatusScale status={status} /></p>),
  'K61 Limits box': (
    <>
      <CampaignHints fields={FIELDS} units={UNITS} typed={TYPED} />
      <CampaignHints fields={FIELDS} units={UNITS} typed={{ ...TYPED, first_day: '2027-01-16', last_day: '2027-01-17' }} />
    </>
  ),
}
