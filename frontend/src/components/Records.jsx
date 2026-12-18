import { useEffect, useMemo, useRef, useState } from 'react'
import { useAccount } from '../account.js'
import { addRecord, deleteRecord, updateRecord } from '../api/client.js'
import { POINT } from '../form.js'
import useLoad from '../useLoad.js'
import FieldsForm from './FieldsForm.jsx'
import Icon from './Icon.jsx'
import ListTools from './ListTools.jsx'
import LoadError from './LoadError.jsx'
import Message from './Message.jsx'
import { useQuestion } from './Question.jsx'
import { Cell, Row, Table } from './Table.jsx'

export const LOADING_MSG = 'Loading…'
export const SAVE_BUTTON = 'Save changes'
export const EDIT_BUTTON = 'Edit'
export const DELETE_BUTTON = 'Delete'
const DELETE_QUESTION = "This can't be undone."
// for a page that loads the records itself
const NONE = () => Promise.resolve(null)

// what the last change did, with its check. it's always there, so a screen reader reads out each new one
export function Saved({ children }) {
  return (
    <p className="saved" aria-live="polite">
      {children && (
        <>
          <Icon name="check" size={20} />
          {children}
        </>
      )}
    </p>
  )
}

// for the button on top: the form for a new one, with the focus in its first box
export function toForm(place) {
  place.scrollIntoView({ block: 'start' })
  place.querySelector('form input, form select')?.focus({ preventScroll: true })
}

// a list to add to, edit and delete from, like sites or mobile units. a person can only change their own,
// and a visitor nothing. load(arg) gives the records, or the page gives them as records, what useLoad
// gives. path is where to send changes, fields are for the form, fixed are fields a new one has that
// aren't in the form, and columns are for the table: [header, function that gives what to show, and
// 'number' for a column of numbers or 'whole' for one that stays in a line where there's room]. texts
// has add (the form's button), error, none, list (its heading), form (the heading of a new one) and new
// (the button on top). orders are for a list with a search, see ListTools. above goes above the form that's
// open, and children below the list. onWaiting says if a change is being sent, so the page can keep this
// open until it's answered
function Records({
  records: given, load = NONE, arg, path, fields, fixed, columns, texts, orders, above, onWaiting, children,
}) {
  const account = useAccount()
  const own = useLoad(given ? NONE : load, arg)
  const records = given ?? own
  // the record in the form, as it was when edit was pressed
  const [editing, setEditing] = useState(null)
  const [waiting, setWaiting] = useState(false)
  const [problem, setProblem] = useState(null)
  // what the last change did
  const [saved, setSaved] = useState(null)
  const [ask, question] = useQuestion()
  const editHeading = useRef(null)
  const listHeading = useRef(null)
  const newForm = useRef(null)
  const editButtons = useRef(new Map())
  // the record whose row gets the focus back, once the list is read again
  const back = useRef(null)
  // a new one's place is picked on a map of the others
  const around = useMemo(() => records.data?.map(({ location }) => location).filter(Boolean), [records.data])
  const withAround = useMemo(
    () => fields.map((field) => (field.input_type === POINT ? { ...field, around } : field)), [fields, around])

  // one thing at a time, and never on a list that's out of date
  const disabled = waiting || records.loading || records.error !== null || editing !== null

  useEffect(() => {
    if (editing) {
      editHeading.current.focus()
    }
  }, [editing])

  useEffect(() => {
    if (!disabled && back.current) {
      const button = editButtons.current.get(back.current)
      back.current = null
      // unless the person has put it somewhere else meanwhile
      if ([document.body, null].includes(document.activeElement)) {
        ;(button ?? listHeading.current).focus()
      }
    }
  }, [disabled])

  // make a change, then show the list as it is now, even if it failed
  async function change(request, done) {
    setProblem(null)
    setSaved(null)
    setWaiting(true)
    onWaiting?.(true)
    try {
      await request()
      setSaved(done)
    } finally {
      setWaiting(false)
      onWaiting?.(false)
      records.reload()
    }
  }

  function edit(record) {
    setSaved(null)
    setEditing(record)
  }

  function close() {
    back.current = editing.id
    setEditing(null)
  }

  async function saveEdit(_, changes) {
    if (Object.keys(changes).length > 0) {
      await change(() => updateRecord(path, editing, changes), `${changes.name ?? editing.name} changed.`)
    }
    close()
  }

  async function remove(record) {
    const title = `${DELETE_BUTTON} ${record.name}?`
    if (!await ask({ title, text: DELETE_QUESTION, yes: DELETE_BUTTON, danger: true })) {
      return
    }
    back.current = record.id
    try {
      await change(() => deleteRecord(path, record), `${record.name} deleted.`)
    } catch (err) {
      setProblem(err.message)
    }
  }

  const table = (rows) => (
    <Table label={texts.list} head={[...columns.map(([header]) => header), '']} numbers={columns.filter(([, , kind]) => kind === 'number').map(([header]) => header)}>
      {rows.map((record) => (
        <Row key={record.id}>
          {columns.map(([header, show, kind], i) => (
            <Cell key={header} label={header} name={i === 0} number={kind === 'number'} whole={kind === 'whole'}>
              {show(record)}
            </Cell>
          ))}
          <Cell buttons>
            {account && record.owner === account.username && (
              <span className="strip">
                <button
                  type="button"
                  disabled={disabled}
                  onClick={() => edit(record)}
                  ref={(button) => {
                    if (button) editButtons.current.set(record.id, button)
                    else editButtons.current.delete(record.id)
                  }}
                >
                  {EDIT_BUTTON}
                </button>
                <button type="button" className="quiet" disabled={disabled} onClick={() => remove(record)}>
                  {DELETE_BUTTON}
                </button>
              </span>
            )}
          </Cell>
        </Row>
      ))}
    </Table>
  )

  return (
    <>
      {question}
      {account && (
        <p className="actions">
          <button type="button" disabled={editing !== null || waiting} onClick={() => toForm(newForm.current)}>{texts.new}</button>
        </p>
      )}
      <Saved>{saved}</Saved>
      {editing && (
        <section className="edit">
          <h2 ref={editHeading} tabIndex={-1}>{`${EDIT_BUTTON} ${editing.name}`}</h2>
          {above}
          <FieldsForm
            fields={withAround}
            values={editing}
            submitLabel={SAVE_BUTTON}
            onSubmit={saveEdit}
            onCancel={close}
          />
        </section>
      )}
      {records.error && <LoadError what={texts.error} loaded={records} />}
      {problem && <Message error alert>{problem}</Message>}
      <h2 ref={listHeading} tabIndex={-1}>{texts.list}</h2>
      {!records.data && records.loading && <p className="waiting">{LOADING_MSG}</p>}
      {records.data?.length === 0 && <p>{texts.none}</p>}
      {records.data?.length > 0 && (orders
        ? <ListTools records={records.data} orders={orders}>{table}</ListTools>
        : table(records.data))}
      {children}
      {account && (
        // only hidden during an edit, so it keeps what was typed
        <div ref={newForm} className="new" hidden={editing !== null}>
          <h2>{texts.form}</h2>
          {!editing && above}
          <FieldsForm
            fields={withAround}
            submitLabel={texts.add}
            disabled={waiting}
            onSubmit={(values) => change(() => addRecord(path, { ...fixed, ...values }), `${values.name} added.`)}
          />
        </div>
      )}
    </>
  )
}

export default Records
