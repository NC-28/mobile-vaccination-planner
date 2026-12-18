import { useMemo } from 'react'
import { countyName } from '../answer.js'
import { areasQuery, getAreas, getSites } from '../api/client.js'
import { countPeople, sitesOfAreas } from '../dots.js'
import { makeGrid } from '../grid.js'
import useLoad from '../useLoad.js'
import DotMap from './DotMap.jsx'
import { MapKey } from './Legend.jsx'

const loadAreas = (query) => (query ? getAreas(query) : Promise.resolve(null))
const loadSites = (county) => (county ? getSites(county) : Promise.resolve(null))

// a county's areas within a radius, and its squares, made from the areas and both kinds of sites as on the
// map page. candidates are its candidate sites, which the page has already. undefined while they load, and
// null without a county, or if one of them can't be loaded: the numbers of a plan matter more than its map
export function useCountyMap(county, radius, candidates) {
  const areas = useLoad(loadAreas, county && radius > 0 ? areasQuery(county, radius) : '')
  const sites = useLoad(loadSites, county)
  return useMemo(() => {
    if (!county || !(radius > 0) || areas.error || sites.error) return null
    if (!areas.data || !sites.data || !candidates) return undefined
    return { areas: areas.data, grid: makeGrid(areas.data, [...sites.data, ...candidates]) }
  }, [county, radius, areas.data, areas.error, sites.data, sites.error, candidates])
}

// the framed map of a plan's stops: map is what useCountyMap gives, run the plan, county the county's
// name. still keeps the rings from filling in, own as in DotMap. nothing without the map
function StopMap({ map, run, county, still, own, high }) {
  // its place while it loads, so that nothing moves when it comes
  if (map === undefined) {
    return <div className="stop-map" />
  }
  if (!map?.grid) {
    return null
  }
  const gaining = sitesOfAreas(run)
  const { areas: counts } = countPeople(map.areas, gaining)
  const label = `${county ? countyName(county) : 'The county'} with this plan: ${counts.served} areas have access, ${counts.gains} gain it, ${counts.none} still don't.`
  return (
    <div className="stop-map">
      <DotMap
        grid={map.grid}
        areas={map.areas}
        stops={run.selected_sites}
        gaining={gaining}
        planned
        still={still}
        own={own}
        high={high}
        label={label}
      />
      <MapKey others={Boolean(own)} />
    </div>
  )
}

export default StopMap
