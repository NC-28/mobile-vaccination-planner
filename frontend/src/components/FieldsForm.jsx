import { useEffect, useId, useRef, useState } from 'react'
import { formatDate } from '../dates.js'
import {
  CENTER, CUSTOM, DATE, HOURS, INT, NUMERIC, PASSWORD, PLACE, POINT, START, WEEK, YES_NO, noHours,
  toTyped, toValue,
} from '../form.js'
import Field from './Field.jsx'
import Message from './Message.jsx'
import PointPicker from './PointPicker.jsx'

export const CANCEL_BUTTON = 'Cancel'
export const LATITUDE = 'Latitude'
export const LONGITUDE = 'Longitude'
export const FROM = 'From'
export const TO = 'To'
export const NO_DAY_MSG = 'Tick at least one day.'
export const NO_TICK_MSG = 'Tick at least one.'
export const END_MSG = 'The end has to be after the start.'
export const WORKDAYS_BUTTON = 'Mon to Fri'
export const WAY = 'Starts from'
export const WAYS = {
  [CENTER]: 'The center of the county', [PLACE]: 'A place from a list', [CUSTOM]: 'Custom',
}
export const PLACE_LABEL = 'Place'
export const NOT_LOADED_MSG = "The places of this county aren't loaded yet."
export const NOT_LISTED_MSG = 'Pick a place from the list.'
export const SENDING_MSG = 'Sending…'

const WORKDAYS = WEEK.slice(0, 5)

// what the browser calls the box for each of these. any other is for text
const BOX_TYPES = { [DATE]: 'date', [PASSWORD]: 'password' }

// a question as part of a sentence, without the unit in brackets: Radius (km) is radius
const lower = (text) => text[0].toLowerCase() + text.slice(1).replace(/ \(.+\)$/, '')

// or the wheel would change the number of a box that has the focus
const letGo = (event) => event.currentTarget.blur()

// what's wrong with a box, in words. name is what it asks for. the own messages of a box come first, and
// a date or a time that's only half typed is still missing
function problem(box, name) {
  const { validity } = box
  if (validity.customError) return box.validationMessage
  if (validity.badInput && box.type === 'number') return 'Enter a number.'
  if (validity.valueMissing || validity.badInput) return `Fill in ${lower(name)}.`
  if (validity.rangeUnderflow) return `At least ${box.min}.`
  if (validity.rangeOverflow) return `At most ${box.max}.`
  if (validity.stepMismatch) return 'A whole number, please.'
  if (validity.tooShort) return `At least ${box.minLength} characters.`
  return box.validationMessage
}

