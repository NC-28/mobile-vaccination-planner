import axe from 'axe-core'

// jsdom has no colors, and a part alone has no landmarks
const RULES = { 'color-contrast': { enabled: false }, region: { enabled: false } }

// what axe finds wrong in this part of a page, one short line for each
export async function noProblems(container) {
  const { violations } = await axe.run(container, { rules: RULES })
  return violations.map(({ id, nodes }) => `${id}: ${nodes.map(({ html }) => html.slice(0, 120)).join(' ')}`)
}
