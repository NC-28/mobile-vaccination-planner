import { useId } from 'react'
import Icon from './Icon.jsx'

// one question of a form: its label, a hint, the control and what's wrong with it, in this order. the
// label holds only the question. a question with several boxes is a group with a legend, and a tick box
// has its label beside it. children is a function that gets what every box of the question needs: its
// id, and the hint and the error that describe it. name is the field's, so a form can tell whose box it is
function Field({ name, label, hint, error, group, tick, wide, children }) {
  const id = useId()
  const [hintId, errorId] = [hint && `${id}-hint`, error && `${id}-error`]
  const box = {
    id: `${id}-box`,
    'aria-describedby': [hintId, errorId].filter(Boolean).join(' ') || undefined,
    'aria-invalid': error ? true : undefined,
  }
  const Tag = group ? 'fieldset' : 'div'
  return (
    <Tag className={group || wide ? 'field wide' : 'field'} data-field={name}>
      {group && <legend>{label}</legend>}
      {!group && !tick && <label htmlFor={box.id}>{label}</label>}
      {tick && (
        <label className="tick">
          {children(box)}
          {label}
        </label>
      )}
      {hint && <p id={hintId} className="hint">{hint}</p>}
      {!tick && children(box)}
      {error && (
        <p id={errorId} className="field-error">
          <Icon name="alert" size={16} />
          {error}
        </p>
      )}
    </Tag>
  )
}

export default Field
