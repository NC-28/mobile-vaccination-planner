import { Link } from 'react-router-dom'
import { useAccount } from '../account.js'
import { countyName } from '../answer.js'
import Title from '../components/Title.jsx'
import {
  COUNTY, areas, campaign, capital, counts, days, inWords, people, results, scenario, units,
} from '../example/example.js'
import { formatCount, formatPercent, formatRadius } from '../format.js'
import { DOSES_PER_SITE, FEMA_PLAYBOOK, GREEDY_SHARE, MAX_CAMPAIGNS, MAX_OWN_SITES, MAX_UNITS } from '../limits.js'
import { EXAMPLE, HOW, SIGNUP } from '../pages.js'

export const THE_EXAMPLE = 'See the example plan'

// the numbers of the example plan, worked out from its data
const PLACES = results.selected_sites.length
const RADIUS = formatRadius(campaign.radius_km)
const LONG = new Intl.DateTimeFormat('en-US', { month: 'long', day: 'numeric', timeZone: 'UTC' })
const [first, last] = [campaign.first_day, campaign.last_day].map((day) => new Date(day))
// like January 11 and 12, 2027
const WHEN = `${LONG.format(first)} and ${last.getUTCDate()}, ${last.getUTCFullYear()}`

const WORDS = [
  ['Area', 'a census tract, counted as one point.'],
  ['Access', 'a vaccination site is within the radius, in a straight line.'],
  ['Vaccination site', "a pharmacy on the state's Medicaid list, or one you added."],
  ['Candidate site', 'a place that could host a clinic for a day.'],
  ['Mobile unit', 'a vehicle and its team, with a base, working hours and doses.'],
  ['Campaign', 'a county, some days, a number of doses and the mobile units that go.'],
  ['Scenario', 'the same campaign with other settings, to compare.'],
  ['Square', 'a letter and a number, like C4, to find something on the map.'],
]

// how the app finds who has no access and plans where clinics go, with the example plan's county
function HowPage() {
  const account = useAccount()
  const county = countyName(COUNTY)
  return (
    <article className="text-page">
      <Title>{HOW.title}</Title>
      <p className="lead">
        The app looks for areas without a vaccination site nearby, and picks the places where a mobile clinic gives the most people
        access. {`Here's how, with ${county} as the example.`}
      </p>

      <h2>Who has access</h2>
      <p>
        {`The Census Bureau divides every county into small areas, called census tracts. ${county} has ${areas.length}. `}
        Each area counts as one point: the middle of where its people live, not the middle of its land.
      </p>
      <p>
        {`An area has access if a vaccination site is within ${RADIUS} of that point. In ${county}, ${counts.served} areas with ${formatCount(people.served)} people have access, and ${counts.gains + counts.none} areas with ${formatCount(people.gains + people.none)} people don't. You can pick another radius.`}
      </p>

      <h2>Which places are picked</h2>
      <p>
        Schools, libraries, town halls, colleges and community centers could host a clinic for a day. For each one, the app adds up the
        people who&apos;d get access there. It picks the place with the most, marks its areas as reached, and counts again for the rest. That
        way nobody is counted twice.
      </p>
      <p>
        {`It stops when there are as many places as your mobile units can visit, or when no place would reach anyone new. Each mobile unit visits one place a day, so ${inWords(units.length)} of them can visit ${inWords(units.length * days)} places in ${inWords(days)} days.`}
      </p>
      <p>
        {`This is easy to follow and to check by hand, but not always the best choice there is. It always reaches at least ${GREEDY_SHARE}% of the people that the best choice of as many places would: that's the known limit of this method.`}
      </p>

      <h2>How the doses are split</h2>
      <p>
        {`Each place gets doses for the people it newly reaches, up to ${DOSES_PER_SITE}, until there are none left. ${DOSES_PER_SITE} a day is what `}
        <a href={FEMA_PLAYBOOK}>FEMA&apos;s playbook for vaccination centers</a>
        {' expects a mobile clinic to give. For a place that you add yourself, you say how many it can give. A place that would get no doses isn\'t in the plan.'}
      </p>

      <h2>Who goes where, and when</h2>
      <p>
        The places are split among the mobile units by the doses each has left and the days it works. A unit starts at its base, visits one
        place a day, and next goes to the nearest of its places that&apos;s open that day. The app says who goes where. It doesn&apos;t say which
        roads to take or how long the drive is.
      </p>

      <h2>{`What comes out in ${county}`}</h2>
      <p>
        {`${capital(inWords(units.length))} mobile units with ${formatCount(units[0].dose_capacity)} doses each, on ${WHEN}: ${inWords(PLACES)} places, and ${formatCount(people.gains)} more people with a vaccination site within ${RADIUS}. The share of people with access goes from ${formatPercent(results.metrics.baseline_coverage_pct)} to ${formatPercent(results.metrics.post_coverage_pct)}. With ${formatCount(scenario.settings.available_doses)} doses in all, it's ${inWords(scenario.selected_sites.length)} places, and ${formatPercent(scenario.metrics.post_coverage_pct)} of people have access.`}
      </p>
      <p className="actions"><Link to={EXAMPLE.path}>{THE_EXAMPLE}</Link></p>

      <h2>What an account adds</h2>
      <p>
        {`Without an account, you can see the map and the sites of every county. With one, you can add your mobile units and your own sites, and plan campaigns: up to ${MAX_CAMPAIGNS} campaigns, ${MAX_UNITS} mobile units and ${MAX_OWN_SITES} sites of each kind. No other user can see what you add.`}
      </p>
      {!account && <p className="actions"><Link to={SIGNUP.path}>{SIGNUP.title}</Link></p>}

      <h2>Words</h2>
      <dl className="words">
        {WORDS.map(([word, meaning]) => (
          <div key={word}>
            <dt>{`${word}:`}</dt>
            {' '}
            <dd>{meaning}</dd>
          </div>
        ))}
      </dl>
    </article>
  )
}

export default HowPage
