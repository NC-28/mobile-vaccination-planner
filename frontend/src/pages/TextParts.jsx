import { NO_ANSWER_MSG } from '../api/client.js'
import DotMap from '../components/DotMap.jsx'
import Logo from '../components/Logo.jsx'
import { areas, gaining, grid, stops } from '../example/example.js'
import { HOME_TITLE, SITE_NAME } from '../pages.js'
import { AccountFacts } from './AccountPage.jsx'
import { SourcesTable } from './DataPage.jsx'

const loaded = (n) => ({ data: Array.from({ length: n }, (_, id) => ({ id })), error: null, loading: false })
const WAITING = { data: null, error: null, loading: true }
const FAILED = { data: null, error: NO_ANSWER_MSG, loading: false, reload() {} }

// what a messenger shows of a shared link: 1200 x 630 px, the site's name and the title of the home page, and the
// example plan on its map. its picture is public/preview.png
function Preview() {
  return (
    <div className="preview-box">
      <div className="preview">
        <div>
          <p className="site-name"><Logo />{SITE_NAME}</p>
          <p className="preview-title">{HOME_TITLE}</p>
        </div>
        <DotMap grid={grid} areas={areas} stops={stops} gaining={gaining} planned still high={510} label="Broome County with three mobile units" />
      </div>
    </div>
  )
}

// the parts of the pages about the app, for the page Parts
export const TEXT_PARTS = {
  'T10.4 Preview of a shared link': <Preview />,
  'K66 Text page': (
    <div className="text-page">
      <p className="lead">The app looks for areas without a vaccination site nearby, and picks the places where a mobile clinic gives the most people access.</p>
      <p>Each area counts as one point: the middle of where its people live, not the middle of its land.</p>
      <ul>
        <li>Distances are straight lines. A river or a hill in between doesn&apos;t count, and the way by road is longer.</li>
        <li>The people are those of the 2020 Census, and each area is one point.</li>
      </ul>
      <dl>
        <div>
          <dt>Mobile unit:</dt>
          {' '}
          <dd>a vehicle and its team, with a base, working hours and doses.</dd>
        </div>
        <div>
          <dt>Square:</dt>
          {' '}
          <dd>a letter and a number, like C4, to find something on the map.</dd>
        </div>
      </dl>
    </div>
  ),
  'K67 Sources table': <SourcesTable />,
  'K68 Account facts': (
    <div className="text-page">
      <AccountFacts username="planner" campaigns={loaded(1)} units={loaded(3)} />
    </div>
  ),
  'K68 Account facts, loading': (
    <div className="text-page">
      <AccountFacts username="planner" campaigns={WAITING} units={WAITING} />
    </div>
  ),
  'K68 Account facts, not loaded': (
    <div className="text-page">
      <AccountFacts username={'a'.repeat(30)} campaigns={FAILED} units={loaded(20)} />
    </div>
  ),
}
