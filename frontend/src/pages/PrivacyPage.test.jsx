import { readFileSync } from 'node:fs'
import { render, screen } from '@testing-library/react'
import { expect, test } from 'vitest'
import { ACCOUNT_KEY } from '../account.js'
import { noProblems } from '../testdata/axe.js'
import PrivacyPage from './PrivacyPage.jsx'

const ACCOUNTS = readFileSync('../security/accounts.py', 'utf8')

test('says what is stored, as the code stores it', async () => {
  const { container } = render(<PrivacyPage />)
  const text = container.textContent
  expect(document.title).toBe('Privacy and terms | Mobile Vaccination Planner')
  expect(screen.getAllByRole('heading', { level: 2 }).map((heading) => heading.textContent)).toEqual([
    "What's stored about you", "What's in your browser", 'Who else sees something', 'Deleting', 'Terms'])
  // what an account has in the database: its name, a hash, the wrong passwords and the lock
  expect(text).toContain('it stores your username, your password in a form that can\'t be read back, how many wrong passwords were entered in a row, and until when the account is locked because of them')
  const [, stored] = ACCOUNTS.match(/account = \{([^}]*)\}/)
  expect(stored.split(',').map((line) => line.trim()).filter(Boolean)).toEqual([
    'dbc.MONGO_ID: username', 'PASSWORD_HASH: generate_password_hash(password)', 'WRONG_PASSWORDS: 0', 'LOCKED_UNTIL: 0'])
  expect(ACCOUNTS).not.toMatch(/email/i)
  // what the browser keeps: the username and the login, for as long as the backend takes it
  expect(ACCOUNT_KEY).toBe('account')
  expect(text).toContain('your browser keeps your username and a login that works for 7 days')
  expect(ACCOUNTS).toMatch(/^LOGIN_SECONDS = 7 \* 24 \* 60 \* 60$/m)
  expect(screen.getAllByRole('link').map((link) => [link.textContent, link.getAttribute('href')])).toEqual([
    ['Vercel', 'https://vercel.com/legal/privacy-policy'], ['OpenStreetMap', 'https://osmfoundation.org/wiki/Privacy_Policy'],
    ['Cloudflare', 'https://www.cloudflare.com/privacypolicy/']])
  expect(await noProblems(container)).toEqual([])
})
