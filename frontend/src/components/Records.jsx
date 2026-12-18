import { useMemo, useState } from 'react'
import { useAccount } from '../account.js'
import { addRecord, deleteRecord, updateRecord } from '../api/client.js'
import { POINT } from '../form.js'
import useLoad from '../useLoad.js'
import FieldsForm from './FieldsForm.jsx'
import LoadError from './LoadError.jsx'
import Message from './Message.jsx'
import { useQuestion } from './Question.jsx'

export const LOADING_MSG = 'Loading…'
export const SAVE_BUTTON = 'Save changes'
export const EDIT_BUTTON = 'Edit'
export const DELETE_BUTTON = 'Delete'
const DELETE_QUESTION = "This can't be undone."

// a list to add to, edit and delete from, like sites or mobile units. a person can
// only change their own, and a visitor nothing.
// load(arg) gives the records, path is where to send changes, fields are for
// the form, fixed are fields a new one has that aren't in the form, and columns
// are for the table: [header, function that gives what to show]. onWaiting says
// if a change is being sent, so the page can keep this open until it's answered
function Records({ load, arg, path, fields, fixed, columns, texts, onWaiting }) {
  const account = useAccount()
  const records = useLoad(load, arg)
  // the record in the form, as it was when edit was pressed
  const [editing, setEditing] = useState(null)
  const [waiting, setWaiting] = useState(false)
  const [problem, setProblem] = useState(null)
  const [ask, question] = useQuestion()
  // a new one's place is picked on a map of the others
  const around = useMemo(() => records.data?.map(({ location }) => location).filter(Boolean), [records.data])
  const withAround = useMemo(
    () => fields.map((field) => (field.input_type === POINT ? { ...field, around } : field)), [fields, around])

  // make a change, then show the list as it is now, even if it failed
  async function change(request) {
    setProblem(null)
    setWaiting(true)
    onWaiting?.(true)
    try {
      await request()
    } finally {
      setWaiting(false)
      onWaiting?.(false)
      records.reload()
    }
  }

  async function saveEdit(_, changes) {
    if (Object.keys(changes).length > 0) {
      await change(() => updateRecord(path, editing, changes))
    }
    setEditing(null)
  }

  async function remove(record) {
    const title = `${DELETE_BUTTON} ${record.name}?`
    if (!await ask({ title, text: DELETE_QUESTION, yes: DELETE_BUTTON, danger: true })) {
      return
    }
    try {
      await change(() => deleteRecord(path, record))
    } catch (err) {
      setProblem(err.message)
    }
  }

  // one thing at a time, and never on a list that's out of date
  const disabled = waiting || records.loading || records.error !== null || editing !== null

  return (
    <>
      {question}
      {account && (
        // only hidden during an edit, so it keeps what was typed
        <div hidden={editing !== null}>
          <FieldsForm
            fields={withAround}
            submitLabel={texts.add}
            disabled={waiting}
            onSubmit={(values) => change(() => addRecord(path, { ...fixed, ...values }))}
          />
        </div>
      )}
      {editing && (
        <>
          <h2>{`${EDIT_BUTTON} ${editing.name}`}</h2>
          <FieldsForm
            fields={withAround}
            values={editing}
            submitLabel={SAVE_BUTTON}
            onSubmit={saveEdit}
            onCancel={() => setEditing(null)}
          />
        </>
      )}
      {records.error && <LoadError what={texts.error} loaded={records} />}
      {problem && <Message error alert>{problem}</Message>}
      {!records.data && records.loading && <p className="waiting">{LOADING_MSG}</p>}
      {records.data?.length === 0 && <p>{texts.none}</p>}
      {records.data?.length > 0 && (
        <table className="data-table">
          <thead>
            <tr>
              {columns.map(([header]) => <th key={header}>{header}</th>)}
              <td />
            </tr>
          </thead>
          <tbody>
            {records.data.map((record) => (
              <tr key={record.id}>
                {columns.map(([header, show]) => <td key={header}>{show(record)}</td>)}
                <td className="buttons">
                  {account && record.owner === account.username && (
                    <>
                      <button type="button" disabled={disabled} onClick={() => setEditing(record)}>
                        {EDIT_BUTTON}
                      </button>
                      <button type="button" disabled={disabled} onClick={() => remove(record)}>
                        {DELETE_BUTTON}
                      </button>
                    </>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </>
  )
}

export default Records
