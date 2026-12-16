import { UNITS_PATH, getUnits } from '../api/client.js'
import Records from '../components/Records.jsx'
import { HOURS, INT, NUMERIC, POINT, YES_NO } from '../form.js'
import { formatCount, formatHours } from '../format.js'

export const READY = 'Ready'
export const NOT_READY = "Can't be sent out"

const FIELDS = [
  { fld_nm: 'name', question: 'Name' },
  {
    fld_nm: 'dose_capacity', question: 'Doses for a campaign',
    input_type: NUMERIC, typecast: INT, low_value: 1,
  },
  { fld_nm: 'active', question: 'Can be sent out', input_type: YES_NO, default: true },
  { fld_nm: 'base_location', question: 'Base, where its routes start', input_type: POINT },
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

// the vehicles and teams that run the clinics
function UnitsPage() {
  return (
    <section>
      <h2>Mobile units</h2>
      <Records load={getUnits} path={UNITS_PATH} fields={FIELDS} columns={COLUMNS} texts={TEXTS} />
    </section>
  )
}

export default UnitsPage
