import { Suspense, lazy, useMemo, useRef, useState } from 'react'
import { answer, countyName, planAnswer } from '../answer.js'
import { areasQuery, getAreas, getCandidateSites, getSites } from '../api/client.js'
import { areaName, formatCount, formatName, nearTown, townsOf } from '../format.js'
import { makeGrid, squareOf } from '../grid.js'
import { MAP, MAP_TITLE } from '../pages.js'
import useLoad from '../useLoad.js'
import useMedia, { PHONE } from '../useMedia.js'
import AreasTable, { areasTitle } from './AreasTable.jsx'
import DotDetails from './DotDetails.jsx'
import ErrorPage, { RELOAD_BUTTON } from './ErrorPage.jsx'
import Legend, { AREA_LABELS, SITE_LABELS } from './Legend.jsx'
import LoadError from './LoadError.jsx'
import MapFrame from './MapFrame.jsx'
import Message from './Message.jsx'
import Title from './Title.jsx'

export { AREA_LABELS, SITE_LABELS }
export const LOADING_MSG = 'Loading the map…'
export const AREAS_ERROR = 'Could not load the areas'
export const SITES_ERROR = 'Could not load the vaccination sites'
export const CANDIDATES_ERROR = 'Could not load the candidate sites'
const NO_MAP_MSG = "The map couldn't be loaded. The list has the same areas."
const HINT =
  'Each circle is an area, sized by its people. An area is a census tract, the small unit that the Census counts people in. Candidate sites are schools, libraries, town halls, colleges and community centers. Vaccination sites across the county line count too, but aren\'t shown.'

// leaflet is as big as the rest of the app, and only this page needs it
const CountyMap = lazy(() => import('./CountyMap.jsx'))

// nothing to load until the county is known
const ifKnown = (load) => (arg) => (arg ? load(arg) : Promise.resolve(null))
const loadAreas = ifKnown(getAreas)
const loadSites = ifKnown(getSites)
const loadCandidates = ifKnown(getCandidateSites)

const KINDS = { none: 'without access', gains: 'gains access with this plan', served: 'with access' }
const SMALLEST_AREA = 4
// in pixels. on a phone, everything is a bit smaller
const sizes = (phone) => ({ person: phone ? 6.5 : 5.5, site: phone ? 2.5 : 3.5 })

// which of a plan's sites gives each area access, by the area's id
function sitesOfAreas(results) {
  return new Map((results?.selected_sites ?? []).flatMap(
    ({ new_area_ids: ids }, i) => ids.map((id) => [id, i + 1])))
}

function kindOf({ id, has_access: hasAccess }, gaining) {
  return hasAccess ? 'served' : gaining.has(id) ? 'gains' : 'none'
}

// how many areas of each kind there are, and how many people live in them
function countPeople(areas, gaining) {
  const found = { areas: { none: 0, gains: 0, served: 0 }, people: { none: 0, gains: 0, served: 0 } }
  for (const area of areas) {
    const kind = kindOf(area, gaining)
    found.areas[kind] += 1
    found.people[kind] += area.population
  }
  return found
}

// the areas with what the list and the details say about them, the most people first
function describeAreas(areas, gaining, grid, towns, phone) {
  return areas.map((area) => {
    const { id, population: people, location } = area
    const kind = kindOf(area, gaining)
    const [name, town, square] = [areaName(area), nearTown(location, towns), squareOf(grid, location)]
    return {
      key: id, kind, location, people, name, town, square, by: gaining.get(id),
      // so that the size of the circle goes with the people
      radius: Math.max(SMALLEST_AREA, Math.sqrt(people) / sizes(phone).person),
      label: `${[name, town && `near ${town}`, square].filter(Boolean).join(', ')}: ${formatCount(people)} ${
        people === 1 ? 'person' : 'people'}, ${KINDS[kind]}`,
    }
  }).sort((a, b) => b.people - a.people)
}

function describeSites(kind, sites, phone) {
  return sites.map(({ id, name, address, location, owner, site_type: type }) => {
    // what someone wrote stays as it is
    const shown = [name, address].map((text) => (text && !owner ? formatName(text) : text))
    return {
      key: id, kind, location, type, name: shown[0], address: shown[1], radius: sizes(phone).site,
      // the address can be blank
      label: shown.filter(Boolean).join(', '),
    }
  })
}

function describeChosen(results) {
  return (results?.selected_sites ?? []).map(({ name, location, gain, doses }, i) => ({
    key: `chosen-${i + 1}`, kind: 'chosen', location, number: i + 1, name: formatName(name), doses, gain,
    label: `${formatName(name)}: ${formatCount(doses)} doses, ${formatCount(gain)} people gain access`,
  }))
}

// in place of the map, if its file can't be loaded
function NoMap() {
  return (
    <div className="frame no-map">
      <Message error>
        <p>
          {NO_MAP_MSG}
          <button type="button" onClick={() => window.location.reload()}>{RELOAD_BUTTON}</button>
        </p>
      </Message>
    </div>
  )
}

