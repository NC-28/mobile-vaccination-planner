import { getNearest } from '../api/client.js'
import { formatCount, formatKm, formatName } from '../format.js'
import { SITE_TYPES } from '../pages/SitesPage.jsx'
import useLoad from '../useLoad.js'

const loadNearest = (areaId) => (areaId ? getNearest(areaId) : Promise.resolve(null))

function describe({ kind, name, town, people, address, type, number, doses, gain }, distance) {
  if (kind === 'chosen') {
    return [name, `Site ${number} of this plan. ${formatCount(doses)} doses, ${formatCount(gain)} people gain access.`]
  }
  if (kind === 'vaccination') {
    return [name, address, 'Vaccination site']
  }
  if (kind === 'candidate') {
    return [name, address, `${SITE_TYPES[type] ?? formatName(type)}, could host a clinic`]
  }
  return [
    `${name}${town ? `, near ${town}` : ''}.`,
    `${formatCount(people)} ${people === 1 ? 'person lives' : 'people live'} here.`,
    // without it, if it can't be loaded
    distance !== undefined && `The nearest vaccination site is ${distance < 0.05 ? 'less than 0.1 km' : formatKm(distance)} away.`,
  ]
}

// more about what's picked on the map
function DotDetails({ dot, onClose }) {
  const nearest = useLoad(loadNearest, dot?.people === undefined ? null : dot.key)
  return (
    <div className="details" aria-live="polite">
      {dot && (
        <div>
          {describe(dot, nearest.data?.distance_km).filter(Boolean).map((line, i) => (
            <p key={line}>{i === 0 ? <strong>{line}</strong> : line}</p>
          ))}
          <button type="button" className="quiet" onClick={onClose}>Close</button>
        </div>
      )}
    </div>
  )
}

export default DotDetails
