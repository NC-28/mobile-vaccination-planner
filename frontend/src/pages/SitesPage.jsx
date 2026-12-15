import { useState } from 'react'
import { getSites } from '../api/client.js'
import AddSiteForm from '../components/AddSiteForm.jsx'
import SitesTable from '../components/SitesTable.jsx'
import useLoad from '../useLoad.js'

export const LOADING_MSG = 'Loading sites…'
export const ERROR_MSG = 'Could not load sites'

// lists one county's vaccination sites from the backend
function SitesPage({ county, countyPicker }) {
  const { data, error } = useLoad(getSites, county)
  const [added, setAdded] = useState([])
  const loading = !data && !error
  const sites = [...(data ?? []), ...added.filter((site) => site.county_fips === county)]

  // new sites start active, and only stay on this page until they can be saved
  function addSite(site) {
    const newSite = { ...site, id: String(Date.now()), active: true, county_fips: county }
    setAdded((current) => [...current, newSite])
  }

  return (
    <section>
      <h2>Sites</h2>
      {countyPicker}
      <AddSiteForm onAdd={addSite} />
      {loading && <p>{LOADING_MSG}</p>}
      {error && <p className="error">{`${ERROR_MSG}: ${error}`}</p>}
      {!loading && <SitesTable sites={sites} />}
    </section>
  )
}

export default SitesPage