// the box for a field with one value. the browser checks the simple limits
// before sending, and own says what else is wrong with it
function FieldInput({ field, value, onChange, box, own }) {
  if (field.input_type === YES_NO) {
    return <input {...box} type="checkbox" checked={value} onChange={(e) => onChange(e.target.checked)} />
  }
  const props = {
    ...box, name: field.fld_nm, value, required: !field.optional, onChange: (e) => onChange(e.target.value),
    // the browser shows this and doesn't send the form
    ref: (it) => it?.setCustomValidity(own ?? ''),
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
    const whole = field.typecast === INT
    return (
      <input
        {...props}
        type="number"
        min={field.low_value}
        step={whole ? 1 : 'any'}
        inputMode={whole ? 'numeric' : 'decimal'}
        onWheel={letGo}
      />
    )
  }
  if (field.input_type === DATE) {
    return (
      <>
        <input {...props} type="date" />
        {/* the box shows the date the way the browser likes it */}
        {value && <p className="hint in-words">{formatDate(value)}</p>}
      </>
    )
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
function TickList({ field, value, onChange, box }) {
  // one that was ticked can have left the list since
  const any = Object.keys(field.choices).some((choice) => value.includes(choice))
  return (
    <div className="tick-list">
      {Object.entries(field.choices).map(([choice, text]) => (
        <label key={choice} className="tick">
          <input
            type="checkbox"
            aria-describedby={box['aria-describedby']}
            aria-invalid={box['aria-invalid']}
            checked={value.includes(choice)}
            onChange={() => onChange(
              value.includes(choice) ? value.filter((other) => other !== choice) : [...value, choice])}
            // the browser shows this and doesn't send the form
            ref={(it) => it?.setCustomValidity(any ? '' : NO_TICK_MSG)}
          />
          {text}
        </label>
      ))}
    </div>
  )
}

// a point as numbers, [lon, lat], or null while the boxes don't have one
function pointOf({ lat, lon }) {
  const [x, y] = [Number(lon), Number(lat)]
  return lat !== '' && lon !== '' && Math.abs(x) <= 180 && Math.abs(y) <= 90 ? [x, y] : null
}

// a map to press on, and the two boxes, which work without it. field.around has the points to show at first
function PointInputs({ field, value, onChange, box }) {
  const boxes = [[LATITUDE, 'lat', 90], [LONGITUDE, 'lon', 180]]
  return (
    <>
      <PointPicker
        value={pointOf(value)}
        around={field.around}
        onChange={([lon, lat]) => onChange({ ...value, lat: String(lat), lon: String(lon) })}
      />
      <div className="pair">
        {boxes.map(([label, name, limit]) => (
          <label key={name}>
            {label}
            <input
              type="number"
              step="any"
              min={-limit}
              max={limit}
              required
              data-name={label}
              aria-describedby={box['aria-describedby']}
              aria-invalid={box['aria-invalid']}
              value={value[name]}
              onChange={(e) => onChange({ ...value, [name]: e.target.value })}
              onWheel={letGo}
            />
          </label>
        ))}
      </div>
    </>
  )
}

// where a mobile unit starts. field.center is the point in the middle of the
// county, and field.places the points of its places by name, once they're loaded
function StartInputs({ field, value, onChange, box }) {
  const list = useId()
  const known = value.way !== CENTER || field.center
  return (
    <>
      <label>
        {WAY}
        <select
          value={value.way}
          aria-describedby={box['aria-describedby']}
          aria-invalid={box['aria-invalid']}
          onChange={(e) => onChange({ ...value, way: e.target.value })}
          // the browser shows this and doesn't send the form
          ref={(it) => it?.setCustomValidity(known ? '' : NOT_LOADED_MSG)}
        >
          {Object.entries(WAYS).map(([way, text]) => <option key={way} value={way}>{text}</option>)}
        </select>
      </label>
      {value.way === PLACE && (
        <label>
          {PLACE_LABEL}
          <input
            list={list}
            required
            data-name={PLACE_LABEL}
            aria-describedby={box['aria-describedby']}
            aria-invalid={box['aria-invalid']}
            value={value.place}
            onChange={(e) => onChange({ ...value, place: e.target.value })}
            ref={(it) => it?.setCustomValidity(
              !field.places ? NOT_LOADED_MSG : field.places.has(value.place) ? '' : NOT_LISTED_MSG)}
          />
          <datalist id={list}>
            {[...(field.places?.keys() ?? [])].map((name) => <option key={name} value={name} />)}
          </datalist>
        </label>
      )}
      {value.way === CUSTOM && <PointInputs field={field} value={value} onChange={onChange} box={box} />}
    </>
  )
}

function HoursInputs({ field, value, onChange, box }) {
  // optional ones can be left blank, but not half filled in
  const required = !field.optional || !noHours(value)
  const noDay = required && value.days.length === 0
  // the backend refuses an end that isn't after the start, and the browser would let the same time through
  const early = value.start && value.end && value.end <= value.start
  const notes = { 'aria-describedby': box['aria-describedby'], 'aria-invalid': box['aria-invalid'] }

  function toggle(day) {
    const { days } = value
    onChange({ ...value, days: days.includes(day) ? days.filter((other) => other !== day) : [...days, day] })
  }

  return (
    <>
      <div className="days">
        <span className="week">
          {WEEK.map((day) => (
            <label key={day}>
              <input
                type="checkbox"
                {...notes}
                checked={value.days.includes(day)}
                onChange={() => toggle(day)}
                // the browser shows this and doesn't send the form
                ref={(it) => it?.setCustomValidity(noDay ? NO_DAY_MSG : '')}
              />
              {day}
            </label>
          ))}
        </span>
        <button type="button" className="quiet" onClick={() => onChange({ ...value, days: WORKDAYS })}>
          {WORKDAYS_BUTTON}
        </button>
      </div>
      <div className="pair">
        {[[FROM, 'start'], [TO, 'end']].map(([label, name]) => (
          <label key={name}>
            {label}
            <input
              type="time"
              required={required}
              {...notes}
              value={value[name]}
              onChange={(e) => onChange({ ...value, [name]: e.target.value })}
              ref={(it) => name === 'end' && it?.setCustomValidity(early ? END_MSG : '')}
            />
          </label>
        ))}
      </div>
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
// button, which is the main one of its place unless main is false. check gets what's
// typed too, and gives what's wrong with it by the names of the fields, like a day
// that can't be
function FieldsForm({
  fields, values = {}, submitLabel, main = true, disabled, hints, check, onSubmit, onCancel, children,
}) {
  const form = useRef(null)
  const start = Object.fromEntries(
    fields.map((field) => [field.fld_nm, toTyped(field, values[field.fld_nm])]))
  const [typed, setTyped] = useState(start)
  const own = check?.(typed) ?? {}
  const [sending, setSending] = useState(false)
  const [error, setError] = useState(null)
  // what's wrong with each field, by its name
  const [wrong, setWrong] = useState({})
  // whether the first box that's wrong still has to get the focus
  const tried = useRef(false)
  // while it sends, everything is off and the focus has no place, so it comes back here afterwards
  const back = useRef(null)

  useEffect(() => {
    // unless the person has put it somewhere else meanwhile
    const lost = [document.body, null].includes(document.activeElement) || form.current.contains(document.activeElement)
    if (!sending && back.current && lost) {
      form.current.querySelector(back.current)?.focus()
    }
    if (!sending) {
      back.current = null
    }
  }, [sending])

  // the browser checks each box before it sends, and says here what's wrong. it shows nothing itself
  function handleInvalid(event) {
    const box = event.target
    const name = box.closest('[data-field]')?.dataset.field
    const field = fields.find(({ fld_nm: fieldName }) => fieldName === name)
    // a box that isn't one of the fields says it the browser's way
    if (!field) {
      return
    }
    event.preventDefault()
    if (tried.current) {
      tried.current = false
      box.focus()
    }
    // the first box of a field says it
    const said = problem(box, box.dataset.name ?? field.question)
    setWrong((before) => (before[name] ? before : { ...before, [name]: said }))
  }

  // what a box says goes when it changes, and so does what check says about another box, if that changes too
  function change(name, value) {
    const next = { ...typed, [name]: value }
    const nextOwn = check?.(next) ?? {}
    setTyped(next)
    setWrong((before) => Object.fromEntries(Object.entries(before).filter(
      ([other]) => other !== name && nextOwn[other] === own[other])))
  }

  // a new try says anew what's wrong
  function tryAgain() {
    tried.current = true
    setWrong({})
  }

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
    tried.current = false
    try {
      await onSubmit(entered, changes)
      setTyped(start)
      back.current = 'input, select'
    } catch (err) {
      setError(err.message)
      back.current = '[type=submit]'
    }
    setSending(false)
  }

  return (
    <form ref={form} onSubmit={handleSubmit} onInvalidCapture={handleInvalid}>
      <fieldset className="fields-form" disabled={sending || disabled}>
        {fields.map((field) => {
          const name = field.fld_nm
          const Group = field.multiple ? TickList : GROUPS[field.input_type]
          const props = { field, value: typed[name], onChange: (value) => change(name, value) }
          const hint = typeof field.hint === 'function' ? field.hint(typed) : field.hint
          return (
            <Field
              key={name}
              name={name}
              label={field.question}
              hint={hint}
              error={wrong[name]}
              group={Boolean(Group)}
              tick={field.input_type === YES_NO}
              wide={!field.input_type && !field.choices}
            >
              {(box) => (Group ? <Group {...props} box={box} /> : <FieldInput {...props} box={box} own={own[name]} />)}
            </Field>
          )
        })}
        {children}
        <div className="send">
          <button type="submit" className={main ? 'main' : undefined} onClick={tryAgain}>
            {submitLabel}
          </button>
          {onCancel && <button type="button" onClick={onCancel}>{CANCEL_BUTTON}</button>}
          {sending && <span className="sending">{SENDING_MSG}</span>}
        </div>
      </fieldset>
      {error && <Message error alert>{error}</Message>}
      {hints?.(typed)}
    </form>
  )
}

export default FieldsForm
