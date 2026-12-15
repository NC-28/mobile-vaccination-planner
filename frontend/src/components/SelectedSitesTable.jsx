import { formatCount } from '../format.js'

export const NO_SITES_MSG =
  'No site was chosen: either a limit is 0, or no clinic would give more people access.'

// table of the sites the optimizer picked
function SelectedSitesTable({ sites }) {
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
          </tr>
        ))}
      </tbody>
    </table>
  )
}

export default SelectedSitesTable
