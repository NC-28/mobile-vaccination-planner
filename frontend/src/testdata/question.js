import { screen, within } from '@testing-library/react'

// the text of the question on the screen, if there's one
export const asked = () => screen.queryByRole('dialog')?.textContent

export function answerWith(user, name) {
  return user.click(within(screen.getByRole('dialog')).getByRole('button', { name }))
}
