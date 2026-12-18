import { formatCount, formatPercent } from '../format.js'
import { Swatch } from './Legend.jsx'

export const ACCESS_TABLE = 'Who has access'
export const ACCESS_ROWS = { served: 'Have access today', gains: 'Gain access with this plan', none: 'Still have none' }
const TICKS = Array.from({ length: 11 }, (_, i) => i * 10) // percent
const NAMED = [0, 50, 100]
const HIGH = 12 // px, of the ruler

// a part worked out from two percents of the api, without the noise of floating point
const points = (n) => Number(n.toFixed(2))
const inPeople = (n) => `${formatCount(n)} ${n === 1 ? 'person' : 'people'}`

// before and after a plan as one bar in the map's colors, the ruler below it, and the three parts in rows.
// before and after are the api's percents, gain its people. people has the people of every part, by its
// kind, where they're known
function AccessBar({ before, after, gain, people }) {
  const parts = [['served', before], ['gains', points(after - before)], ['none', points(100 - after)]]
  const sentence = parts.map(([kind, share]) => `${ACCESS_ROWS[kind]}: ${formatPercent(share)}`).join('. ')
  return (
    <div className="access-bar">
      <div className="share-bar" role="img" aria-label={`${sentence}.`}>
        {parts.map(([kind, share], i) => share > 0 && (
          <span
            key={kind}
            className={`part ${kind}`}
            style={{ left: `${parts.slice(0, i).reduce((sum, [, before]) => sum + before, 0)}%`, width: `${share}%` }}
          />
        ))}
      </div>
      <div className="ruler" aria-hidden="true">
        <svg width="100%" height={HIGH} viewBox={`0 0 100 ${HIGH}`} preserveAspectRatio="none">
          <path d={`M0 0.75H100${TICKS.map((at) => `M${at} 0V${NAMED.includes(at) ? 10 : 6}`).join('')}`} />
        </svg>
        {NAMED.map((at) => <span key={at} style={{ left: `${at}%` }}>{formatPercent(at)}</span>)}
      </div>
      <table aria-label={ACCESS_TABLE}>
        <tbody>
          {parts.map(([kind, share]) => (
            <tr key={kind}>
              <th scope="row">
                <Swatch kind={kind} />
                {ACCESS_ROWS[kind]}
              </th>
              <td className="number">{people ? inPeople(people[kind]) : kind === 'gains' && inPeople(gain)}</td>
              <td className="number">{formatPercent(share)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

export default AccessBar
