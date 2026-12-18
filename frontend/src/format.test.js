import { expect, test } from 'vitest'
import { SITES_KEY } from './api/client.js'
import { ANY_TIME, areaName, formatDays, formatHours, formatName, formatTime, nearTown, townOf, townsOf } from './format.js'
import candidatesAnswer from './testdata/candidateSites.json'

// names as they are in the source files
test.each([
  ['F P DONNELLY SCHOOL', 'F P Donnelly School'],
  ['CVS ALBANY LLC', 'CVS Albany LLC'],
  ['MACARTHUR AIRPORT SCHOOL', 'MacArthur Airport School'],
  ['PS/IS 157 BENJAMIN FRANKLIN HEALTH AND SCIENCE ACADEMY (THE)', 'PS/IS 157 Benjamin Franklin Health and Science Academy (The)'],
  ["D'YOUVILLE UNIVERSITY", "D'Youville University"],
  ["O'NEILL HIGH SCHOOL", "O'Neill High School"],
  ['MCKINLEY-BRIGHTON SCHOOL', 'McKinley-Brighton School'],
  ['86TH ST PHARMACY LLC', '86th St Pharmacy LLC'],
  ['NYU LANGONE HOSPITALS', 'NYU Langone Hospitals'],
  ["CHILDREN'S AID COLLEGE PREP", "Children's Aid College Prep"],
  ['HIGH SCHOOL OF AMERICAN STUDIES AT LEHMAN COLLEGE', 'High School of American Studies at Lehman College'],
  ['249-253 1/2 MAIN ST, BINGHAMTON, NY 13905-3106', '249-253 1/2 Main St, Binghamton, NY 13905-3106'],
  ['4103 STATE ROUTE 28 PO BOX 474, BOICEVILLE, NY 12412', '4103 State Route 28 PO Box 474, Boiceville, NY 12412'],
  // it isn't all in capitals, so it stays
  ['Binghamton City Hall', 'Binghamton City Hall'],
])('writes %s as %s', (name, shown) => {
  expect(formatName(name)).toBe(shown)
})

test.each([
  ['36007012600', 'Area 126'], ['36007012701', 'Area 127.01'], ['36047000100', 'Area 1'], ['36081990100', 'Area 9901'],
])('the area %s is called %s', (id, name) => {
  expect(areaName({ id })).toBe(name)
})

test.each([
  ['54 MAIN ST, HARPURSVILLE, NY 13787', 'HARPURSVILLE'], ['12 Elm St, Suite 4, Port Dickinson, ny', 'Port Dickinson'],
  ['Highway 7', undefined], ['', undefined], [undefined, undefined],
])('the town of %j is %j', (address, town) => {
  expect(townOf(address)).toBe(town)
})

test('a point is near the town of the nearest place that has one', () => {
  const school = candidatesAnswer[SITES_KEY].find(({ address }) => address.includes('HARPURSVILLE'))
  const here = { ...school, address: '' }
  expect(nearTown(school.location, townsOf([here, ...candidatesAnswer[SITES_KEY]]))).toBe('Harpursville')
  expect(nearTown(school.location, townsOf([here]))).toBeUndefined()
})

test.each([
  [['Wed'], 'Wed'],
  [['Mon', 'Tue'], 'Mon, Tue'],
  [['Fri', 'Mon', 'Wed', 'Thu', 'Tue'], 'Mon to Fri'],
  [['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'], 'Mon to Sun'],
  [['Mon', 'Wed', 'Thu', 'Fri'], 'Mon, Wed, Thu, Fri'],
  [['Sat', 'Sun', 'Mon'], 'Mon, Sat, Sun'],
])('the days %j are written as %s', (days, shown) => {
  expect(formatDays(days)).toBe(shown)
})

test.each([
  ['00:00', '12:00 AM'], ['00:30', '12:30 AM'], ['09:00', '9:00 AM'], ['11:59', '11:59 AM'], ['12:00', '12:00 PM'],
  ['13:05', '1:05 PM'], ['17:00', '5:00 PM'], ['23:45', '11:45 PM'],
])('the time %s is written as %s', (time, shown) => {
  expect(formatTime(time)).toBe(shown)
})

test('hours are the days and both times, and without any a place is open at any time', () => {
  expect(formatHours({ days: ['Mon', 'Tue', 'Wed', 'Thu', 'Fri'], start: '09:00', end: '17:00' })).toBe('Mon to Fri, 9:00 AM–5:00 PM')
  expect(formatHours(null)).toBe(ANY_TIME)
})
