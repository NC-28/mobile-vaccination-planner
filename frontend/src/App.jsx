import { Suspense, lazy, useState } from 'react'
import { Link, NavLink, Navigate, Route, Routes } from 'react-router-dom'
import { setAccount, useAccount, useLoginEnded } from './account.js'
import { getForm } from './api/client.js'
import CampaignsPage from './pages/CampaignsPage.jsx'
import SitesPage from './pages/SitesPage.jsx'
import MapPage from './pages/MapPage.jsx'
import ResultsPage from './pages/ResultsPage.jsx'
import UnitsPage from './pages/UnitsPage.jsx'
import AccountForm, { LOG_IN } from './components/AccountForm.jsx'
import ApiStatus from './components/ApiStatus.jsx'
import CountyPicker from './components/CountyPicker.jsx'
import useLoad from './useLoad.js'

// broome county, the demo county
export const DEFAULT_COUNTY = '36007'
export const LOG_OUT = 'Log out'
export const ENDED_MSG =
  "Your login has ended, so please log in again. If you were saving something, it wasn't saved."

// every part of the design, only with the development server. the build leaves it out
const PartsPage = import.meta.env.DEV && lazy(() => import('./pages/PartsPage.jsx'))

function App() {
  const account = useAccount()
  const loginEnded = useLoginEnded()
  const form = useLoad(getForm)
  // kept here so it stays picked on every page
  const [county, setCounty] = useState(DEFAULT_COUNTY)
  const countyPicker = <CountyPicker form={form} county={county} onPick={setCounty} />
  // the form to log in, until there's an account to show the page for
  const withAccount = (page) => (account ? page : <AccountForm />)

  return (
    <>
      <header>
        <h1>Mobile Vaccination Planner</h1>
        <nav>
          <NavLink to="/campaigns">Campaigns</NavLink>
          <NavLink to="/sites">Sites</NavLink>
          <NavLink to="/map">Map</NavLink>
          <NavLink to="/units">Mobile units</NavLink>
          {/* any private page would do */}
          {!account && <Link to="/campaigns">{LOG_IN}</Link>}
        </nav>
        {account && (
          <p className="account">
            {account.username}
            <button type="button" onClick={() => setAccount(null)}>{LOG_OUT}</button>
          </p>
        )}
        <ApiStatus />
      </header>
      {loginEnded && <p className="warning" role="alert">{ENDED_MSG}</p>}
      {/* starts fresh for each account, so nothing of the last person stays */}
      <main key={account?.username ?? ''}>
        <Routes>
          <Route path="/campaigns" element={withAccount(<CampaignsPage form={form} county={county} />)} />
          <Route path="/sites" element={<SitesPage county={county} countyPicker={countyPicker} />} />
          <Route path="/map" element={<MapPage form={form} county={county} countyPicker={countyPicker} />} />
          <Route path="/campaigns/:id/results" element={withAccount(<ResultsPage form={form} />)} />
          <Route
            path="/units"
            element={withAccount(<UnitsPage county={county} countyPicker={countyPicker} />)}
          />
          {PartsPage && <Route path="/parts" element={<Suspense><PartsPage /></Suspense>} />}
          {/* visitors start on the map, and go there from an unknown address */}
          <Route path="*" element={<Navigate to={account ? '/campaigns' : '/map'} replace />} />
        </Routes>
      </main>
    </>
  )
}

export default App
