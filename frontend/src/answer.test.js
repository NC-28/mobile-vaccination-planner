import { expect, test } from 'vitest'
import { answer, planAnswer } from './answer.js'

// a no-break space keeps a number and its unit together, and St. and its name
const plain = ({ title, text }) => [title, text].map((part) => part.replaceAll('\u00a0', ' '))

test.each([
  ['some', { county: 'Broome', people: 45007, total: 198683, radius: 5 },
    '45,007 people in Broome County have no vaccination site within 5 km', "That's 22.65% of the 198,683 people who live there."],
  ['one person', { county: 'Kings', people: 1, total: 2736074, radius: 2.5 },
    '1 person in Kings County has no vaccination site within 2.5 km', "That's less than 0.01% of the 2,736,074 people who live there."],
  ['nearly all', { county: 'Kings', people: 2736073, total: 2736074, radius: 5 },
    '2,736,073 people in Kings County have no vaccination site within 5 km', "That's more than 99.99% of the 2,736,074 people who live there."],
  ['nobody', { county: 'Queens', people: 0, total: 2405464, radius: 5 },
    'Everyone in Queens County has a vaccination site within 5 km',
    "A clinic here wouldn't give more people access. Try a smaller radius or another county."],
  ['all', { county: 'Hamilton', people: 5107, total: 5107, radius: 1000 },
    'Nobody in Hamilton County has a vaccination site within 1,000 km', 'All 5,107 people who live there are farther away than that.'],
])('says it if %s have no access', (_, numbers, title, text) => {
  expect(plain(answer(numbers))).toEqual([title, text])
})

test.each([
  ['many', 32422, '32,422 more people in St. Lawrence County get a vaccination site within 5 km', 'St. Lawrence County, within 5 km'],
  ['one person', 1, '1 more person in St. Lawrence County gets a vaccination site within 5 km', 'St. Lawrence County, within 5 km'],
  ['nobody', 0, 'This plan gives nobody new a vaccination site within 5 km', 'St. Lawrence County, within 5 km'],
])('says it if a plan helps %s', (_, people, title, text) => {
  expect(plain(planAnswer({ county: 'St. Lawrence', people, radius: 5 }))).toEqual([title, text])
})

test('a title breaks neither after St. nor before km', () => {
  const { title } = answer({ county: 'St. Lawrence', people: 55289, total: 108505, radius: 5 })
  expect(title).toContain('St.\u00a0Lawrence')
  expect(title).toContain('5\u00a0km')
})
