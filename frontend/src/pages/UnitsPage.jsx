import { UNITS_PATH, getCounties, getPlaces, getUnits } from '../api/client.js'
import LoadError from '../components/LoadError.jsx'
import Records from '../components/Records.jsx'
import Title from '../components/Title.jsx'
import { useMemo } from 'react'
import { HOURS, INT, NUMERIC, START, YES_NO } from '../form.js'
import { formatCount, formatHours } from '../format.js'
import { UNITS } from '../pages.js'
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
  { fld_nm: 'base_location', question: 'Base, where its routes start', input_type: START },
  { fld_nm: 'operating_window', question: 'Working hours', input_type: HOURS },
]

const COLUMNS = [
  ['Name', (unit) => unit.name],
  ['Doses for a campaign', (unit) => formatCount(unit.dose_capacity)],
  ['Status', (unit) => (unit.active ? READY : NOT_READY)],
  ['Working hours', (unit) => formatHours(unit.operating_window)],
  ['Base (latitude, longitude)', (unit) => unit.base_location.coordinates.toReversed().join(', ')],
]

export const TEXTS = {
  add: 'Add mobile unit',
  error: 'Could not load the mobile units',
  none: 'No mobile units yet',
}

// the vehicles and teams that run the clinics. the county is only for where a new
// one starts
function UnitsPage({ county, countyPicker }) {
  const counties = useLoad(getCounties)
  const places = useLoad(getPlaces, county)
  const center = counties.data?.find(({ fips }) => fips === county)?.location
  // a place of its own is picked on a map of the county
  const around = useMemo(() => [center, ...(places.data?.values() ?? [])].filter(Boolean), [center, places.data])
  const fields = useMemo(() => FIELDS.map((field) => (
    field.input_type === START ? { ...field, center, places: places.data, around } : field)), [center, places.data, around])

  return (
    <section>
      <Title>{UNITS.title}</Title>
      {countyPicker}
      <p>{START_HINT}</p>
      {counties.error && <LoadError what={CENTERS_ERROR} loaded={counties} />}
      {places.error && <LoadError what={PLACES_ERROR} loaded={places} />}
      <Records load={getUnits} path={UNITS_PATH} fields={fields} columns={COLUMNS} texts={TEXTS} />
    </section>
  )
}

export default UnitsPage
