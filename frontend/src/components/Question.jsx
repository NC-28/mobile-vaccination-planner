import { useCallback, useEffect, useId, useRef, useState } from 'react'
import { CANCEL_BUTTON } from './FieldsForm.jsx'

// asks before something is gone for good. from is what had the focus, which gets it back
function Question({ title, text, yes, danger, from, onAnswer }) {
  const id = useId()
  const box = useRef(null)
  const cancel = useRef(null)

  useEffect(() => {
    if (!box.current.open) {
      box.current.showModal()
    }
    cancel.current.focus()
    return () => from?.focus()
  }, [from])

  return (
    // the browser closes it on esc, which means no
    <dialog ref={box} aria-labelledby={`${id}-title`} aria-describedby={`${id}-text`} onClose={() => onAnswer(false)}>
      <h2 id={`${id}-title`}>{title}</h2>
      <p id={`${id}-text`}>{text}</p>
      <div className="answers">
        {/* not for the second press of a double click on the button that asked */}
        <button
          type="button"
          className={danger ? 'danger' : 'main'}
          onClick={(event) => event.detail < 2 && onAnswer(true)}
        >
          {yes}
        </button>
        <button type="button" ref={cancel} onClick={() => onAnswer(false)}>{CANCEL_BUTTON}</button>
      </div>
    </dialog>
  )
}

// gives [ask, question]: await ask({ title, text, yes }) is true or false, yes is the button's word,
// and danger is for what gets deleted. the page shows question
export function useQuestion() {
  const [asked, setAsked] = useState(null)
  const ask = useCallback((question) => new Promise((resolve) => {
    setAsked({ ...question, resolve, from: document.activeElement })
  }), [])

  function answer(yes) {
    setAsked(null)
    asked.resolve(yes)
  }

  const question = asked && (
    <Question
      title={asked.title}
      text={asked.text}
      yes={asked.yes}
      danger={asked.danger}
      from={asked.from}
      onAnswer={answer}
    />
  )
  return [ask, question]
}
