import { useState } from 'react'
import { SITES_KEY } from '../api/client.js'
import Icon from '../components/Icon.jsx'
import ListTools from '../components/ListTools.jsx'
import { Cell, Row, Table } from '../components/Table.jsx'
import candidatesAnswer from '../testdata/candidateSites.json'
import sitesAnswer from '../testdata/vaccinationSites.json'
import { KINDS, shown } from './SitesPage.jsx'
import { TEXTS } from './UnitsPage.jsx'

const SITES = sitesAnswer[SITES_KEY]
const LONG = 'A pharmacy with a very long name '.padEnd(200, 'that goes on and on ')
// more than 100, like a county with many
const MANY = Array.from({ length: 120 }, (_, i) => ({ ...candidatesAnswer[SITES_KEY][i % 78], id: String(i) }))
const ORDERS = { Name: (a, b) => shown(a, a.name).localeCompare(shown(b, b.name)) }

function table(rows) {
  return (
    <Table head={['Name', 'Address', 'Status', '']}>
      {rows.map((site) => (
        <Row key={site.id}>
          <Cell label="Name" name>{shown(site, site.name)}</Cell>
          <Cell label="Address">{shown(site, site.address)}</Cell>
          <Cell label="Status">{site.active === false ? 'Closed' : 'Open'}</Cell>
          <Cell buttons>
            {site.owner && (
              <span className="strip">
                <button type="button">Edit</button>
                <button type="button" className="quiet">Delete</button>
              </span>
            )}
          </Cell>
        </Row>
      ))}
    </Table>
  )
}

function Kinds({ off }) {
  const [kind, setKind] = useState('vaccination')
  return (
    <span className="strip kinds">
      {Object.entries(KINDS).map(([name, { title }]) => (
        <button key={name} type="button" disabled={off} aria-pressed={name === kind} onClick={() => setKind(name)}>
          {title}
        </button>
      ))}
    </span>
  )
}

// the parts of a list, for the page Parts
export const LIST_PARTS = {
  'K51 Table': table([
    ...SITES.slice(0, 3),
    { id: 'own', name: LONG, address: '', active: false, owner: 'planner' },
  ]),
  'K52 and K53 Search, sort and show all': <ListTools records={MANY} orders={ORDERS}>{table}</ListTools>,
  'K54 Kind switch': (
    <>
      <p><Kinds /></p>
      <p><Kinds off /></p>
    </>
  ),
  'K55 Empty list': [KINDS.vaccination.texts.none, KINDS.candidate.texts.none, TEXTS.none].map((text) => <p key={text}>{text}</p>),
  'K56 Saved message': (
    <p className="saved">
      <Icon name="check" size={20} />
      Van 4 added.
    </p>
  ),
}
