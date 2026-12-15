import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test, vi } from 'vitest'
import CampaignForm, {
  DEFAULT_OBJECTIVE, LABELS, NEGATIVE_ERROR, OBJECTIVES, RADIUS_ERROR, SUBMIT_BUTTON,
} from './CampaignForm.jsx'

// values that pass every rule
const VALID = { available_doses: 1000, mobile_units: 3, max_sites: 5, radius_km: 2.5 }
const NEGATIVE_DOSES = -5
const ZERO_RADIUS = 0

// type each value into its field and click create
async function fillAndSubmit(user, values) {
  for (const [name, value] of Object.entries(values)) {
    await user.type(screen.getByLabelText(LABELS[name]), String(value))
  }
  await user.click(screen.getByRole('button', { name: SUBMIT_BUTTON }))
}

test('passes the entered campaign to onSubmit as numbers', async () => {
  const user = userEvent.setup()
  const onSubmit = vi.fn()
  render(<CampaignForm onSubmit={onSubmit} />)
  await fillAndSubmit(user, VALID)
  expect(onSubmit).toHaveBeenCalledWith({ ...VALID, objective: DEFAULT_OBJECTIVE })
})

test('starts with maximum coverage as the objective', () => {
  render(<CampaignForm onSubmit={vi.fn()} />)
  const select = screen.getByLabelText(LABELS.objective)
  expect(select.value).toBe(DEFAULT_OBJECTIVE)
  expect(screen.getByRole('option', { name: OBJECTIVES[DEFAULT_OBJECTIVE] })).toBeTruthy()
})

test('shows an error and does not submit negative doses', async () => {
  const user = userEvent.setup()
  const onSubmit = vi.fn()
  render(<CampaignForm onSubmit={onSubmit} />)
  await fillAndSubmit(user, { ...VALID, available_doses: NEGATIVE_DOSES })
  expect(screen.getByText(`${LABELS.available_doses} ${NEGATIVE_ERROR}`)).toBeTruthy()
  expect(onSubmit).not.toHaveBeenCalled()
})

test('shows an error for a radius of 0', async () => {
  const user = userEvent.setup()
  const onSubmit = vi.fn()
  render(<CampaignForm onSubmit={onSubmit} />)
  await fillAndSubmit(user, { ...VALID, radius_km: ZERO_RADIUS })
  expect(screen.getByText(RADIUS_ERROR)).toBeTruthy()
  expect(onSubmit).not.toHaveBeenCalled()
})

test('fixing the radius clears the error and submits', async () => {
  const user = userEvent.setup()
  const onSubmit = vi.fn()
  render(<CampaignForm onSubmit={onSubmit} />)
  await fillAndSubmit(user, { ...VALID, radius_km: ZERO_RADIUS })
  await user.clear(screen.getByLabelText(LABELS.radius_km))
  await fillAndSubmit(user, { radius_km: VALID.radius_km })
  expect(screen.queryByText(RADIUS_ERROR)).toBeNull()
  expect(onSubmit).toHaveBeenCalledTimes(1)
})
