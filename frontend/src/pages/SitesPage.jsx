import { useState } from 'react'
import { SITES_PATH, getSites } from '../api/client.js'
import Records from '../components/Records.jsx'
import { INT, NUMERIC, POINT, YES_NO } from '../form.js'
import { formatCount } from '../format.js'

export const OPEN = 'Open'
export const CLOSED = 'Closed'

const NAME = { fld_nm: 'name', question: 'Name' }
// some sites have none
const ADDRESS = { fld_nm: 'address', question: 'Address', optional: true }
const CAPACITY = {
  fld_nm: 'capacity', question: 'Capacity (doses)', input_type: NUMERIC, typecast: INT, low_value: 0,
}
const LOCATION = { fld_nm: 'location', question: 'Location', input_type: POINT }

const FIRST_COLUMNS = [[NAME.question, (site) => site.name], [ADDRESS.question, (site) => site.address]]
const CAPACITY_COLUMN = [CAPACITY.question, (site) => formatCount(site.capacity)]

// the kinds of sites, each with its form and table
export const KINDS = {
  vaccination: {
    title: 'Vaccination sites',
    path: SITES_PATH,
    load: getSites,
    fields: [
      NAME, ADDRESS, CAPACITY, LOCATION,
      { fld_nm: 'active', question: OPEN, input_type: YES_NO, default: true },
    ],
    columns: [
      ...FIRST_COLUMNS, CAPACITY_COLUMN, ['Status', (site) => (site.active ? OPEN : CLOSED)]],
    texts: {
      add: 'Add vaccination site',
      error: 'Could not load the vaccination sites',
      none: 'This county has no vaccination sites',
    },
  },
}

// a county's code starts with its state's
const STATE_DIGITS = 2

// the existing vaccination sites of a county
function SitesPage({ county, countyPicker }) {
  const [kind, setKind] = useState('vaccination')
  const [waiting, setWaiting] = useState(false)
  const { path, load, fields, columns, texts } = KINDS[kind]

  return (
    <section>
      <h2>Sites</h2>
      {/* another list would hide why a change was refused */}
      <fieldset className="plain" disabled={waiting}>
        {countyPicker}
        <p className="tabs">
          {Object.entries(KINDS).map(([name, { title }]) => (
            <button key={name} type="button" aria-pressed={name === kind} onClick={() => setKind(name)}>
              {title}
            </button>
          ))}
        </p>
      </fieldset>
      {/* starts fresh for each kind and county */}
      <Records
        key={kind + county}
        load={load}
        arg={county}
        path={path}
        fields={fields}
        fixed={{ county_fips: county, state_fips: county.slice(0, STATE_DIGITS) }}
        columns={columns}
        texts={texts}
        onWaiting={setWaiting}
      />
    </section>
  )
}

export default SitesPage
