import { useEffect, useRef, useState } from 'react'
import { FORM_KEY, SITES_KEY, UNITS_KEY } from '../api/client.js'
import FieldsForm from '../components/FieldsForm.jsx'
import MapFrame from '../components/MapFrame.jsx'
import Message from '../components/Message.jsx'
import PointPicker, { NO_PICKER_MSG } from '../components/PointPicker.jsx'
import { HOURS, NUMERIC, POINT, START, YES_NO } from '../form.js'
import { formatName } from '../format.js'
import candidatesAnswer from '../testdata/candidateSites.json'
import formAnswer from '../testdata/form.json'
import unitsAnswer from '../testdata/units.json'
import sitesAnswer from '../testdata/vaccinationSites.json'
import { withUnits } from '../units.js'

const LONG = (what) => `${what} with a very long name `.padEnd(200, 'that goes on and on ')
const REASON = "The API can't be reached"
const nothing = async () => {}
const SITES = [...candidatesAnswer[SITES_KEY], ...sitesAnswer[SITES_KEY]]
const AROUND = SITES.map(({ location }) => location)
const [VAN, OTHER_VAN, THIRD_VAN] = unitsAnswer[UNITS_KEY]
const UNITS = [VAN, { ...OTHER_VAN, name: LONG('Mobile unit 2') }, { ...THIRD_VAN, active: false }]
const CAMPAIGN = withUnits(formAnswer[FORM_KEY], UNITS, [THIRD_VAN.id, 'deleted'])
const [, COUNTY, DOSES, TICKS, FIRST_DAY, LAST_DAY] = CAMPAIGN
// as the campaign form will say it
const beforeFirst = ({ first_day: first, last_day: last }) => (
  first && last && last < first ? { last_day: 'The last day is before the first day.' } : {})

const NAME = { fld_nm: 'name', question: 'Name' }
const WITH_HINT = { ...DOSES, hint: 'All you have. A loaded site gets up to 250.' }
const HOURS_FIELD = { fld_nm: 'hours', question: 'Working hours', input_type: HOURS }
const OPEN = { fld_nm: 'active', question: 'Can be sent out', input_type: YES_NO, default: true }
const BASE = {
  fld_nm: 'base', question: 'Base, where its routes start', input_type: START, around: AROUND,
  center: { type: 'Point', coordinates: [-75.936264, 42.120758] },
  places: new Map(SITES.map(({ name, location }) => [formatName(name), location])),
}
const PLACE = { fld_nm: 'location', question: 'Location', input_type: POINT, around: AROUND }

// a form that was sent once as it is, so that it says what's wrong
function Tried({ children }) {
  const box = useRef(null)
  useEffect(() => box.current.querySelector('form').requestSubmit(), [])
  return <div ref={box}>{children}</div>
}

// sends for 3 seconds, then works or is refused
const slowly = (works) => () => new Promise((yes, no) => {
  setTimeout(() => (works ? yes() : no(new Error(REASON))), 3000)
})

function Picker({ start }) {
  const [value, setValue] = useState(start)
  return <PointPicker value={value} around={AROUND} onChange={setValue} />
}

const form = (fields, values) => <FieldsForm fields={fields} values={values} submitLabel="Save" onSubmit={nothing} />

// the parts of a form, for the page Parts
export const FORM_PARTS = {
  'K40 Field': (
    <>
      {form([WITH_HINT])}
      <Tried>{form([WITH_HINT], { available_doses: 0 })}</Tried>
      {/* while something else is sent */}
      <FieldsForm fields={[WITH_HINT]} values={{ available_doses: 1500 }} submitLabel="Save" disabled onSubmit={nothing} />
    </>
  ),
  'K41 Text box': (
    <>
      {form([NAME])}
      {form([NAME], { name: LONG('Broome flu clinics') })}
      <Tried>{form([NAME])}</Tried>
    </>
  ),
  'K42 Number box': (
    <>
      {form([DOSES], { available_doses: 1500 })}
      <Tried>{form([DOSES], { available_doses: 0 })}</Tried>
      <Tried>{form([DOSES], { available_doses: 2.5 })}</Tried>
      <Tried>{form([{ fld_nm: 'radius', question: 'Radius (km)', input_type: NUMERIC }], { radius: '' })}</Tried>
    </>
  ),
  'K43 Date box': (
    <>
      {form([FIRST_DAY])}
      {form([FIRST_DAY], { first_day: '2027-01-11' })}
      <Tried>{form([LAST_DAY])}</Tried>
      <Tried>
        <FieldsForm
          fields={[FIRST_DAY, LAST_DAY]}
          values={{ first_day: '2027-01-12', last_day: '2027-01-11' }}
          check={beforeFirst}
          submitLabel="Save"
          onSubmit={nothing}
        />
      </Tried>
    </>
  ),
  'K44 Days and hours': (
    <>
      {form([HOURS_FIELD], { hours: { days: ['Mon', 'Tue', 'Wed', 'Thu', 'Fri'], start: '09:00', end: '17:00' } })}
      <Tried>{form([HOURS_FIELD], { hours: { days: [], start: '09:00', end: '17:00' } })}</Tried>
      <Tried>{form([HOURS_FIELD], { hours: { days: ['Sat'], start: '17:00', end: '09:00' } })}</Tried>
    </>
  ),
  'K45 Choice': (
    <>
      {form([COUNTY], { county_fips: '36089' })}
      {form([COUNTY], { county_fips: '99999' })}
    </>
  ),
  'K46 Tick box': (
    <>
      {form([OPEN])}
      {form([OPEN], { active: false })}
      <FieldsForm fields={[OPEN]} submitLabel="Save" disabled onSubmit={nothing} />
    </>
  ),
  'K47 Tick list': (
    <>
      {form([TICKS], { unit_ids: [VAN.id, THIRD_VAN.id, 'deleted'] })}
      <Tried>{form([TICKS], { unit_ids: [] })}</Tried>
    </>
  ),
  'K48 Place on the map': (
    // as wide as a form
    <div className="parts-form">
      <div className="point-picker"><MapFrame across={[]} down={[]} /></div>
      <Picker start={null} />
      <Picker start={SITES[0].location.coordinates} />
      <div className="point-picker"><Message error>{NO_PICKER_MSG}</Message></div>
      {form([PLACE], { location: SITES[1].location })}
    </div>
  ),
  'K49 Start of a mobile unit': (
    <>
      {form([BASE])}
      {form([{ ...BASE, center: undefined, places: null }])}
      {form([BASE], { base: SITES[2].location })}
    </>
  ),
  'K50 Sending': (
    <>
      <FieldsForm fields={[NAME]} values={{ name: 'Refused after 3 seconds' }} submitLabel="Save" onSubmit={slowly(false)} onCancel={nothing} />
      <FieldsForm fields={[NAME]} values={{ name: 'Sent after 3 seconds' }} submitLabel="Save" onSubmit={slowly(true)} />
    </>
  ),
}
