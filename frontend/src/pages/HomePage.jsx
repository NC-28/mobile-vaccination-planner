import { Suspense, lazy } from 'react'
import { Link } from 'react-router-dom'
import { getCounties } from '../api/client.js'
import { COUNTIES_ERROR } from '../components/CountyPicker.jsx'
import { MAP_LINK } from '../components/ErrorPage.jsx'
import ExampleMap from '../components/ExampleMap.jsx'
import LoadError from '../components/LoadError.jsx'
import Title from '../components/Title.jsx'
import { DATA, EXAMPLE, EXAMPLE_LINK, HOME, HOME_TITLE, MAP, SIGNUP } from '../pages.js'
import useLoad from '../useLoad.js'

const LOADING_MSG = 'Loading the counties…'
// below the first screen, and only once the counties are there, so it comes with its own file
const KeyMap = lazy(() => import('../components/KeyMap.jsx'))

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

  return (
    <div className="home">
      <div className="intro">
        <Title tab={HOME.title}>{HOME_TITLE}</Title>
        <p className="lead">{HOME.lead}</p>
        <p className="actions">
          <Link className="button main" to={MAP.path}>{MAP_LINK}</Link>
          <Link className="button" to={EXAMPLE.path}>{EXAMPLE_LINK}</Link>
        </p>
      </div>
      <ExampleMap />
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
        {list.length > 0 && (
          <Suspense fallback={<p className="waiting">{LOADING_MSG}</p>}>
            <KeyMap counties={list} />
          </Suspense>
        )}
      </section>
      <section className="limits">
        <h2>What it doesn't know</h2>
        <p>
          Distances are straight lines, the people are those of the 2020 Census, and only pharmacies count as vaccination sites. Reaching an area isn't vaccinating everyone in it.
        </p>
        <p className="actions"><Link to={DATA.path}>{DATA.title}</Link></p>
      </section>
    </div>
  )
}

export default HomePage
