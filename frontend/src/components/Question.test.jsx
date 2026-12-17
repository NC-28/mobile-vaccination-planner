import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test, vi } from 'vitest'
import { noProblems } from '../testdata/axe.js'
import { CANCEL_BUTTON } from './FieldsForm.jsx'
import { useQuestion } from './Question.jsx'

const QUESTION = { title: 'Delete Van 1?', text: "This can't be undone.", yes: 'Delete' }
const ASK = 'Ask'

// a button that asks, and what was answered
function Asks({ onAnswer }) {
  const [ask, question] = useQuestion()
  return (
    <>
      <button type="button" onClick={async () => onAnswer(await ask(QUESTION))}>{ASK}</button>
      {question}
    </>
  )
}

const button = (name) => screen.getByRole('button', { name })

async function open() {
  const user = userEvent.setup()
  const onAnswer = vi.fn()
  render(<Asks onAnswer={onAnswer} />)
  await user.click(button(ASK))
  return { user, onAnswer }
}

test('says what it is about, and waits for an answer', async () => {
  const { onAnswer } = await open()
  // read out when it opens
  expect(screen.getByRole('dialog', { name: QUESTION.title, description: QUESTION.text }).open).toBe(true)
  // so that a press of enter by mistake deletes nothing
  expect(document.activeElement).toBe(button(CANCEL_BUTTON))
  expect(onAnswer).not.toHaveBeenCalled()
  expect(await noProblems(document.body)).toEqual([])
})

test('the second press of a double click on the button that asked is no answer', async () => {
  const { onAnswer } = await open()
  fireEvent.click(button(QUESTION.yes), { detail: 2 })
  expect(screen.getByRole('dialog')).toBeTruthy()
  expect(onAnswer).not.toHaveBeenCalled()
})

test.each([
  ['yes', (user) => user.click(button(QUESTION.yes)), true],
  ['cancel', (user) => user.click(button(CANCEL_BUTTON)), false],
  ['esc', (user) => user.keyboard('{Escape}'), false],
])('answered once with %s, and the focus goes back', async (_, answer, expected) => {
  const { user, onAnswer } = await open()
  await answer(user)
  await waitFor(() => expect(onAnswer.mock.calls).toEqual([[expected]]))
  expect(screen.queryByRole('dialog')).toBeNull()
  expect(document.activeElement).toBe(button(ASK))
})
