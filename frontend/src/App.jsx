import { Suspense, lazy, useEffect, useRef, useState } from 'react'
import {
  Navigate, Route, Routes, matchPath, useLocation, useNavigationType, useSearchParams,
} from 'react-router-dom'
import { useAccount, useLoginEnded } from './account.js'
import { getForm } from './api/client.js'
import AccountForm from './components/AccountForm.jsx'
import ApiStatus from './components/ApiStatus.jsx'
import CountyPicker, { isCounty } from './components/CountyPicker.jsx'
import ErrorPage from './components/ErrorPage.jsx'
import Footer from './components/Footer.jsx'
import Header, { CONTENT } from './components/Header.jsx'
import Message from './components/Message.jsx'
import { safeNext } from './next.js'
import {
  ACCESSIBILITY, ACCOUNT, CAMPAIGNS, COUNTY_PARAM, DATA, EXAMPLE, HOME, HOW, LOGIN, MAP, PRIVACY, PRIVATE_PATHS, RESULTS, SHEETS,
  SIGNUP, SITES, UNITS,
} from './pages.js'
import CampaignsPage from './pages/CampaignsPage.jsx'
import HomePage from './pages/HomePage.jsx'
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
// the pages that come with their own file, by their address
const LATER = []

// a page that few people open, loaded when they do. preloadPage loads the one of an address before the app starts,
// and then it's there at the first render: a thenable that answers at once doesn't make react wait
function lazyPage(path, load) {
  let loaded = null
  LATER.push({ path, load: () => load().then((module) => { loaded = module }) })
  return lazy(() => (loaded ? { then: (done) => done(loaded) } : load()))
}

export function preloadPage(pathname) {
  const page = LATER.find(({ path }) => matchPath({ path, caseSensitive: true }, pathname))
  return page ? page.load() : Promise.resolve()
}

const AccountPage = lazyPage(ACCOUNT.path, () => import('./pages/AccountPage.jsx'))
const SheetsPage = lazyPage(SHEETS.path, () => import('./pages/SheetsPage.jsx'))
const TEXT_PAGES = [
  [HOW, lazyPage(HOW.path, () => import('./pages/HowPage.jsx'))],
  [DATA, lazyPage(DATA.path, () => import('./pages/DataPage.jsx'))],
  [EXAMPLE, lazyPage(EXAMPLE.path, () => import('./pages/ExamplePage.jsx'))],
  [PRIVACY, lazyPage(PRIVACY.path, () => import('./pages/PrivacyPage.jsx'))],
  [ACCESSIBILITY, lazyPage(ACCESSIBILITY.path, () => import('./pages/AccessibilityPage.jsx'))],
]
export const LOADING_PAGE = 'Loading the page…'
const loading = <p className="waiting">{LOADING_PAGE}</p>

// another page opens at its top, with the focus on its title, or on <main> while it's still loading. on
// the way back, the place is up to the browser. someone else's page starts fresh, so it gets the focus too
function PageChange({ username }) {
  const { pathname } = useLocation()
  const back = useNavigationType() === 'POP'
  const last = useRef({ pathname, username })

  useEffect(() => {
    const before = last.current
    last.current = { pathname, username }
    if (before.pathname === pathname && before.username === username) {
      return
    }
    // the first page can be a redirect. nobody has done anything yet, so the focus stays with the browser
    if (navigator.userActivation?.hasBeenActive === false) {
      return
    }
    if (before.pathname !== pathname && !back) {
      window.scrollTo(0, 0)
    }
    const title = document.querySelector('h1') ?? document.getElementById(CONTENT)
    title.focus({ preventScroll: true })
  }, [pathname, username, back])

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
  const [params, setParams] = useSearchParams()
  const form = useLoad(getForm)
  // kept here so it stays picked on every page
  const [county, setCounty] = useState(DEFAULT_COUNTY)
  // the county in the map's address counts as picked once the list has it
  const onMap = pathname === MAP.path
  const asked = onMap && form.data ? params.get(COUNTY_PARAM) : null
  const [lastAsked, setLastAsked] = useState(null)
  if (asked !== lastAsked) {
    setLastAsked(asked)
    if (isCounty(form, asked)) {
      setCounty(asked)
    }
  }

  function pickCounty(fips) {
    setCounty(fips)
    if (onMap) {
      setParams((now) => {
        now.set(COUNTY_PARAM, fips)
        return now
      }, { replace: true })
    }
  }

  const countyPicker = <CountyPicker form={form} county={county} onPick={pickCounty} />
  const privatePages = {
    [CAMPAIGNS.path]: <CampaignsPage form={form} county={county} />,
    [RESULTS.path]: <ResultsPage form={form} />,
    [SHEETS.path]: <Suspense fallback={loading}><SheetsPage /></Suspense>,
    [UNITS.path]: <UnitsPage county={county} countyPicker={countyPicker} />,
    [ACCOUNT.path]: <Suspense fallback={loading}><AccountPage /></Suspense>,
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
          {/* as vercel's files: /Map is no page */}
          <Routes>
            <Route caseSensitive path={HOME.path} element={account ? <Navigate to={CAMPAIGNS.path} replace /> : <HomePage />} />
            <Route caseSensitive path={MAP.path} element={(
              <MapPage form={form} county={county} countyPicker={countyPicker} first={county === DEFAULT_COUNTY} />
            )} />
            <Route caseSensitive path={SITES.path} element={<SitesPage county={county} countyPicker={countyPicker} />} />
            {[LOGIN, SIGNUP].map((page) => (
              <Route
                caseSensitive
                key={page.path}
                path={page.path}
                element={account ? <Navigate to={safeNext(params.get('next'))} replace /> : (
                  <AccountForm key={page.title} mode={page.title} />
                )}
              />
            ))}
            {TEXT_PAGES.map(([{ path }, Page]) => (
              <Route caseSensitive key={path} path={path} element={<Suspense fallback={loading}><Page /></Suspense>} />
            ))}
            {PRIVATE_PATHS.map((path) => (
              <Route caseSensitive key={path} path={path} element={account ? privatePages[path] : <ToLogin />} />
            ))}
            {PartsPage && <Route caseSensitive path="/parts" element={<Suspense><PartsPage /></Suspense>} />}
            <Route path="*" element={<NotFoundPage />} />
          </Routes>
        </ErrorPage>
      </main>
      <Footer />
      <PageChange username={account?.username} />
    </>
  )
}

export default App
