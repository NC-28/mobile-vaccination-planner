import { Suspense, lazy, useState } from 'react'
import { answer, planAnswer } from '../answer.js'
import { AREAS_KEY, COUNTIES_KEY, FORM_KEY, NO_ANSWER_MSG, SITES_KEY } from '../api/client.js'
import AreasTable from '../components/AreasTable.jsx'
import CountyPicker from '../components/CountyPicker.jsx'
import DotDetails from '../components/DotDetails.jsx'
import DotMap from '../components/DotMap.jsx'
import KeyMap from '../components/KeyMap.jsx'
import Legend from '../components/Legend.jsx'
import MapFrame from '../components/MapFrame.jsx'
import PlanSwitch from '../components/PlanSwitch.jsx'
import * as example from '../example/example.js'
import { makeGrid } from '../grid.js'
import areasAnswer from '../testdata/areas.json'
import candidatesAnswer from '../testdata/candidateSites.json'
import countiesAnswer from '../testdata/counties.json'
import formAnswer from '../testdata/form.json'
import sitesAnswer from '../testdata/vaccinationSites.json'
import { Steps } from './HomePage.jsx'

const COUNTIES = countiesAnswer[COUNTIES_KEY]
const CountyMap = lazy(() => import('../components/CountyMap.jsx'))

const BROOME = '36007'
const nothing = () => {}
const pieces = (names) => names.map((text, i) => ({ from: i / names.length, to: (i + 1) / names.length, text }))
const grid = makeGrid(areasAnswer[AREAS_KEY], [...sitesAnswer[SITES_KEY], ...candidatesAnswer[SITES_KEY]])
const [first, second, third] = areasAnswer[AREAS_KEY].toSorted((a, b) => a.location.coordinates[0] - b.location.coordinates[0])
const DOTS = [
  { key: 'none', kind: 'none', location: areasAnswer[AREAS_KEY].find(({ has_access: has }) => !has).location, radius: 13, label: 'An area without access' },
  { key: 'gains', kind: 'gains', location: first.location, radius: 13, label: 'An area that gains access' },
  { key: 'served', kind: 'served', location: second.location, radius: 13, label: 'An area with access' },
  { key: 'vaccination', kind: 'vaccination', location: sitesAnswer[SITES_KEY][0].location, radius: 3.5, label: 'A vaccination site' },
  { key: 'candidate', kind: 'candidate', location: candidatesAnswer[SITES_KEY][9].location, radius: 3.5, label: 'A candidate site' },
  { key: 'chosen-1', kind: 'chosen', location: third.location, number: 1, label: 'A site of a plan' },
]
const COUNTS = { none: 12, gains: 7, served: 1045, chosen: 6, vaccination: 36, candidate: 78 }
const ROWS = [
  { key: '1', kind: 'none', square: 'C4', name: 'Area 126', town: 'Kirkwood', people: 5481 },
  { key: '2', kind: 'gains', square: 'B1', name: 'Area 119.01', town: 'Whitney Point', people: 2809, by: 6 },
  { key: '3', kind: 'served', square: 'B4', name: 'Area 1', people: 3180 },
]
const DETAILS = [
  { key: areasAnswer[AREAS_KEY][0].id, name: 'Area 1', people: 1 },
  { kind: 'vaccination', name: 'CVS Albany LLC', address: '138 Vestal Pkwy W, Vestal, NY 13850-1542' },
  { kind: 'candidate', name: 'Broome County Public Library', address: '185 Court Street, Binghamton, NY 13901', type: 'library' },
  { kind: 'chosen', name: 'F P Donnelly School', number: 1, doses: 250, gain: 10489 },
]
const ANSWERS = [
  answer({ county: 'St. Lawrence', people: 55289, total: 108505, radius: 5 }), answer({ county: 'Kings', people: 0, total: 1, radius: 5 }),
  answer({ county: 'Hamilton', people: 5107, total: 5107, radius: 5 }), answer({ county: 'Broome', people: 1, total: 198683, radius: 5 }),
  planAnswer({ county: 'Broome', people: 32422, radius: 5 }), planAnswer({ county: 'Broome', people: 0, radius: 5 }),
]

function Switches() {
  const [hidden, setHidden] = useState({ vaccination: false, candidate: true })
  return <Legend counts={COUNTS} hidden={hidden} onToggle={(kind) => setHidden({ ...hidden, [kind]: !hidden[kind] })} />
}

function Areas(props) {
  const [picked, setPicked] = useState('2')
  return <div className="areas"><AreasTable areas={ROWS} radius={5} squares plan={false} picked={picked} onPick={setPicked} {...props} /></div>
}

function Dots(props) {
  const [picked, setPicked] = useState('none')
  return (
    <Suspense fallback={<MapFrame across={[]} down={[]} />}>
      <CountyMap place={BROOME} dots={DOTS} label="Broome County" radius={5} picked={picked} onPick={setPicked} {...props} />
    </Suspense>
  )
}

function Example() {
  const [planned, setPlanned] = useState(false)
  return (
    <>
      <DotMap {...example} planned={planned} label="The example" />
      <PlanSwitch planned={planned} onChange={setPlanned} label="With three mobile units">
        {planned ? 'With a plan.' : 'As it is today.'}
      </PlanSwitch>
    </>
  )
}

// the parts of the map page and the home page, for the page Parts
export const MAP_PARTS = {
  'K21 Frame': (
    <>
      <MapFrame across={pieces(['A', 'B', 'C', '', 'E'])} down={pieces(['1', '2', '3'])} />
      <p>Without squares:</p>
      <MapFrame across={[]} down={[]} />
    </>
  ),
  'K22 to K28 Map, marks, streets, buttons, scale': <Dots grid={grid} />,
  'K22 Map without squares': <Dots />,
  'K29 Answer': ANSWERS.map(({ title, text }) => (
    <div key={title} className="answer">
      <h3>{title}</h3>
      <p>{text}</p>
    </div>
  )),
  'K30 County box': (
    <>
      <CountyPicker form={{ data: formAnswer[FORM_KEY], error: null }} county={BROOME} onPick={nothing} />
      <CountyPicker form={{ data: null, error: null }} county={BROOME} onPick={nothing} />
      <CountyPicker form={{ data: null, error: NO_ANSWER_MSG, loading: false, reload: nothing }} county={BROOME} />
    </>
  ),
  'K33 Legend with switches': <div className="parts-narrow"><Switches /></div>,
  'K33 Legend while loading': (
    <div className="parts-narrow"><Legend counts={{ none: undefined, served: undefined, vaccination: undefined }} hidden={{ vaccination: false }} onToggle={nothing} /></div>
  ),
  'K34 Areas list': <Areas />,
  'K34 Areas list with a plan': <Areas plan />,
  'K34 Areas list if everyone has access': <Areas areas={ROWS.slice(2)} />,
  'K35 and K36 Framed dot map with its switch': <Example />,
  'K37 Key map of the counties': <KeyMap counties={COUNTIES} />,
  'K38 Steps': <Steps />,
  'K39 Details of a dot': DETAILS.map((dot) => <div key={dot.name} className="parts-details"><DotDetails dot={dot} onClose={nothing} /></div>),
}
