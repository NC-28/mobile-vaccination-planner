import { useMemo, useState } from 'react'
import { areasQuery, getAreas, getCandidateSites, getSites } from '../api/client.js'
import { formatCount } from '../format.js'
import useLoad from '../useLoad.js'
import CountyMap from './CountyMap.jsx'
import LoadError from './LoadError.jsx'

export const LOADING_MSG = 'Loading the map…'
export const AREAS_ERROR = 'Could not load the areas'
export const SITES_ERROR = 'Could not load the vaccination sites'
export const CANDIDATES_ERROR = 'Could not load the candidate sites'
export const AREA_LABELS = {
  served: 'Area with access',
  gains: 'Area that gains access with the campaign',
  none: 'Area without access',
}
export const SITE_LABELS = {
  vaccination: 'Vaccination sites that are open',
  candidate: 'Candidate sites',
  chosen: "The campaign's sites, in the order they were chosen",
}
export const HINT =
  'Each circle is a census tract, sized by its population. Vaccination sites across the county line count too, but are not shown.'

const SITE_RADIUS = 4
const SMALLEST_AREA = 3

// in pixels, so that the size of the circle goes with the population
function areaRadius(population) {
  return Math.max(SMALLEST_AREA, Math.sqrt(population) / 6)
}

function areaDots(areas, results) {
  const gaining = new Set(results?.selected_sites.flatMap((site) => site.new_area_ids))
  const dots = areas.map(({ id, population, location, has_access: hasAccess }) => {
    const kind = hasAccess ? 'served' : gaining.has(id) ? 'gains' : 'none'
    return {
      kind, location, radius: areaRadius(population),
      label: `${AREA_LABELS[kind]}: census tract ${id}, ${formatCount(population)} people`,
    }
  })
  // big ones first, so they don't hide the small ones
  return dots.sort((a, b) => b.radius - a.radius)
}

function siteDots(kind, sites) {
  return sites.map(({ name, address, location }) => (
    // the address can be blank
    { kind, location, radius: SITE_RADIUS, label: [name, address].filter(Boolean).join(', ') }))
}

function chosenDots(results) {
  return (results?.selected_sites ?? []).map(({ name, location, gain, doses }, i) => ({
    kind: 'chosen', location, number: i + 1,
    label: `${name}: ${formatCount(doses)} doses, ${formatCount(gain)} people gain access`,
  }))
}

// how many, once it's known: 0 areas without access would be good news
function count(loaded, dots) {
  return loaded.data ? ` (${dots.length})` : ''
}

// a legend entry, with the same look as on the map
function Swatch({ kind }) {
  if (kind === 'chosen') {
    return <span className="swatch chosen">1</span>
  }
  return (
    <svg className="swatch" viewBox="0 0 16 16" aria-hidden="true">
      <circle className={`dot ${kind}`} cx="8" cy="8" r={kind in AREA_LABELS ? 7 : SITE_RADIUS} />
    </svg>
  )
}

// who has access in a county at this radius, the sites there, and who gains
// access with a campaign, if its results are given
function AccessMap({ county, radius, results }) {
  const areas = useLoad(getAreas, areasQuery(county, radius))
  const sites = useLoad(getSites, county)
  const candidates = useLoad(getCandidateSites, county)
  const [hidden, setHidden] = useState({ vaccination: false, candidate: false })

  const inAreas = useMemo(() => areaDots(areas.data ?? [], results), [areas.data, results])
  const bySite = useMemo(() => ({
    candidate: siteDots('candidate', candidates.data ?? []),
    // a closed one gives nobody access
    vaccination: siteDots('vaccination', (sites.data ?? []).filter((site) => site.active)),
  }), [candidates.data, sites.data])
  // nothing until each has loaded or failed: the map moves to the first dots
  // it gets, so they have to be all of them
  const ready = [areas, sites, candidates].every(({ data, error }) => data || error)
  const dots = useMemo(() => (ready ? [
    ...inAreas,
    ...Object.entries(bySite).flatMap(([kind, found]) => (hidden[kind] ? [] : found)),
    ...chosenDots(results),
  ] : []), [ready, inAreas, bySite, hidden, results])

  return (
    <>
      {areas.error && <LoadError what={AREAS_ERROR} loaded={areas} />}
      {sites.error && <LoadError what={SITES_ERROR} loaded={sites} />}
      {candidates.error && <LoadError what={CANDIDATES_ERROR} loaded={candidates} />}
      {!ready && <p className="waiting">{LOADING_MSG}</p>}
      <CountyMap place={county} dots={dots} />
      <ul className="legend">
        {Object.entries(AREA_LABELS).map(([kind, label]) => (kind !== 'gains' || results) && (
          <li key={kind}>
            <Swatch kind={kind} />
            {label + count(areas, inAreas.filter((dot) => dot.kind === kind))}
          </li>
        ))}
        {results && (
          <li>
            <Swatch kind="chosen" />
            {SITE_LABELS.chosen}
          </li>
        )}
        {Object.entries(bySite).map(([kind, found]) => (
          <li key={kind}>
            <label>
              <input
                type="checkbox"
                checked={!hidden[kind]}
                onChange={() => setHidden({ ...hidden, [kind]: !hidden[kind] })}
              />
              <Swatch kind={kind} />
              {SITE_LABELS[kind] + count(kind === 'candidate' ? candidates : sites, found)}
            </label>
          </li>
        ))}
      </ul>
      <p>{HINT}</p>
    </>
  )
}

export default AccessMap
