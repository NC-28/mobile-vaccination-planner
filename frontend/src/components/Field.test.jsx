import { render, screen } from '@testing-library/react'
import { expect, test } from 'vitest'
import { noProblems } from '../testdata/axe.js'
import Field from './Field.jsx'

const HINT = 'All you have. A loaded site gets up to 250.'
const ERROR = 'At least 1.'

// the ids that describe a box, as their texts
const described = (box) => box.getAttribute('aria-describedby').split(' ').map((id) => document.getElementById(id).textContent)

test('the label holds only the question, and the hint and the error describe the box', async () => {
  const { container } = render(
    <Field name="doses" label="Available doses" hint={HINT} error={ERROR}>
      {(box) => <input {...box} type="number" />}
    </Field>,
  )
  const box = screen.getByLabelText('Available doses')
  expect(box.labels[0].textContent).toBe('Available doses')
  expect(described(box)).toEqual([HINT, ERROR])
  expect(box.getAttribute('aria-invalid')).toBe('true')
  // in this order: label, hint, box, error
  expect([...container.firstChild.children].map((part) => part.tagName)).toEqual(['LABEL', 'P', 'INPUT', 'P'])
  expect(await noProblems(container)).toEqual([])
})

test('a box without anything wrong is only described by its hint, or by nothing', () => {
  const { rerender } = render(<Field name="name" label="Name" hint={HINT}>{(box) => <input {...box} />}</Field>)
  expect(described(screen.getByLabelText('Name'))).toEqual([HINT])
  expect(screen.getByLabelText('Name').hasAttribute('aria-invalid')).toBe(false)
  rerender(<Field name="name" label="Name">{(box) => <input {...box} />}</Field>)
  expect(screen.getByLabelText('Name').hasAttribute('aria-describedby')).toBe(false)
})

test('several boxes are a group named by the question', async () => {
  const { container } = render(
    <Field name="hours" label="Working hours" error="Tick at least one day." group>
      {(box) => ['Mon', 'Tue'].map((day) => (
        <label key={day}>
          <input type="checkbox" aria-describedby={box['aria-describedby']} />
          {day}
        </label>
      ))}
    </Field>,
  )
  expect(screen.getByRole('group', { name: 'Working hours' })).toBeTruthy()
  expect(described(screen.getByLabelText('Tue'))).toEqual(['Tick at least one day.'])
  expect(await noProblems(container)).toEqual([])
})

test('a tick box has its question beside it', () => {
  render(<Field name="active" label="Open" tick>{(box) => <input {...box} type="checkbox" />}</Field>)
  expect(screen.getByLabelText('Open').type).toBe('checkbox')
  expect(screen.getByLabelText('Open').closest('label').textContent).toBe('Open')
})
