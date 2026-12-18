import { formatCount } from '../format.js'

export const AREA_LABELS = {
  none: 'Areas without access', gains: 'Areas that gain access', served: 'Areas with access',
}
export const SITE_LABELS = {
  chosen: "This plan's sites, in the order they were chosen",
  vaccination: 'Vaccination sites',
  candidate: 'Candidate sites for a clinic',
}

// the key of a map that can't be moved
const MAP_KEY = {
  none: 'Area without access', served: 'Area with access', gains: 'Area that gains access', chosen: SITE_LABELS.chosen,
}

export const OTHER_STOPS = 'Stops of the other mobile units'

// with others, the stops of the other mobile units are outlines, and the key says so
export function MapKey({ others }) {
  return (
    <ul className="key">
      {Object.entries(MAP_KEY).map(([kind, text]) => <li key={kind}><Swatch kind={kind} />{text}</li>)}
      {others && <li><span className="swatch chosen other" aria-hidden="true">1</span>{OTHER_STOPS}</li>}
    </ul>
  )
}

// the same look as on the map: people are circles, places are squares
export function Swatch({ kind }) {
  if (kind === 'chosen') {
    return <span className="swatch chosen" aria-hidden="true">1</span>
  }
  return (
    <svg className="swatch" viewBox="0 0 16 16" aria-hidden="true">
      {kind in AREA_LABELS ? <circle className={`dot ${kind}`} cx="8" cy="8" r="6" />
        : <path className={`dot ${kind}`} d="M4.5 4.5h7v7h-7z" />}
      {kind === 'gains' && <circle className="gains-in" cx="8" cy="8" r="2.5" />}
    </svg>
  )
}

// what the marks mean. counts has how many there are of each kind that can be on the map, or nothing
// while that's not known: 0 areas without access would be good news. hidden has the kinds of places that
// are switched off
function Legend({ counts, hidden, onToggle }) {
  return (
    <ul className="legend">
      {Object.entries({ ...AREA_LABELS, ...SITE_LABELS }).filter(([kind]) => kind in counts).map(([kind, label]) => {
        const row = (
          <>
            <Swatch kind={kind} />
            <span>{label}</span>
            <span className="count">{counts[kind] === undefined ? '' : formatCount(counts[kind])}</span>
          </>
        )
        return (
          <li key={kind}>
            {kind in hidden ? (
              <label>
                {row}
                <input type="checkbox" checked={!hidden[kind]} onChange={() => onToggle(kind)} />
              </label>
            ) : row}
          </li>
        )
      })}
    </ul>
  )
}

export default Legend
