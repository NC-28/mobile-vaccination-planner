import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test } from 'vitest'
import { LABELS, SUBMIT_BUTTON } from '../components/CampaignForm.jsx'
import CampaignsPage, { READY_TITLE } from './CampaignsPage.jsx'

const DOSES = 1000
const RADIUS = 2.5

test('shows no summary before a campaign is created', () => {
  render(<CampaignsPage />)
  expect(screen.queryByText(READY_TITLE)).toBeNull()
})

test('shows a summary after creating a campaign', async () => {
  const user = userEvent.setup()
  render(<CampaignsPage />)
  await user.type(screen.getByLabelText(LABELS.available_doses), String(DOSES))
  await user.type(screen.getByLabelText(LABELS.radius_km), String(RADIUS))
  await user.click(screen.getByRole('button', { name: SUBMIT_BUTTON }))
  expect(screen.getByText(READY_TITLE)).toBeTruthy()
  expect(screen.getByText(`${LABELS.available_doses}: ${DOSES}`)).toBeTruthy()
  expect(screen.getByText(`${LABELS.radius_km}: ${RADIUS}`)).toBeTruthy()
})
