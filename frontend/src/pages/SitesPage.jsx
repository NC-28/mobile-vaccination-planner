import { useEffect, useState } from 'react'
import { getSites } from '../api/client.js'
import AddSiteForm from '../components/AddSiteForm.jsx'
import SitesTable from '../components/SitesTable.jsx'

// broome county, the demo county, until there's a county picker
export const DEFAULT_COUNTY = '36007'
export const LOADING_MSG = 'Loading sites…'
export const ERROR_MSG = 'Could not load sites'

// lists the vaccination sites from the backend
function SitesPage() {
  const [sites, setSites] = useState([])
  const [status, setStatus] = useState('loading')

  // load the sites once when the page opens
  useEffect(() => {
    getSites(DEFAULT_COUNTY)
      .then((loaded) => {
        setSites(loaded)
        setStatus('loaded')
      })
      .catch(() => setStatus('error'))
  }, [])

  // new sites start active, and get a temporary id until the backend gives one
  function addSite(site) {
    setSites((current) => [...current, { ...site, id: String(Date.now()), active: true }])
  }

  return (
    <section>
      <h2>Sites</h2>
      <AddSiteForm onAdd={addSite} />
      {status === 'loading' && <p>{LOADING_MSG}</p>}
      {status === 'error' && <p className="error">{ERROR_MSG}</p>}
      {status !== 'loading' && <SitesTable sites={sites} />}
    </section>
  )
}

export default SitesPage
