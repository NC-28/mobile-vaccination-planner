import { formatCount, formatPercent, formatRadius } from './format.js'

// "St. Lawrence" stays in one line
export function countyName(name) {
  return `${name.replace('St. ', 'St.\u00a0')} County`
}

function formatShare(part, total) {
  const percent = Number((100 * part / total).toFixed(2))
  // never nothing or all, if it's only close to it
  return percent === 0 ? `less than ${formatPercent(0.01)}`
    : percent === 100 ? `more than ${formatPercent(99.99)}` : formatPercent(percent)
}

// what the map says today: how many of a county's total have no vaccination site within the radius
export function answer({ county, people, total, radius }) {
  const where = countyName(county)
  const within = `within ${formatRadius(radius)}`
  if (people === 0) {
    return {
      title: `Everyone in ${where} has a vaccination site ${within}`,
      text: "A clinic here wouldn't give more people access. Try a smaller radius or another county.",
    }
  }
  if (people === total) {
    return {
      title: `Nobody in ${where} has a vaccination site ${within}`,
      text: `All ${formatCount(total)} people who live there are farther away than that.`,
    }
  }
  return {
    title: people === 1 ? `1 person in ${where} has no vaccination site ${within}`
      : `${formatCount(people)} people in ${where} have no vaccination site ${within}`,
    text: `That's ${formatShare(people, total)} of the ${formatCount(total)} people who live there.`,
  }
}

// what it says with a plan: how many more get one
export function planAnswer({ county, people, radius }) {
  const where = countyName(county)
  const within = `within ${formatRadius(radius)}`
  if (people === 0) {
    return { title: `This plan gives nobody new a vaccination site ${within}`, text: `${where}, ${within}` }
  }
  return {
    title: people === 1 ? `1 more person in ${where} gets a vaccination site ${within}`
      : `${formatCount(people)} more people in ${where} get a vaccination site ${within}`,
    text: `${where}, ${within}`,
  }
}
