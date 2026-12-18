import { CAMPAIGNS_KEY, FORM_KEY, SCENARIOS_KEY, UNITS_KEY } from '../api/client.js'
import AccessBar from '../components/AccessBar.jsx'
import CampaignHints from '../components/CampaignHints.jsx'
import { NoVisitWarning, Timetable } from '../components/RouteView.jsx'
import RunsTable from '../components/RunsTable.jsx'
import SelectedSitesTable from '../components/SelectedSitesTable.jsx'
import StatusScale from '../components/StatusScale.jsx'
import campaign from '../testdata/campaign.json'
import campaignsAnswer from '../testdata/campaigns.json'
import deployment from '../testdata/deployment.json'
import formAnswer from '../testdata/form.json'
import route from '../testdata/route.json'
import tooFewUnits from '../testdata/routeTooFew.json'
import scenariosAnswer from '../testdata/scenarios.json'
import unitsAnswer from '../testdata/units.json'
import { CampaignsTable } from './CampaignsPage.jsx'
import { RouteSheet } from './SheetsPage.jsx'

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

const SETTINGS = formAnswer[FORM_KEY].filter(({ fld_nm: name }) => name !== 'name' && name !== 'county_fips')
const RUNS = [{ ...deployment, name: 'Campaign results' }, ...scenariosAnswer[SCENARIOS_KEY].map((run, i) => ({ ...run, name: `Scenario ${i + 1}` }))]
const { metrics } = deployment
const exists = () => true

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
  'K59 Answer bar': (
    <>
      <AccessBar before={metrics.baseline_coverage_pct} after={metrics.post_coverage_pct} gain={metrics.additional_population} />
      <AccessBar before={77.35} after={77.35} gain={0} />
      <AccessBar before={100} after={100} gain={0} />
    </>
  ),
  'K60 Timetable': <Timetable visits={route.routes[0].visits} chosen={deployment.selected_sites} />,
  'K62 Warning about visits': <NoVisitWarning unassigned={tooFewUnits.unassigned} chosen={deployment.selected_sites.length} />,
  'K63 Chosen sites': (
    <SelectedSitesTable sites={deployment.selected_sites} leftOut={[deployment.selected_sites[1].site_id]} exists={exists} onToggle={NOTHING} />
  ),
  'K64 Comparison': <RunsTable runs={RUNS} fields={SETTINGS} shown={RUNS[1]} onShow={NOTHING} />,
  'K65 Route sheet': (
    <RouteSheet unitRoute={route.routes[0]} campaign={campaign} county="Broome" base="Binghamton City Hall" results={deployment} />
  ),
}
