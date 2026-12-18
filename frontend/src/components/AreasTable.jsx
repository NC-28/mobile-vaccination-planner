import { useRef, useState } from 'react'
import { formatCount, formatRadius } from '../format.js'
import { AREA_LABELS } from './Legend.jsx'
import { MOST, showAllLabel } from './ListTools.jsx'

const everyoneMsg = (radius) => `Every area has a vaccination site within ${formatRadius(radius)}.`
// with a plan, some of them gain access
export const areasTitle = (plan) => (plan ? `${AREA_LABELS.none} today` : AREA_LABELS.none)

// the areas of the map, in words. areas have { key, kind, square, name, town, people, by }, the most
// people first, and by is the site of a plan that gives them access. squares and plan say whether there
// are any
function AreasTable({ areas, radius, squares, plan, picked, onPick }) {
  const [open, setOpen] = useState(false)
  const [all, setAll] = useState(false)
  // the area that a press on show all brings first, to get the focus
  const firstNew = useRef(null)
  const without = areas.filter(({ kind }) => kind !== 'served')
  const served = areas.filter(({ kind }) => kind === 'served')
  const cut = (group) => (all ? group : group.slice(0, MOST))
  const longer = [without, ...(open ? [served] : [])].find((group) => group.length > MOST)
  const count = `${formatCount(served.length)} ${served.length === 1 ? 'area' : 'areas'} with access`
  const columns = 2 + squares + plan

  const rows = (group) => group.map(({ key, kind, square, name, town, people, by }) => (
    <tr key={key} className={key === picked ? 'picked' : undefined}>
      {squares && <td>{square}</td>}
      <td>
        <button
          type="button"
          aria-pressed={key === picked}
          onClick={() => onPick(key === picked ? null : key)}
          ref={(button) => {
            if (button && key === firstNew.current) {
              firstNew.current = null
              button.focus()
            }
          }}
        >
          {town ? `${name}, near ${town}` : name}
        </button>
      </td>
      <td className="number">{formatCount(people)}</td>
      {plan && <td>{kind === 'gains' ? `Gains access from\u00a0${by}` : kind === 'none' ? 'Still without' : ''}</td>}
    </tr>
  ))

  return (
    <>
      <div className="rows">
        {without.length === 0 && <p>{everyoneMsg(radius)}</p>}
        {(without.length > 0 || open) && (
          <table aria-label={areasTitle(plan)}>
            <thead>
              <tr>
                {squares && <th scope="col"><span className="unseen">Square</span></th>}
                <th scope="col">Area</th>
                <th scope="col" className="number">People</th>
                {plan && <th scope="col">With this plan</th>}
              </tr>
            </thead>
            <tbody>{rows(cut(without))}</tbody>
            {open && served.length > 0 && (
              <tbody>
                <tr><th colSpan={columns} scope="rowgroup">{AREA_LABELS.served}</th></tr>
                {rows(cut(served))}
              </tbody>
            )}
          </table>
        )}
      </div>
      {!all && longer && (
        <button
          type="button"
          className="quiet"
          onClick={() => {
            firstNew.current = longer[MOST].key
            setAll(true)
          }}
        >
          {showAllLabel(without.length + (open ? served.length : 0))}
        </button>
      )}
      {served.length > 0 && (
        <button type="button" className="quiet" aria-expanded={open} onClick={() => setOpen(!open)}>
          {open ? `Hide the ${served.length === 1 ? 'area' : 'areas'} with access` : `Show the ${count} too`}
        </button>
      )}
    </>
  )
}

export default AreasTable
