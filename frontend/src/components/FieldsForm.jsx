import { Fragment, useId, useState } from 'react'
import {
  CENTER, CUSTOM, DATE, HOURS, INT, NUMERIC, PASSWORD, PLACE, POINT, START, WEEK, YES_NO, noHours,
  toTyped, toValue,
} from '../form.js'
import Message from './Message.jsx'

export const CANCEL_BUTTON = 'Cancel'
export const LATITUDE = 'Latitude'
export const LONGITUDE = 'Longitude'
export const FROM = 'From'
export const TO = 'To'
export const NO_DAY_MSG = 'Tick at least one day'
export const NO_TICK_MSG = 'Tick at least one'
export const WAY = 'Starts from'
export const WAYS = {
  [CENTER]: 'The center of the county', [PLACE]: 'A place from a list', [CUSTOM]: 'Custom',
}
export const PLACE_LABEL = 'Place'
export const NOT_LOADED_MSG = "The places of this county aren't loaded yet"
export const NOT_LISTED_MSG = 'Pick a place from the list'

// what the browser calls the box for each of these. any other is for text
const BOX_TYPES = { [DATE]: 'date', [PASSWORD]: 'password' }

// the box for a field with one value. the browser checks the simple limits
// before sending
function FieldInput({ field, value, onChange, hintId }) {
  if (field.input_type === YES_NO) {
    return <input type="checkbox" checked={value} onChange={(e) => onChange(e.target.checked)} />
  }
  const props = {
    name: field.fld_nm, value, required: !field.optional, onChange: (e) => onChange(e.target.value),
    'aria-describedby': hintId,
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
  return (
    <input
      {...props}
      type={BOX_TYPES[field.input_type]}
      minLength={field.min_length}
      autoComplete={field.autocomplete}
      spellCheck={field.spellcheck}
    />
  )
}

// a list to tick at least one of
function TickList({ field, value, onChange }) {
  // one that was ticked can have left the list since
  const any = Object.keys(field.choices).some((choice) => value.includes(choice))
  return Object.entries(field.choices).map(([choice, text]) => (
    <label key={choice} className="tick">
      <input
        type="checkbox"
        checked={value.includes(choice)}
        onChange={() => onChange(
          value.includes(choice) ? value.filter((other) => other !== choice) : [...value, choice])}
        // the browser shows this and doesn't send the form
        ref={(box) => box?.setCustomValidity(any ? '' : NO_TICK_MSG)}
      />
      {text}
    </label>
  ))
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

// where a mobile unit starts. field.center is the point in the middle of the
// county, and field.places the points of its places by name, once they're loaded
function StartInputs({ field, value, onChange }) {
  const list = useId()
  const known = value.way !== CENTER || field.center
  return (
    <>
      <label>
        {WAY}
        <select
          value={value.way}
          onChange={(e) => onChange({ ...value, way: e.target.value })}
          // the browser shows this and doesn't send the form
          ref={(box) => box?.setCustomValidity(known ? '' : NOT_LOADED_MSG)}
        >
          {Object.entries(WAYS).map(([way, text]) => <option key={way} value={way}>{text}</option>)}
        </select>
      </label>
      {value.way === PLACE && (
        <label className="wide">
          {PLACE_LABEL}
          <input
            list={list}
            required
            value={value.place}
            onChange={(e) => onChange({ ...value, place: e.target.value })}
            ref={(box) => box?.setCustomValidity(
              !field.places ? NOT_LOADED_MSG : field.places.has(value.place) ? '' : NOT_LISTED_MSG)}
          />
          <datalist id={list}>
            {[...(field.places?.keys() ?? [])].map((name) => <option key={name} value={name} />)}
          </datalist>
        </label>
      )}
      {value.way === CUSTOM && <PointInputs value={value} onChange={onChange} />}
    </>
  )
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
const GROUPS = { [POINT]: PointInputs, [START]: StartInputs, [HOURS]: HoursInputs }

// a form for any fields, described as in form.js. onSubmit gets their values,
// and the ones that aren't what the form started with, and returns a promise:
// if it fails, the form shows why and keeps what was typed, and if not, it
// starts again. disabled is for while something else is being sent, hints gets
// what's typed so far and gives what to show about it, and children go above the
// button, which is the main one of its place unless main is false
function FieldsForm({ fields, values = {}, submitLabel, main = true, disabled, hints, onSubmit, onCancel, children }) {
  const id = useId()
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
          const Group = field.multiple ? TickList : GROUPS[field.input_type]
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
            <Fragment key={field.fld_nm}>
              <label>
                {field.question}
                <FieldInput {...props} hintId={field.hint && `${id}-${field.fld_nm}`} />
              </label>
              {field.hint && <p id={`${id}-${field.fld_nm}`} className="hint">{field.hint}</p>}
            </Fragment>
          )
        })}
        {children}
        <button type="submit" className={main ? 'main' : undefined}>{submitLabel}</button>
        {onCancel && <button type="button" onClick={onCancel}>{CANCEL_BUTTON}</button>}
      </fieldset>
      {hints?.(typed)}
      {error && <Message error alert>{error}</Message>}
    </form>
  )
}

export default FieldsForm
