import { useState } from 'react'
import { Link } from 'react-router-dom'
import { countyName } from '../answer.js'
import { getCounties } from '../api/client.js'
import { COUNTIES_ERROR } from '../components/CountyPicker.jsx'
import DotMap from '../components/DotMap.jsx'
import { MAP_LINK } from '../components/ErrorPage.jsx'
import KeyMap from '../components/KeyMap.jsx'
import { SITE_LABELS, Swatch } from '../components/Legend.jsx'
import LoadError from '../components/LoadError.jsx'
import PlanSwitch from '../components/PlanSwitch.jsx'
import Title from '../components/Title.jsx'
import { weekdays } from '../dates.js'
import {
  COUNTY, areas, campaign, counts, gaining, grid, inWords, people, stops, units,
} from '../example/example.js'
import { formatCount, formatRadius } from '../format.js'
import { HOME, HOME_TITLE, MAP, SIGNUP } from '../pages.js'
import useLoad from '../useLoad.js'

const LOADING_MSG = 'Loading the counties…'
const KEY = {
  none: 'Area without access', served: 'Area with access', gains: 'Area that gains access', chosen: SITE_LABELS.chosen,
}
const DAYS = `${inWords(weekdays(campaign.first_day, campaign.last_day).length)} days`
const UNITS = `${inWords(units.length)} mobile units`
const WITH_PLAN = `With ${UNITS}`

// what's on the map of the example, in words
const onMap = (planned) => (planned
  ? `${countyName(COUNTY)} with ${UNITS}: ${counts.gains} more areas get access, ${counts.none} still don't.`
  : `${countyName(COUNTY)} today: ${counts.served} areas have access, ${counts.gains + counts.none} don't.`)

// the three steps of a plan, in order
export function Steps() {
  return (
    <ol className="steps">
      <li>
        <strong>Add your mobile units.</strong> Say where each one starts, when it works and how many doses it carries.
      </li>
      <li>
        <strong>Create a campaign.</strong> Pick the county, the days, the doses and the mobile units that go.
      </li>
      <li>
        <strong>Optimize it.</strong> The app picks the places that give the most people access, and plans who goes where on which day.
      </li>
    </ol>
  )
}

// the first page for visitors: what the app does, shown with the example plan
function HomePage() {
  const counties = useLoad(getCounties)
  const list = counties.data ?? []
  const [planned, setPlanned] = useState(false)

  return (
    <div className="home">
      <div className="intro">
        <Title tab={HOME.title}>{HOME_TITLE}</Title>
        <p className="lead">{HOME.lead}</p>
        <p className="actions">
          <Link className="button main" to={MAP.path}>{MAP_LINK}</Link>
          <Link className="button" to={SIGNUP.path}>{SIGNUP.title}</Link>
        </p>
      </div>
      <div className="example">
        <DotMap
          grid={grid}
          areas={areas}
          stops={stops}
          gaining={gaining}
          planned={planned}
          label={onMap(planned)}
        />
        <ul className="key">
          {Object.entries(KEY).map(([kind, text]) => <li key={kind}><Swatch kind={kind} />{text}</li>)}
        </ul>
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
      <section className="how">
        <h2>How a plan is made</h2>
        <Steps />
        <p>
          For this you need an account, with a username and a password. No other user can see what you add.{' '}
          <Link to={SIGNUP.path}>{SIGNUP.title}</Link>
        </p>
      </section>
      <section className="counties">
        <h2>Pick your county</h2>
        <p>
          {`All ${list.length ? `${list.length} ` : ''}counties of New York State. The map shows a county's areas, its vaccination sites and the places that could host a clinic.`}
        </p>
        {counties.error && <LoadError what={COUNTIES_ERROR} loaded={counties} />}
        {!counties.data && !counties.error && <p className="waiting">{LOADING_MSG}</p>}
        {list.length > 0 && <KeyMap counties={list} />}
      </section>
      <section className="limits">
        <h2>What it doesn't know</h2>
        <p>
          Distances are straight lines, the people are those of the 2020 Census, and only pharmacies count as vaccination sites. Reaching an area isn't vaccinating everyone in it.
        </p>
      </section>
    </div>
  )
}

export default HomePage
