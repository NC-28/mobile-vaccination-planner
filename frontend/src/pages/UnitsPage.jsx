import { useEffect, useMemo, useRef, useState } from 'react'
import { UNITS_PATH, getAllSites, getCounties, getPlaces, getUnits } from '../api/client.js'
import LoadError from '../components/LoadError.jsx'
import Records from '../components/Records.jsx'
import Title from '../components/Title.jsx'
import { HOURS, INT, NUMERIC, START, YES_NO } from '../form.js'
import { formatCount, formatHours } from '../format.js'
import { UNITS } from '../pages.js'
import { baseLabel, nearestCounty } from '../units.js'
import useLoad from '../useLoad.js'

export const READY = 'Ready'
export const NOT_READY = "Can't be sent out"
export const CENTERS_ERROR = 'Could not load the center of the county'
export const PLACES_ERROR = 'Could not load the places in the county'
export const START_HINT =
  'A new unit starts from the center of this county, unless you pick another place. The units you already have stay where they are.'

const FIELDS = [
  { fld_nm: 'name', question: 'Name' },
  {
    fld_nm: 'dose_capacity', question: 'Doses for a campaign',
    input_type: NUMERIC, typecast: INT, low_value: 1,
  },
  { fld_nm: 'active', question: 'Can be sent out', input_type: YES_NO, default: true },
  { fld_nm: 'base_location', question: 'Base, where its routes start', input_type: START, hint: START_HINT },
  { fld_nm: 'operating_window', question: 'Working hours', input_type: HOURS },
]

const COLUMNS = [
  ['Name', (unit) => unit.name],
  ['Doses for a campaign', (unit) => formatCount(unit.dose_capacity), 'number'],
  ['Status', (unit) => (unit.active ? READY : NOT_READY)],
  ['Working hours', (unit) => formatHours(unit.operating_window), 'whole'],
]

export const TEXTS = {
  add: 'Add mobile unit',
  error: 'Could not load the mobile units',
  none: 'No mobile units yet. Add the first one with the form below.',
  list: 'Your mobile units',
  form: 'New mobile unit',
  new: 'New mobile unit',
}

// the vehicles and teams that run the clinics. the county is only for where a new
// one starts
function UnitsPage({ county, countyPicker }) {
  const units = useLoad(getUnits)
  const counties = useLoad(getCounties)
  const places = useLoad(getPlaces, county)
  const center = counties.data?.find(({ fips }) => fips === county)?.location
  // a place of its own is picked on a map of the county
  const around = useMemo(() => [center, ...(places.data?.values() ?? [])].filter(Boolean), [center, places.data])
  const fields = useMemo(() => FIELDS.map((field) => (
    field.input_type === START ? { ...field, center, places: places.data, around } : field)), [center, places.data, around])
  // the sites of each county where a base is, to name the place it's at. until they're there, or if they
  // can't be loaded, a base shows its latitude and longitude
  const [near, setNear] = useState({})
  const asked = useRef(new Set())
  const countyOf = (unit) => nearestCounty(unit.base_location, counties.data ?? [])?.fips

  useEffect(() => {
    for (const unit of units.data ?? []) {
      const fips = counties.data && nearestCounty(unit.base_location, counties.data)?.fips
      if (fips && !asked.current.has(fips)) {
        asked.current.add(fips)
        getAllSites(fips).then((sites) => setNear((before) => ({ ...before, [fips]: sites })), () => {})
      }
    }
  }, [units.data, counties.data])

  const columns = [
    ...COLUMNS, ['Base', (unit) => baseLabel(unit.base_location, counties.data ?? [], near[countyOf(unit)])]]

  return (
    <section className="list-page">
      <Title>{UNITS.title}</Title>
      <p>A mobile unit is a vehicle and its team. It has a base, days and hours it works, and doses it carries for a campaign.</p>
      <Records
        records={units}
        path={UNITS_PATH}
        fields={fields}
        columns={columns}
        texts={TEXTS}
        above={(
          // both forms offer the places of this county
          <div className="above-form">
            {countyPicker}
            {counties.error && <LoadError what={CENTERS_ERROR} loaded={counties} />}
            {places.error && <LoadError what={PLACES_ERROR} loaded={places} />}
          </div>
        )}
      />
    </section>
  )
}

export default UnitsPage
