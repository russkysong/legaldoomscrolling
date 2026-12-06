#!/usr/bin/env node
// Count feed posts, rules and rules with Recall answer text per catalog subject (QA HR19 r2, LDS PR #15: cite a
// script for the post and rule totals in docs/quiz-reviews/2026-10-25-content-polish.md instead of hand-typed numbers).
// Recall text is computed by the app's own code: the span of app.js from `const RECALL_SKIP_HEADING` up to
// `function blackletterFor` (indexBlackletter and its helpers) is evaluated per subject, so this count cannot drift
// from what the Recall view shows.
// Usage: node scripts/check/count-feed-posts.mjs [--json]
import { readFileSync } from 'node:fs'
import { join, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'
import vm from 'node:vm'

const root = join(dirname(fileURLToPath(import.meta.url)), "..", "..")
const load = (rel) => JSON.parse(readFileSync(join(root, 'public', rel), 'utf8'))
const app = readFileSync(join(root, 'public', 'app.js'), 'utf8')
const start = app.indexOf('const RECALL_SKIP_HEADING')
const end = app.indexOf('function blackletterFor')
if (start < 0 || end < start) { console.error('count-feed-posts: Recall code span not found in app.js'); process.exit(2) }
const recallCode = app.slice(start, end) + '\nglobalThis.__run = () => { indexBlackletter(); return byRuleBlackletter; };'

const rows = []
for (const s of load('subjects.json').subjects) {
  const db = load(s.file)
  // Same filtering as loadSubject() in app.js.
  for (const k of ['rules', 'posts']) db[k] = (db[k] || []).filter(Boolean)
  const ctx = vm.createContext({ DB: db, byRuleBlackletter: {} })
  vm.runInContext(recallCode, ctx)
  const index = ctx.__run()
  const withRecall = db.rules.filter((r) => r && index[r.id] && String(index[r.id].text || '').trim()).length
  rows.push({ subject: s.id, file: s.file, posts: db.posts.length, rules: db.rules.length, rulesWithRecall: withRecall })
}
const sum = (k) => rows.reduce((a, r) => a + r[k], 0)
const totals = { subjects: rows.length, banksWithPosts: rows.filter((r) => r.posts > 0).length, posts: sum('posts'), rules: sum('rules'), rulesWithRecall: sum('rulesWithRecall') }
if (process.argv.includes('--json')) { console.log(JSON.stringify({ rows, totals }, null, 2)); process.exit(0) }
for (const r of rows) console.log(`${r.subject.padEnd(10)} posts ${String(r.posts).padStart(5)}  rules ${String(r.rules).padStart(4)}  rules with Recall text ${String(r.rulesWithRecall).padStart(4)}`)
console.log(`TOTAL      posts ${totals.posts} across ${totals.banksWithPosts} subject banks; rules ${totals.rules}; rules with Recall text ${totals.rulesWithRecall}`)
