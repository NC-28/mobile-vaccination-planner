import { Suspense, lazy, useEffect, useRef, useState } from 'react'
import {
  Navigate, Route, Routes, useLocation, useNavigationType, useSearchParams,
} from 'react-router-dom'
import { useAccount, useLoginEnded } from './account.js'
import { getForm } from './api/client.js'
import AccountForm from './components/AccountForm.jsx'
import ApiStatus from './components/ApiStatus.jsx'
import CountyPicker from './components/CountyPicker.jsx'
import ErrorPage from './components/ErrorPage.jsx'
import Footer from './components/Footer.jsx'
import Header, { CONTENT } from './components/Header.jsx'
import Message from './components/Message.jsx'
import { safeNext } from './next.js'
import { CAMPAIGNS, LOGIN, MAP, PRIVATE_PATHS, RESULTS, SIGNUP, SITES, UNITS } from './pages.js'
import CampaignsPage from './pages/CampaignsPage.jsx'
import MapPage from './pages/MapPage.jsx'
import NotFoundPage from './pages/NotFoundPage.jsx'
import ResultsPage from './pages/ResultsPage.jsx'
import SitesPage from './pages/SitesPage.jsx'
import UnitsPage from './pages/UnitsPage.jsx'
import useLoad from './useLoad.js'

// broome county, the demo county
export const DEFAULT_COUNTY = '36007'
export const ENDED_MSG =
  "Your login has ended, so please log in again. If you were saving something, it wasn't saved."

// every part of the design, only with the development server. the build leaves it out
const PartsPage = import.meta.env.DEV && lazy(() => import('./pages/PartsPage.jsx'))

// another page opens at its top, with the focus on its title, or on <main> while it's still loading. on
// the way back, the browser scrolls to the old place itself
function PageChange() {
  const { pathname } = useLocation()
  const back = useNavigationType() === 'POP'
  const last = useRef(pathname)

  useEffect(() => {
    if (last.current === pathname) {
      return
    }
    last.current = pathname
    // the first page can be a redirect. nobody has done anything yet, so the focus stays with the browser
    if (navigator.userActivation?.hasBeenActive === false) {
      return
    }
    if (!back) {
      window.scrollTo(0, 0)
    }
    const title = document.querySelector('h1') ?? document.getElementById(CONTENT)
    title.focus({ preventScroll: true })
  }, [pathname, back])

  return null
}

// a visitor who wants to see a private page logs in first, and then gets there
function ToLogin() {
  const { pathname, search } = useLocation()
  return <Navigate to={`${LOGIN.path}?next=${encodeURIComponent(pathname + search)}`} replace />
}

function App() {
  const account = useAccount()
  const loginEnded = useLoginEnded()
  const { pathname } = useLocation()
  const [params] = useSearchParams()
  const form = useLoad(getForm)
  // kept here so it stays picked on every page
  const [county, setCounty] = useState(DEFAULT_COUNTY)
  const countyPicker = <CountyPicker form={form} county={county} onPick={setCounty} />
  const privatePages = {
    [CAMPAIGNS.path]: <CampaignsPage form={form} county={county} />,
    [RESULTS.path]: <ResultsPage form={form} />,
    [UNITS.path]: <UnitsPage county={county} countyPicker={countyPicker} />,
  }

  return (
    <>
      <Header />
      <div className="notices">
        <ApiStatus />
        {loginEnded && <Message alert>{ENDED_MSG}</Message>}
      </div>
      {/* starts fresh for each account, so nothing of the last person stays */}
      <main key={account?.username ?? ''} id={CONTENT} tabIndex={-1}>
        <ErrorPage key={pathname}>
          <Routes>
            {/* visitors start on the map */}
            <Route path="/" element={<Navigate to={account ? CAMPAIGNS.path : MAP.path} replace />} />
            <Route path={MAP.path} element={<MapPage form={form} county={county} countyPicker={countyPicker} />} />
            <Route path={SITES.path} element={<SitesPage county={county} countyPicker={countyPicker} />} />
            {[LOGIN, SIGNUP].map((page) => (
              <Route
                key={page.path}
                path={page.path}
                element={account ? <Navigate to={safeNext(params.get('next'))} replace /> : (
                  <AccountForm key={page.title} mode={page.title} />
                )}
              />
            ))}
            {PRIVATE_PATHS.map((path) => (
              <Route key={path} path={path} element={account ? privatePages[path] : <ToLogin />} />
            ))}
            {PartsPage && <Route path="/parts" element={<Suspense><PartsPage /></Suspense>} />}
            <Route path="*" element={<NotFoundPage />} />
          </Routes>
        </ErrorPage>
      </main>
      <Footer />
      <PageChange />
    </>
  )
}

export default App
