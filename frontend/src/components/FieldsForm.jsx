import { useState } from 'react'
import {
  HOURS, INT, NUMERIC, POINT, WEEK, YES_NO, noHours, toTyped, toValue,
} from '../form.js'

export const CANCEL_BUTTON = 'Cancel'
export const LATITUDE = 'Latitude'
export const LONGITUDE = 'Longitude'
export const FROM = 'From'
export const TO = 'To'
export const NO_DAY_MSG = 'Tick at least one day'

// the box for a field with one value. the browser checks the simple limits
// before sending
function FieldInput({ field, value, onChange }) {
  if (field.input_type === YES_NO) {
    return <input type="checkbox" checked={value} onChange={(e) => onChange(e.target.checked)} />
  }
  const props = {
    name: field.fld_nm, value, required: !field.optional, onChange: (e) => onChange(e.target.value),
  }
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

function PointInputs({ value, onChange }) {
  const boxes = [[LATITUDE, 'lat', 90], [LONGITUDE, 'lon', 180]]
  return boxes.map(([label, name, limit]) => (
    <label key={name}>
      {label}
      <input
        type="number"
        step="any"
        min={-limit}
        max={limit}
        required
        value={value[name]}
        onChange={(e) => onChange({ ...value, [name]: e.target.value })}
      />
    </label>
  ))
}

function HoursInputs({ field, value, onChange }) {
  // optional ones can be left blank, but not half filled in
  const required = !field.optional || !noHours(value)
  const noDay = required && value.days.length === 0

  function toggle(day) {
    const { days } = value
    onChange({ ...value, days: days.includes(day) ? days.filter((other) => other !== day) : [...days, day] })
  }

  return (
    <>
      {WEEK.map((day) => (
        <label key={day}>
          {day}
          <input
            type="checkbox"
            checked={value.days.includes(day)}
            onChange={() => toggle(day)}
            // the browser shows this and doesn't send the form
            ref={(box) => box?.setCustomValidity(noDay ? NO_DAY_MSG : '')}
          />
        </label>
      ))}
      {[[FROM, 'start'], [TO, 'end', value.start]].map(([label, name, earliest]) => (
        <label key={name}>
          {label}
          <input
            type="time"
            min={earliest}
            required={required}
            value={value[name]}
            onChange={(e) => onChange({ ...value, [name]: e.target.value })}
          />
        </label>
      ))}
    </>
  )
}

// the fields that take several boxes
const GROUPS = { [POINT]: PointInputs, [HOURS]: HoursInputs }

// a form for any fields, described as in form.js. onSubmit gets their values,
// and the ones that aren't what the form started with, and returns a promise:
// if it fails, the form shows why and keeps what was typed, and if not, it
// starts again. disabled is for while something else is being sent
function FieldsForm({ fields, values = {}, submitLabel, disabled, onSubmit, onCancel }) {
  const start = Object.fromEntries(
    fields.map((field) => [field.fld_nm, toTyped(field, values[field.fld_nm])]))
  const [typed, setTyped] = useState(start)
  const [sending, setSending] = useState(false)
  const [error, setError] = useState(null)

  async function handleSubmit(event) {
    // stop the browser from reloading the page
    event.preventDefault()
    setSending(true)
    setError(null)
    const entered = {}
    const changes = {}
    for (const field of fields) {
      const name = field.fld_nm
      entered[name] = toValue(field, typed[name])
      if (JSON.stringify(entered[name]) !== JSON.stringify(toValue(field, start[name]))) {
        changes[name] = entered[name]
      }
    }
    try {
      await onSubmit(entered, changes)
      setTyped(start)
    } catch (err) {
      setError(err.message)
    }
    setSending(false)
  }

  return (
    <form onSubmit={handleSubmit}>
      <fieldset className="fields-form" disabled={sending || disabled}>
        {fields.map((field) => {
          const Group = GROUPS[field.input_type]
          const props = {
            field,
            value: typed[field.fld_nm],
            onChange: (value) => setTyped({ ...typed, [field.fld_nm]: value }),
          }
          return Group ? (
            <fieldset key={field.fld_nm} className="field-group">
              <legend>{field.question}</legend>
              <Group {...props} />
            </fieldset>
          ) : (
            <label key={field.fld_nm}>
              {field.question}
              <FieldInput {...props} />
            </label>
          )
        })}
        <button type="submit">{submitLabel}</button>
        {onCancel && <button type="button" onClick={onCancel}>{CANCEL_BUTTON}</button>}
      </fieldset>
      {error && <p className="error">{error}</p>}
    </form>
  )
}

export default FieldsForm
