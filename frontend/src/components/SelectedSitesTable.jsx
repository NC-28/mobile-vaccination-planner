import { formatCount } from '../format.js'

export const NO_SITES_MSG =
  "No site was chosen: either no mobile unit works on those days, there are no doses, or no clinic would give more people access."
export const LEAVE_OUT_HEADER = 'Leave out'

// table of the sites the optimizer picked, with a box to leave each one out
// of the next simulation. leftOut has the ids of the ticked ones, and exists
// says if a site hasn't been deleted since
function SelectedSitesTable({ sites, leftOut, exists, onToggle }) {
  if (sites.length === 0) {
    return <p>{NO_SITES_MSG}</p>
  }

  return (
    <table className="data-table">
      <thead>
        <tr>
          <th>Site</th>
          <th>Address</th>
          <th>People who gain access</th>
          <th>Doses</th>
          <th>Areas covered</th>
          <th>{LEAVE_OUT_HEADER}</th>
        </tr>
      </thead>
      <tbody>
        {sites.map((site) => (
          <tr key={site.site_id}>
            <td>{site.name}</td>
            <td>{site.address}</td>
            <td>{formatCount(site.gain)}</td>
            <td>{formatCount(site.doses)}</td>
            <td>{site.new_area_ids.length}</td>
            <td>
              <input
                type="checkbox"
                aria-label={`${LEAVE_OUT_HEADER} ${site.name}`}
                checked={leftOut.includes(site.site_id)}
                disabled={!exists(site.site_id)}
                onChange={() => onToggle(site.site_id)}
              />
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

export default SelectedSitesTable
