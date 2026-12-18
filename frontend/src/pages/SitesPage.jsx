import { useState } from 'react'
import { useAccount } from '../account.js'
import { CANDIDATES_PATH, SITES_PATH, getCandidateSites, getSites } from '../api/client.js'
import Records from '../components/Records.jsx'
import Title from '../components/Title.jsx'
import { HOURS, INT, NUMERIC, POINT, YES_NO } from '../form.js'
import { formatCount, formatHours } from '../format.js'
import { SITES } from '../pages.js'

export const OPEN = 'Open'
export const CLOSED = 'Closed'
export const ADDED_BY = 'Added by'
export const YOU = 'You'

// SITE_TYPES in candidate_sites/query.py
export const SITE_TYPES = {
  library: 'Library',
  college: 'College',
  school: 'School',
  town_hall: 'Town hall',
  community_center: 'Community center',
}

const NAME = { fld_nm: 'name', question: 'Name' }
// some sites have none
const ADDRESS = { fld_nm: 'address', question: 'Address', optional: true }
const CAPACITY = {
  fld_nm: 'capacity', question: 'Capacity (doses)', input_type: NUMERIC, typecast: INT, low_value: 0,
}
const LOCATION = { fld_nm: 'location', question: 'Location', input_type: POINT }

const FIRST_COLUMNS = [[NAME.question, (site) => site.name], [ADDRESS.question, (site) => site.address]]
// only with an account. nobody sees a site that someone else added, and the loaded
// ones have no owner
const OWNER_COLUMN = [ADDED_BY, (site) => (site.owner ? YOU : '')]
const CAPACITY_COLUMN = [CAPACITY.question, (site) => formatCount(site.capacity)]

// the two kinds of sites, each with its form and table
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
  candidate: {
    title: 'Candidate sites',
    path: CANDIDATES_PATH,
    load: getCandidateSites,
    fields: [
      NAME, ADDRESS,
      { fld_nm: 'site_type', question: 'Type', choices: SITE_TYPES },
      CAPACITY, LOCATION,
      {
        fld_nm: 'availability', question: 'Opening hours', hint: 'Leave them blank if it can host a clinic at any time.',
        input_type: HOURS, optional: true,
      },
    ],
    columns: [
      ...FIRST_COLUMNS, ['Type', (site) => SITE_TYPES[site.site_type] ?? site.site_type],
      CAPACITY_COLUMN, ['Opening hours', (site) => formatHours(site.availability)]],
    texts: {
      add: 'Add candidate site',
      error: 'Could not load the candidate sites',
      none: 'This county has no candidate sites',
    },
  },
}

// a county's code starts with its state's
const STATE_DIGITS = 2

// the existing vaccination sites of a county, and the places that could host a
// clinic
function SitesPage({ county, countyPicker }) {
  const account = useAccount()
  const [kind, setKind] = useState('vaccination')
  const [waiting, setWaiting] = useState(false)
  const { path, load, fields, columns, texts } = KINDS[kind]

  return (
    <section>
      <Title>{SITES.title}</Title>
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
        columns={account ? [...columns, OWNER_COLUMN] : columns}
        texts={texts}
        onWaiting={setWaiting}
      />
    </section>
  )
}

export default SitesPage
