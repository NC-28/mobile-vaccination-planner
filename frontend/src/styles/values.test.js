import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { expect, test } from 'vitest'

const css = readFileSync(join(import.meta.dirname, 'values.css'), 'utf8')
const COLORS = Object.fromEntries([...css.matchAll(/--([\w-]+): #([0-9a-f]{6});/g)].map(([, name, hex]) => [name, hex]))

// from wcag 2.2: the light of a color, and the contrast of two
function light(hex) {
  const [r, g, b] = [0, 2, 4].map((at) => parseInt(hex.slice(at, at + 2), 16) / 255)
    .map((part) => (part <= 0.04045 ? part / 12.92 : ((part + 0.055) / 1.055) ** 2.4))
  return 0.2126 * r + 0.7152 * g + 0.0722 * b
}

function contrast(one, other) {
  const [high, low] = [COLORS[one], COLORS[other]].map(light).sort((a, b) => b - a)
  return (high + 0.05) / (low + 0.05)
}

const TEXT = 4.5
const SHAPE = 3
const PAIRS = [
  ['ink', 'paper', TEXT], ['ink', 'mark', TEXT], ['ink', 'tint', TEXT], ['ink', 'land', TEXT],
  ['ink-soft', 'paper', TEXT], ['ink-soft', 'tint', TEXT], ['ink-soft', 'mark', TEXT],
  ['error', 'paper', TEXT], ['error', 'mark', TEXT],
  ['none', 'land', SHAPE], ['served', 'land', SHAPE], ['gains', 'land', SHAPE],
  ['none', 'paper', SHAPE], ['served', 'paper', SHAPE], ['gains', 'paper', SHAPE],
  ['road', 'paper', SHAPE], ['clinic', 'paper', SHAPE],
].map(([one, other, least]) => [one, other, contrast(one, other).toFixed(2), least])

// the border of a box is ink-soft on paper, the ring ink around mark, so both are above
test.each(PAIRS)('%s on %s has a contrast of %s, and needs %s', (_, __, found, least) => {
  expect(Number(found)).toBeGreaterThanOrEqual(least)
})
