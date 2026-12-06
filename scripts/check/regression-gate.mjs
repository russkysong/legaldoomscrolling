/**
 * LDS regression gate
 */
import { spawnSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'

const root = fileURLToPath(new URL('../..', import.meta.url))
let pass = 0, fail = 0

function run(name, args) {
  console.log('')
  console.log(`==> ${name}`)
  const r = spawnSync('npm', args, { cwd: root, stdio: 'inherit' })
  if (r.status === 0) {
    console.log(`PASS ${name}`)
    pass++
  } else {
    console.log(`FAIL ${name}`)
    fail++
  }
}

console.log(`Legaldoomscrolling regression gate (root=${root})`)
run('npm test', ['test'])
run('lint:bundles', ['run', 'lint:bundles'])
console.log('')
console.log(`==== LDS gate: ${pass} passed, ${fail} failed ====`)
process.exit(fail === 0 ? 0 : 1)
