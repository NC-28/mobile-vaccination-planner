import { readFileSync } from 'node:fs'
import { expect, test } from 'vitest'
import { DOSES_PER_SITE, FEMA_PLAYBOOK, GREEDY_SHARE, LOGIN_DAYS, MAX_CAMPAIGNS, MAX_OWN_SITES, MAX_UNITS } from './limits.js'

// the number that a line of the backend sets, like MAX_UNITS = 20
function backend(file, name) {
  const [, value] = readFileSync(`../${file}`, 'utf8').match(new RegExp(`^${name} = (.+?)\\s*(#.*)?$`, 'm'))
  return value.split('*').reduce((product, factor) => product * Number(factor), 1)
}

test('the limits are those of the backend', () => {
  expect(MAX_CAMPAIGNS).toBe(backend('campaigns/query.py', 'MAX_CAMPAIGNS'))
  expect(MAX_UNITS).toBe(backend('mobile_units/query.py', 'MAX_UNITS'))
  expect(MAX_OWN_SITES).toBe(backend('vaccination_sites/query.py', 'MAX_OWN_SITES'))
  expect(LOGIN_DAYS * 24 * 60 * 60).toBe(backend('security/accounts.py', 'LOGIN_SECONDS'))
  expect(DOSES_PER_SITE).toBe(backend('candidate_sites/query.py', 'DEFAULT_CAPACITY'))
  expect(readFileSync('../ARCHITECTURE.md', 'utf8')).toContain(`it always reaches at least ${GREEDY_SHARE}% of the people`)
  // the source of the 250 doses, as the README of the candidate sites names it
  expect(readFileSync('../candidate_sites/README.md', 'utf8')).toContain(FEMA_PLAYBOOK)
})
