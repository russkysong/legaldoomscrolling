#!/usr/bin/env node
// Count quiz questions and answer keys per catalog subject (QA HR19 r1: cite a script for the bank size in
// docs/CONTENT-REVIEW.md instead of a hand-typed number).
// A "question key" is a multiple-choice quiz entry with an integer `correct` index into its options.
// Written subjects (quizType "written") are counted separately: their entries carry model answers, not keys.
// Also prints the length-cue screen used in docs/quiz-reviews/2026-10-25-content-polish.md.
// Usage: node scripts/check/count-question-keys.mjs [--json]
import { readFileSync } from 'node:fs'
import { join, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = join(dirname(fileURLToPath(import.meta.url)), "..", "..")
const load = (rel) => JSON.parse(readFileSync(join(root, 'public', rel), 'utf8'))
const rows = []
for (const s of load('subjects.json').subjects) {
  const quiz = load(s.file).quiz || []
  const written = s.quizType === 'written'
  // Length cue: keyed option strictly longer than every other option, and keyed option >= 50 chars longer than the next.
  let longest = 0, tell50 = 0
  for (const q of written ? [] : quiz) {
    if (!Number.isInteger(q.correct)) continue
    const len = (q.options || []).map((o) => (typeof o === 'string' ? o.length : 0))
    const next = Math.max(0, ...len.filter((_, i) => i !== q.correct))
    if (len[q.correct] > next) longest++
    if (len[q.correct] - next >= 50) tell50++
  }
  const keyed = quiz.filter((q) => Number.isInteger(q.correct) && Array.isArray(q.options) && q.correct >= 0 && q.correct < q.options.length).length
  rows.push({ subject: s.id, file: s.file, quizType: s.quizType || 'mc', entries: quiz.length, keys: written ? 0 : keyed, longest, tell50 })
}
const totals = { entries: rows.reduce((a, r) => a + r.entries, 0), keys: rows.reduce((a, r) => a + r.keys, 0), mcEntries: rows.filter((r) => r.quizType !== 'written').reduce((a, r) => a + r.entries, 0) }
if (process.argv.includes('--json')) console.log(JSON.stringify({ rows, totals }, null, 2))
else {
  for (const r of rows) console.log(`${r.subject.padEnd(8)} ${r.quizType.padEnd(7)} entries ${String(r.entries).padStart(5)}  keys ${String(r.keys).padStart(5)}  keyed-longest ${String(r.longest).padStart(4)}  +50-char tells ${r.tell50}`)
  console.log(`total    entries ${totals.entries}  multiple-choice entries ${totals.mcEntries}  question keys ${totals.keys}`)
}