// who has access in a county at this radius, in words, on a map and in a list, and who gains access with a
// campaign, if its results are given. name is the county's, and both are empty until it's known. controls go
// below the answer, note is what to say in place of its sentence, action is what to do next, and more goes
// below the list
function AccessMap({ county, name, radius, results, controls, note, action, more }) {
  const phone = useMedia(PHONE)
  const areas = useLoad(loadAreas, county && areasQuery(county, radius))
  const sites = useLoad(loadSites, county)
  const candidates = useLoad(loadCandidates, county)
  const [hidden, setHidden] = useState({ vaccination: false, candidate: false })
  // in another county or campaign, nothing is picked yet
  const scope = results ?? county
  const [pick, setPick] = useState({})
  const pickedKey = pick.scope === scope ? pick.key : null
  const setPicked = (key) => setPick({ key, scope })
  const mapBox = useRef(null)

  const lists = [areas, sites, candidates]
  // nothing until each has loaded or failed: the map moves to the first dots it gets, so they have to be
  // all of them
  const ready = lists.every(({ data, error }) => data || error)
  // with only a part of the places, most squares would be other ones than on every other page
  const grid = useMemo(() => (areas.data && sites.data && candidates.data
    ? makeGrid(areas.data, [...sites.data, ...candidates.data]) : null), [areas.data, sites.data, candidates.data])
  const towns = useMemo(() => (sites.data && candidates.data
    ? townsOf([...sites.data, ...candidates.data].filter(({ owner }) => !owner)) : []), [sites.data, candidates.data])
  const gaining = useMemo(() => sitesOfAreas(results), [results])
  const inAreas = useMemo(() => (ready ? describeAreas(areas.data ?? [], gaining, grid, towns, phone) : []),
    [ready, areas.data, gaining, grid, towns, phone])
  const bySite = useMemo(() => ({
    candidate: describeSites('candidate', candidates.data ?? [], phone),
    // a closed one gives nobody access
    vaccination: describeSites('vaccination', (sites.data ?? []).filter((site) => site.active), phone),
  }), [candidates.data, sites.data, phone])
  // the biggest areas at the bottom, and the places on top
  const dots = useMemo(() => (ready ? [
    ...inAreas,
    ...Object.entries(bySite).flatMap(([kind, found]) => (hidden[kind] ? [] : found)),
    ...describeChosen(results),
  ] : []), [ready, inAreas, bySite, hidden, results])
  const picked = dots.find(({ key }) => key === pickedKey)

  // the focus stays on the page if it was in the details
  function drop() {
    if (mapBox.current.querySelector('.details').contains(document.activeElement)) {
      mapBox.current.querySelector('.map')?.focus({ preventScroll: true })
    }
    setPicked(null)
  }

  // on a phone, the map is above the list
  function pickInList(key) {
    setPicked(key)
    if (key) {
      mapBox.current.scrollIntoView({ block: 'nearest' })
    }
  }

  const label = name && countyName(name)
  const found = useMemo(() => areas.data && countPeople(areas.data, gaining), [areas.data, gaining])
  const said = found && (results ? planAnswer({ county: name, radius, people: found.people.gains })
    : answer({ county: name, radius, people: found.people.none, total: found.people.none + found.people.served }))
  const counts = {
    none: found?.areas.none, ...(results && { gains: found?.areas.gains }), served: found?.areas.served,
    ...(results && { chosen: results.selected_sites.length }),
    vaccination: sites.data ? bySite.vaccination.length : undefined,
    candidate: candidates.data ? bySite.candidate.length : undefined,
  }

  return (
    <div className="sheet" onKeyDown={({ key }) => key === 'Escape' && drop()}>
      <div className="answer">
        {/* so that another county is read out, but not the title in between */}
        <div aria-live="polite" aria-busy={!said}>
          <Title tab={MAP.title}>{said?.title ?? MAP_TITLE}</Title>
          {/* it has its place before it's known, so that nothing moves */}
          <p className="sentence">{said && (note ?? said.text)}</p>
        </div>
        {controls}
        {areas.error && <LoadError what={AREAS_ERROR} loaded={areas} />}
        {sites.error && <LoadError what={SITES_ERROR} loaded={sites} />}
        {candidates.error && <LoadError what={CANDIDATES_ERROR} loaded={candidates} />}
      </div>
      <div className="map-box" ref={mapBox}>
        <ErrorPage instead={<NoMap />}>
          <Suspense fallback={<MapFrame across={[]} down={[]} />}>
            <CountyMap
              place={county}
              dots={dots}
              grid={grid}
              label={label}
              radius={radius}
              picked={picked ? pickedKey : null}
              onPick={setPicked}
            />
          </Suspense>
        </ErrorPage>
        <DotDetails dot={picked} onClose={drop} />
      </div>
      <div className="legend-box">
        <Legend
          counts={counts}
          hidden={hidden}
          onToggle={(kind) => setHidden({ ...hidden, [kind]: !hidden[kind] })}
        />
        {action}
      </div>
      <div className="areas">
        <h2>{areasTitle(Boolean(results))}</h2>
        {county && !ready && <p className="waiting">{LOADING_MSG}</p>}
        {ready && areas.data && (
          <AreasTable
            areas={inAreas}
            radius={radius}
            squares={grid !== null}
            plan={Boolean(results)}
            picked={pickedKey}
            onPick={pickInList}
          />
        )}
        {(ready || !county) && (
          <p className="small">
            {HINT}
            {more}
          </p>
        )}
      </div>
    </div>
  )
}

export default AccessMap
