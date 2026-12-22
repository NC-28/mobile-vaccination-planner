// tracker.mjs: the boxes of item 16, taken from the phase files, so that none is missing.
// node tracker.mjs <the folder of the phases>
import { readdirSync, readFileSync } from 'node:fs'
import { join } from 'node:path'

const folder = process.argv[2]
const count = { phases: 0, rounds: 0, tasks: 0, checks: 0 }
const box = (text, deep = '  ') => console.log(`${deep}- [ ] ${text}`)
for (const file of readdirSync(folder).filter((name) => name.endsWith('.md')).sort()) {
  for (const line of readFileSync(join(folder, file), 'utf8').split(/\r?\n/)) {
    const phase = line.match(/^# (Phase \d+: .+?)\s*$/)
    const round = line.match(/^- \*\*(Round \d+: .+?)\.?\*\*/)
    const task = line.match(/^- \*\*(T\d+\.\d+ .+?)\.?\*\*/)
    const check = line.match(/^\| (C\d+\.\d+) \| ([^|]+?) \|/)
    if (phase) { count.phases += 1; box(phase[1], '') }
    if (round) { count.rounds += 1; box(round[1]) }
    if (task) { count.tasks += 1; box(task[1]) }
    if (check) { count.checks += 1; box(`${check[1]} ${check[2]}`) }
  }
}
console.error(JSON.stringify(count))
