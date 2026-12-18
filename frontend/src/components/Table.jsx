// a table that's still one on a phone, where each row is a block of "label value" lines. the roles are
// written out, since display: block takes them away. head has the columns' names, an empty one for the
// buttons. numbers has the names of the columns with numbers, which stand on the right
export function Table({ label, head, numbers = [], children }) {
  return (
    <table className="table" role="table" aria-label={label}>
      <thead role="rowgroup">
        <tr role="row">
          {head.map((text, i) => (text
            ? <th key={text} role="columnheader" scope="col" className={numbers.includes(text) ? 'number' : undefined}>{text}</th>
            : <td key={i} />))}
        </tr>
      </thead>
      <tbody role="rowgroup">{children}</tbody>
    </table>
  )
}

export function Row(props) {
  return <tr role="row" {...props} />
}

// one value of a row. label is its column's name, which a phone shows in front of it. the name of the row
// has none, and its buttons neither, nor a mark, like the number of a stop, that goes before the name. whole
// is for a value that stays in one line where there's room, like hours
export function Cell({ label, name, mark, number, whole, buttons, children }) {
  const kind = [name && 'name', mark && 'mark', number && 'number', whole && 'whole', buttons && 'buttons'].filter(Boolean).join(' ')
  return (
    <td role="cell" data-label={name || mark || buttons ? undefined : label} className={kind || undefined}>
      {children}
    </td>
  )
}
