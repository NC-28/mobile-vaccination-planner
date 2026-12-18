import { useEffect, useRef, useState } from 'react'
import { getAllSites } from './api/client.js'
import { baseLabel, nearestCounty } from './units.js'

// names the bases of mobile units, as baseLabel does. the sites of each county where a base is are loaded
// once, to name the place it's at. until they're there, or if they can't be loaded, a base shows its
// latitude and longitude. units are the mobile units, counties what getCounties gives
function useBaseLabel(units, counties) {
  const [near, setNear] = useState({})
  const asked = useRef(new Set())

  useEffect(() => {
    for (const { base_location: base } of units ?? []) {
      const fips = counties && nearestCounty(base, counties)?.fips
      if (fips && !asked.current.has(fips)) {
        asked.current.add(fips)
        getAllSites(fips).then((sites) => setNear((before) => ({ ...before, [fips]: sites })), () => {})
      }
    }
  }, [units, counties])

  return (base) => baseLabel(base, counties ?? [], near[counties && nearestCounty(base, counties)?.fips])
}

export default useBaseLabel
