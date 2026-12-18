import { act, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, useNavigate } from 'react-router-dom'
import { beforeEach, expect, test } from 'vitest'
import { setAccount } from '../account.js'
import { SITE_NAME } from '../pages.js'
import login from '../testdata/login.json'
import Header, { MENU_BUTTON } from './Header.jsx'

beforeEach(() => setAccount(null))

function Back() {
  const navigate = useNavigate()
  return <button type="button" onClick={() => navigate(-1)}>Back</button>
}

function open() {
  render(<MemoryRouter initialEntries={['/sites']}><Header /><Back /></MemoryRouter>)
  return userEvent.setup()
}

const menu = () => screen.getByRole('button', { name: MENU_BUTTON })
const links = () => screen.getAllByRole('link').map((link) => [link.textContent, link.getAttribute('href')])

test('has one link to each page that the person can use', () => {
  open()
  expect(links()).toEqual([
    ['Skip to content', '#content'], ['Mobile Vaccination Planner', '/'], ['Map', '/map'], ['Sites', '/sites'],
    ['Example plan', '/example'], ['How it works', '/how-it-works'], ['Log in', '/login'], ['Sign up', '/signup']])
  act(() => setAccount(login))
  expect(links()).toEqual([
    ['Skip to content', '#content'], ['Mobile Vaccination Planner', '/'], ['Campaigns', '/campaigns'],
    ['Mobile units', '/units'], ['Map', '/map'], ['Sites', '/sites'], ['How it works', '/how-it-works'],
    [login.username, '/account']])
})

test('the menu of a phone opens and closes with its button, with esc and with a link', async () => {
  const user = open()
  const isOpen = () => menu().getAttribute('aria-expanded')
  expect(isOpen()).toBe('false')
  await user.click(menu())
  expect(isOpen()).toBe('true')
  await user.click(menu())
  expect(isOpen()).toBe('false')
  await user.click(menu())
  await user.tab()
  await user.keyboard('{Escape}')
  expect(isOpen()).toBe('false')
  expect(document.activeElement).toBe(menu())
  for (const name of ['Map', SITE_NAME]) {
    await user.click(menu())
    expect(isOpen()).toBe('true')
    await user.click(screen.getByRole('link', { name }))
    expect(isOpen()).toBe('false')
    // also where it was opened before
    await user.click(screen.getByRole('button', { name: 'Back' }))
    expect(isOpen()).toBe('false')
  }
})
