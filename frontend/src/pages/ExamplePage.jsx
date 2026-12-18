import { Link } from 'react-router-dom'
import { useAccount } from '../account.js'
import ExampleMap from '../components/ExampleMap.jsx'
import RouteView, { DISTANCES_HINT } from '../components/RouteView.jsx'
import { ROUTE_TITLE, RunAnswer } from '../components/RunDetails.jsx'
import Title from '../components/Title.jsx'
import { formatDate, weekdays } from '../dates.js'
import { COUNTY, campaign, grid, inWords, people, results, route, scenario, units } from '../example/example.js'
import { formatCount, formatPercent } from '../format.js'
import { CAMPAIGNS, EXAMPLE, HOW, SIGNUP } from '../pages.js'

export const EXAMPLE_TITLE = `An example plan: flu clinics in ${COUNTY} County`
export const OWN_PLAN = 'Sign up and plan your own'
export const NEW_CAMPAIGN = 'Create a campaign'

const capital = (text) => text[0].toUpperCase() + text.slice(1)
// the first day without its year, if the last one has the same: Mon, Jan 11 to Tue, Jan 12, 2027
const NO_YEAR = new Intl.DateTimeFormat('en-US', { weekday: 'short', month: 'short', day: 'numeric', timeZone: 'UTC' })
const sameYear = campaign.first_day.slice(0, 4) === campaign.last_day.slice(0, 4)
const FIRST = sameYear ? NO_YEAR.format(new Date(campaign.first_day)) : formatDate(campaign.first_day)
const DAYS = weekdays(campaign.first_day, campaign.last_day).length

const QUESTION = `${capital(inWords(units.length))} mobile units, ${formatCount(campaign.available_doses)} doses, ${inWords(DAYS)} days: ${FIRST} to ${formatDate(campaign.last_day)}. Which places should they go to?`
const FEWER = `With ${formatCount(scenario.settings.available_doses)} doses instead of ${formatCount(campaign.available_doses)}, the plan has ${scenario.metrics.sites_selected} places, and ${formatPercent(scenario.metrics.post_coverage_pct)} of people have access.`

// a finished plan that anyone can see, without an account and without the api: the sample campaign
function ExamplePage() {
  const account = useAccount()
  return (
    <div className="example-page">
      <div className="example-question">
        <Title tab={EXAMPLE.title}>{EXAMPLE_TITLE}</Title>
        <p className="lead">This is what you get for a campaign of your own. It&apos;s fixed, so it doesn&apos;t change when the data does.</p>
        <h2>The question</h2>
        <p>{QUESTION}</p>
      </div>
      <div className="run-answer">
        <div>
          <h2>The answer</h2>
          <RunAnswer metrics={results.metrics} county={COUNTY} radius={campaign.radius_km} people={people} />
        </div>
        <div>
          <h2>On the map</h2>
          <ExampleMap planned />
        </div>
      </div>
      <h2>{ROUTE_TITLE}</h2>
      <RouteView routes={route.routes} chosen={results.selected_sites} grid={grid} hint={DISTANCES_HINT} heading="h3" />
      <h2>With fewer doses</h2>
      <p>{FEWER}</p>
      <p className="actions">
        {account
          ? <Link className="button main" to={CAMPAIGNS.path}>{NEW_CAMPAIGN}</Link>
          : <Link className="button main" to={SIGNUP.path}>{OWN_PLAN}</Link>}
        <Link to={HOW.path}>{HOW.title}</Link>
      </p>
    </div>
  )
}

export default ExamplePage
