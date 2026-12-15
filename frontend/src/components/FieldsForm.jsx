import { useState } from 'react'
import { INT, NUMERIC } from '../form.js'

export const CANCEL_BUTTON = 'Cancel'

// what a field starts with: the given value, its default or its first choice
function startingValue(field, values) {
  const first = field.choices ? Object.keys(field.choices)[0] : ''
  return values[field.fld_nm] ?? field.default ?? first
}

// the box for one field. the browser checks the simple limits before sending
function FieldInput({ field, value, onChange }) {
  const props = { name: field.fld_nm, value, onChange: (e) => onChange(e.target.value), required: true }
  if (field.choices) {
    // a value that isn't a choice is shown as it is, not as another one
    const choices = value in field.choices ? field.choices : { [value]: value, ...field.choices }
    return (
      <select {...props}>
        {Object.entries(choices).map(([choice, text]) => (
          <option key={choice} value={choice}>{text}</option>
        ))}
      </select>
    )
  }
  if (field.input_type === NUMERIC) {
    const step = field.typecast === INT ? 1 : 'any'
    return <input {...props} type="number" min={field.low_value} step={step} />
  }
  return <input {...props} />
}

// a form for any fields, described as in form.js. onSubmit gets their values
// and returns a promise: if it fails, the form shows why and keeps what was
// typed, and if not, it starts again
function FieldsForm({ fields, values = {}, submitLabel, onSubmit, onCancel }) {
  const start = Object.fromEntries(
    fields.map((field) => [field.fld_nm, startingValue(field, values)]))
  const [typed, setTyped] = useState(start)
  const [sending, setSending] = useState(false)
  const [error, setError] = useState(null)

  async function handleSubmit(event) {
    // stop the browser from reloading the page
    event.preventDefault()
    setSending(true)
    setError(null)
    const entered = Object.fromEntries(fields.map(({ fld_nm: name, input_type: type }) => (
      [name, type === NUMERIC ? Number(typed[name]) : typed[name]])))
    try {
      await onSubmit(entered)
      setTyped(start)
    } catch (err) {
      setError(err.message)
    }
    setSending(false)
  }

  return (
    <form onSubmit={handleSubmit}>
      <fieldset className="fields-form" disabled={sending}>
        {fields.map((field) => (
          <label key={field.fld_nm}>
            {field.question}
            <FieldInput
              field={field}
              value={typed[field.fld_nm]}
              onChange={(value) => setTyped({ ...typed, [field.fld_nm]: value })}
            />
          </label>
        ))}
        <button type="submit">{submitLabel}</button>
        {onCancel && <button type="button" onClick={onCancel}>{CANCEL_BUTTON}</button>}
      </fieldset>
      {error && <p className="error">{error}</p>}
    </form>
  )
}

export default FieldsForm
