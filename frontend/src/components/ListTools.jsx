import { useEffect, useRef, useState } from 'react'
import { formatCount } from '../format.js'

export const SEARCH_LABEL = 'Search by name or address'
export const ORDER_LABEL = 'Sort by'
export const AS_LOADED = 'As loaded, your own first'
export const CLEAR_BUTTON = 'Clear the search'
// a longer list shows this many rows, and a button for the rest
export const MOST = 100
export const showAllLabel = (n) => `Show all ${formatCount(n)}`
export const nothingFound = (text) => `No site matches "${text}".`

// the rows of a list that has a search for them
const matches = (text) => ({ name, address }) => `${name} ${address ?? ''}`.toLowerCase().includes(text.trim().toLowerCase())

// focus on the first row that a press on show all brought, in this box
export function useFirstNew(all) {
  const box = useRef(null)
  useEffect(() => {
    const row = all && box.current?.querySelectorAll('tbody tr')[MOST]
    if (row) {
      row.setAttribute('tabindex', '-1')
      row.focus()
    }
  }, [all])
  return box
}

// a search, an order and the count above a list, and at most 100 rows of it. records have a name, an
// address and maybe an owner. orders has the other orders, by their name, as functions to sort with.
// children gets the rows to show
function ListTools({ records, orders, children }) {
  const search = useRef(null)
  const [text, setText] = useState('')
  const [order, setOrder] = useState(AS_LOADED)
  const [all, setAll] = useState(false)
  const box = useFirstNew(all)
  const found = records.filter(matches(text))
  // the same order as the api's, with the person's own first
  const sorted = order === AS_LOADED
    ? [...found.filter(({ owner }) => owner), ...found.filter(({ owner }) => !owner)]
    : found.toSorted(orders[order])
  const shown = all ? sorted : sorted.slice(0, MOST)

  function clear() {
    setText('')
    search.current.focus()
  }

  return (
    <div ref={box}>
      <div className="list-tools">
        <label>
          {SEARCH_LABEL}
          <input ref={search} type="search" value={text} onChange={(e) => setText(e.target.value)} />
        </label>
        <label>
          {ORDER_LABEL}
          <select value={order} onChange={(e) => setOrder(e.target.value)}>
            {[AS_LOADED, ...Object.keys(orders)].map((name) => <option key={name}>{name}</option>)}
          </select>
        </label>
        <p className="count" aria-live="polite">
          {`${formatCount(found.length)} of ${formatCount(records.length)} sites`}
        </p>
      </div>
      {found.length === 0 ? (
        <p className="nothing">
          {nothingFound(text.trim())}
          <button type="button" className="quiet" onClick={clear}>{CLEAR_BUTTON}</button>
        </p>
      ) : children(shown)}
      {!all && sorted.length > MOST && (
        <button type="button" className="quiet" onClick={() => setAll(true)}>{showAllLabel(sorted.length)}</button>
      )}
    </div>
  )
}

export default ListTools
