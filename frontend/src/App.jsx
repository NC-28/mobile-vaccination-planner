import { useState } from 'react'
import { NavLink, Navigate, Route, Routes } from 'react-router-dom'
import { getForm } from './api/client.js'
import CampaignsPage from './pages/CampaignsPage.jsx'
import SitesPage from './pages/SitesPage.jsx'
import MapPage from './pages/MapPage.jsx'
import ResultsPage from './pages/ResultsPage.jsx'
import UnitsPage from './pages/UnitsPage.jsx'
import ApiStatus from './components/ApiStatus.jsx'
import CountyPicker from './components/CountyPicker.jsx'
import useLoad from './useLoad.js'

// broome county, the demo county
export const DEFAULT_COUNTY = '36007'

function App() {
  const form = useLoad(getForm)
  // kept here so it stays picked on every page
  const [county, setCounty] = useState(DEFAULT_COUNTY)
  const countyPicker = <CountyPicker form={form} county={county} onPick={setCounty} />

  return (
    <>
      <header>
        <h1>Mobile Vaccination Planner</h1>
        <nav>
          <NavLink to="/campaigns">Campaigns</NavLink>
          <NavLink to="/sites">Sites</NavLink>
          <NavLink to="/map">Map</NavLink>
          <NavLink to="/units">Mobile units</NavLink>
        </nav>
        <ApiStatus />
      </header>
      <main>
        <Routes>
          {/* start on the campaigns page, and go there from an unknown address */}
          <Route path="/campaigns" element={<CampaignsPage form={form} county={county} />} />
          <Route path="/sites" element={<SitesPage county={county} countyPicker={countyPicker} />} />
          <Route path="/map" element={<MapPage form={form} county={county} countyPicker={countyPicker} />} />
          <Route path="/campaigns/:id/results" element={<ResultsPage form={form} />} />
          <Route path="/units" element={<UnitsPage county={county} countyPicker={countyPicker} />} />
          <Route path="*" element={<Navigate to="/campaigns" replace />} />
        </Routes>
      </main>
    </>
  )
}

export default App
