import { formatCount, formatName } from '../format.js'
import { Cell, Row, Table } from './Table.jsx'

export const NO_SITES_MSG =
  "No site was chosen: either no mobile unit works on those days, there are no doses, or no clinic would give more people access."
export const LEAVE_OUT_HEADER = 'Leave out'
export const SITES_TITLE = 'Where the clinics go'
const HEAD = ['Site', 'Name', 'Address', 'People who gain access', 'Doses', 'Areas that gain access', LEAVE_OUT_HEADER]

// the number of a plan's site, as on its map
export function StopMark({ children }) {
  return <span className="stop-mark">{children}</span>
}

// table of the sites the optimizer picked, in the order it picked them, with a box to leave each one out
// of the next simulation. leftOut has the ids of the ticked ones, and exists says if a site hasn't been
// deleted since
function SelectedSitesTable({ sites, leftOut, exists, onToggle }) {
  if (sites.length === 0) {
    return <p>{NO_SITES_MSG}</p>
  }

  return (
    <Table label={SITES_TITLE} head={HEAD} numbers={HEAD.slice(3, 6)}>
      {sites.map((site, i) => (
        <Row key={site.site_id}>
          <Cell mark><StopMark>{i + 1}</StopMark></Cell>
          <Cell name>{formatName(site.name)}</Cell>
          <Cell label={HEAD[2]}>{formatName(site.address)}</Cell>
          <Cell label={HEAD[3]} number>{formatCount(site.gain)}</Cell>
          <Cell label={HEAD[4]} number>{formatCount(site.doses)}</Cell>
          <Cell label={HEAD[5]} number>{site.new_area_ids.length}</Cell>
          <Cell label={LEAVE_OUT_HEADER}>
            <label className="leave-out">
              <input
                type="checkbox"
                aria-label={`${LEAVE_OUT_HEADER} ${formatName(site.name)}`}
                checked={leftOut.includes(site.site_id)}
                disabled={!exists(site.site_id)}
                onChange={() => onToggle(site.site_id)}
              />
            </label>
          </Cell>
        </Row>
      ))}
    </Table>
  )
}

export default SelectedSitesTable
