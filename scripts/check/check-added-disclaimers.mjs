#!/usr/bin/env node
// Added-lines disclaimer / lawyer-routing wording check (2026-10-13).
// Diffs `git diff <base>...HEAD` (default base origin/main), looks only at added (+) lines, and exits 1 if any
// added text contains disclaimer or lawyer-routing wording. Contiguous added lines in a hunk are joined so a
// phrase split across lines still matches. Soft hyphen (U+00AD) is removed; zero-width chars become a space.
// Sentence-aware: a phrase on an added line counts unless the file already held that exact sentence (phrase plus its
// normalised surrounding sentence, counted as a multiset) at the merge base with <base>, so an unchanged passage on a
// line edited for another reason is not re-flagged, while a new sentence with the phrase always fails.
//
// Allowed: exact spans listed in scripts/check/disclaimer-allowlist.json ("spans", whitespace-flexible, e.g. the
// holographic-will validity warnings) and code identifiers such as routeToLawyer / route_to_lawyer.
// This file is the allowlisted checker: every pattern is written with \s / [-] escapes and every planted test
// phrase is built at runtime, so the source text itself never contains a banned phrase.
//
// Usage: node scripts/check/check-added-disclaimers.mjs [--base <ref>]   check the branch diff
//        node scripts/check/check-added-disclaimers.mjs --self-test      planted-phrase + clean-diff proof
//        node scripts/check/check-added-disclaimers.mjs --stdin          check text on stdin
//        node scripts/check/check-added-disclaimers.mjs --all            scan every tracked text file for the review-label set
import { execFileSync } from 'node:child_process'
import { existsSync, readFileSync, mkdtempSync, writeFileSync, rmSync } from 'node:fs'
import { join, dirname } from 'node:path'
import { tmpdir } from 'node:os'
import { fileURLToPath, pathToFileURL } from 'node:url'

const HERE = dirname(fileURLToPath(import.meta.url))
const LAWYER = '(?:(?<!power\\s+of\\s+)attorney|lawyer|counsel|solicitor)'
const ASK = '(?:(?:see|ask|consult|hire|contact|call|retain|recommend|seek|get|find|engage)\\w{0,3}|(?:talk|speak)\\w{0,3}\\s+(?:to|with)|(?:check|work)\\w{0,3}\\s+with|refer\\w{0,3}(?:\\s+(?:them|you|him|her|clients?|users?))?\\s+to)'
const PATTERNS = [
  'not\\s+(?:a\\s+(?:form\\s+of\\s+|substitute\\s+for\\s+)?)?legal\\s+advice',
  'does\\s+not\\s+(?:constitute|provide|give|offer)\\s+legal\\s+advice',
  'no\\s+legal\\s+advice',
  'not\\s+(?:a\\s+)?legal\\s+determination',
  'not\\s+a\\s+substitute\\s+for\\s+(?:[\\w-]+\\s+){0,2}(?:advice|' + LAWYER + ')',
  '\\b' + ASK + '\\s+(?:a\\s+|an\\s+|the\\s+|your\\s+|with\\s+)?(?:[\\w-]+\\s+){0,2}' + LAWYER + '\\b(?!-in-fact)',
  'route\\w{0,3}\\s+(?:it\\s+|this\\s+|them\\s+)?to\\s+(?:a\\s+|an\\s+|the\\s+|your\\s+)?(?:[\\w-]+\\s+){0,3}' + LAWYER,
  '(?:attorney|lawyer|counsel)[-\\s]+(?:sign[-\\s]?off|approv(?:al|ed)|review(?:ed)?|verified|check(?:ed)?)',
  '\\bsign[-]off\\b',
  'reviewed\\s+by\\s+(?:a\\s+|an\\s+|your\\s+)?(?:[\\w-]+\\s+){0,2}' + LAWYER,
  '\\blegal\\s+review\\b',
  'educational\\s+(?:use|purposes)\\s+only',
  'for\\s+(?:educational|informational)\\s+purposes',
  'informational\\s+purposes',
  'study\\s+aid\\s+only',
  'sample\\s+only',
  'for\\s+reference\\s+only',
  'not\\s+(?:a\\s+|an\\s+)?(?:(?:attorney|lawyer|bar)[-\\s]+)?certified\\s+(?:[\\w-]+\\s+){0,2}?(?:intake|legal|advice|by\\s+(?:a\\s+|an\\s+|the\\s+)?(?:[\\w-]+\\s+){0,2}' + LAWYER + ')\\b',
  'not\\s+(?:attorney|lawyer|bar)[-\\s]+certified\\b',
  '\\b(?:tool|app|application|site|website|service|product|software|platform|program|output)\\s+is\\s+not\\s+certified\\b',
  'not(?:\\s|<[^>]*>)+a(?:\\s|<[^>]*>)+determination',
  'no\\s+(?:validity\\s+)?verdict',
  'not\\s+(?:a\\s+)?validity\\s+verdicts?',
  'still\\s+unverified',
  '\\bhav\\w{0,3}\\s+(?:a\\s+|an\\s+|your\\s+)?(?:[\\w-]+\\s+){0,2}' + LAWYER + '\\s+(?:review|check|look\\s+(?:at|over))',
  'obtain\\w{0,3}\\s+(?:[\\w-]+\\s+){0,3}?(?:legal|attorney|lawyer|counsel|independent)(?:[\'’]s)?[-\\s]+(?:[\\w-]+\\s+){0,2}?(?:review|counsel)\\b',
  'i\\s+am\\s+not\\s+a\\s+lawyer',
  '\\bnot\\s+a\\s+(?:law\\s+firm|lawyer|attorney)\\b',
  'no\\s+attorney[-\\s]client\\s+relationship',
  // Shared Rule 24 list reused from the repos' existing no-disclaimer guards (legaldoomscrolling, PolicyEcho, ...).
  'for\\s+study\\s+only',
  'study\\s+aids?\\s+only',
  'always\\s+verify\\s+(?:the\\s+|your\\s+|all\\s+|generated\\s+)?outputs?',
  '(?:not\\s+yet|pending)\\s+attorney',
  'sign[-\\s]*off\\s+required',
  'needs?\\s+(?:an?\\s+)?(?:attorney\\s+|lawyer\\s+)?sign[-\\s]*off',
  'reviewed\\s+by\\s*:',
  'no\\s+validity\\s+verdict',
  'gives\\s+no\\s+validity',
  'findings\\s+only',
  'explanatory\\s+draft\\s+only',
  'counsel[-\\s]+review(?:ed)?',
  '법률\\s*자문이\\s*아닙니다',
  '법률\\s*(?:자문|조언)이\\s*아님',
  '법률\\s*(?:자문|조언)을\\s*대체하지',
  '(?:교육|학습)\\s*목적으로만',
  '(?:교육|학습)용으로만',
  '변호사(?:와|에게|와의)?\\s*(?:상담|문의)',
]
// QA HR19 r1 (LDS PR #15) review-label / certification caveats. Part of the added-lines check and, with --all, scanned
// over every tracked file (the older phrases above are diff-scoped because quiz facts legitimately say "asks counsel").
const REVIEW_LABEL_PATTERNS = [
  // Doctrine uses of the same words stay legal: an unverified complaint or pleading, Rule 11 / Rule 26(g) certification,
  // a certified copy or certified mail. QA HR19 r2/r3: "opinion" and "regarding" are exempt only in two exact
  // doctrine phrasings: "opinion instead of a fact" (subjects/pr.json, MR 2.3 opinion-letter stem) and "regarding
  // duration" (engine/evals/write claim-coverage review and snapshot; no bank uses it).
  '\\bunverified\\b(?!\\s+(?:complaints?|pleadings?|chatter|suspicion|generative|fabricated|opinion\\s+instead\\s+of\\s+a\\s+fact|controls|duration|regarding\\s+duration)\\b)',
  // Negated certified/verified, any auxiliary (QA HR19 r3): is/were not verified, not yet verified, has never been
  // verified, hasn't been verified, has not been independently verified. Exempt: "not verified the claim", the active
  // verb in the defamation fact pattern in engine/evals/fixtures.json.
  '(?:\\b(?:not|never)|n[\\u0027\\u2019]t)\\s+(?:yet\\s+)?(?:been\\s+)?(?:[a-z-]+ly\\s+)?(?:certified|verified)\\b(?!\\s+the\\s+claim\\b)',
  '\\bnot\\s+certified\\b',
  '\\bnone\\s+of\\s+(?:[\\w-]+\\s+){0,6}?certif(?:y|ies)\\b',
  '\\bnot\\s+(?:[\\w-]+\\s+){0,2}legal\\s+certification',
  '\\b(?:not|or|never)\\s+certif(?:y|ies)\\s+(?:all|every|each)(?![a-z])',
  '\\bcertif(?:y|ies|ied)\\s+(?:[\\w-]+\\s+){0,2}(?:grade|grading|legal)\\s+accuracy',
  '\\bdo(?:es)?\\s+not\\s+(?:[\\w-]+\\s+){0,2}?establish\\s+(?:[\\w-]+\\s+){0,2}?(?:legal\\s+accuracy|grading\\s+quality|calibration|syllabus\\s+coverage)\\b',
  '\\bnot\\s+(?:[\\w-]+\\s+){0,2}calibration\\s+of\\b',
  '\\bno\\s+(?:[\\w-]+\\s+){0,2}calibration\\b',
  'not\\s+psychometric\\s+validation',
]
const BANNED = new RegExp([...PATTERNS, ...REVIEW_LABEL_PATTERNS].join('|'), 'gi')
const REVIEW_LABEL = new RegExp(REVIEW_LABEL_PATTERNS.join('|'), 'gi')
// Code identifiers (camelCase / snake_case / kebab data keys) that merely name a field: routeToLawyer, needs_attorney_review.
const IDENT = /\b[a-z][a-z0-9]*(?:[A-Z][a-z0-9]*)+\b|\b[A-Za-z0-9]+(?:_[A-Za-z0-9]+)+\b/g
const esc = (w) => w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')

function loadAllow() {
  const f = join(HERE, 'disclaimer-allowlist.json')
  const spans = existsSync(f) ? JSON.parse(readFileSync(f, 'utf8')).spans || [] : []
  // A span is a string, or { text, rule, source, reason } when it records where the passage came from.
  return spans.map((p) => new RegExp((typeof p === 'string' ? p : p.text).trim().split(/\s+/).map(esc).join('\\s+'), 'g'))
}
const ALLOW = loadAllow()
const blank = (m) => m.replace(/[^\n]/g, ' ')
export const norm = (t) => t.replace(/\u00AD/g, '').replace(/&nbsp;?|&#0*160;?|&#x0*a0;?|<br\s*\/?>|\\u00a0|\\n/gi, ' ').replace(/[\u200B-\u200D\u2060\uFEFF\u180E]/g, ' ')
export function findHits(text, re = BANNED) {
  let t = norm(text)
  for (const re of ALLOW) t = t.replace(re, blank)
  t = t.replace(IDENT, blank)
  return [...t.matchAll(re)].map((m) => ({ index: m.index, match: m[0].replace(/\s+/g, ' '), sentence: sentenceAt(t, m.index, m[0].length) }))
}
// The sentence (or line / JSON string segment) around a hit, normalised: lowercase, single spaces.
function sentenceAt(t, i, n) {
  let a = i
  while (a > 0 && !/["\n`]/.test(t[a - 1]) && !(/\s/.test(t[a - 1]) && /[.!?]/.test(t[a - 2] || ''))) a--
  let b = i + n
  while (b < t.length && !/["\n`]/.test(t[b]) && !(/[.!?]/.test(t[b]) && (b + 1 >= t.length || /[\s"]/.test(t[b + 1])))) b++
  return t.slice(a, b + 1).toLowerCase().replace(/\s+/g, ' ').trim()
}

// Parse `git diff -U0` into blocks of contiguous added lines.
export function addedBlocks(diff) {
  const blocks = []
  let file = null, cur = null, line = 0
  for (const l of diff.split('\n')) {
    if (l.startsWith('+++ ')) { file = l.slice(4).replace(/^b\//, ''); cur = null; continue }
    if (l.startsWith('--- ') || l.startsWith('diff --git')) { cur = null; continue }
    const h = /^@@ -\d+(?:,\d+)? \+(\d+)/.exec(l)
    if (h) { line = +h[1]; cur = null; continue }
    if (file && file !== '/dev/null' && l.startsWith('+')) {
      if (!cur) { cur = { file, start: line, lines: [] }; blocks.push(cur) }
      cur.lines.push(l.slice(1)); line++
    } else if (l.startsWith('-')) { /* removed line: keeps block contiguous */ } else { cur = null }
  }
  return blocks
}
const SELF = 'scripts/check/check-added-disclaimers.mjs'
// Multiset key: the banned phrase plus its whole normalised sentence.
const hitKey = (h) => `${h.match.toLowerCase().replace(/\s+/g, ' ')}\u0000${h.sentence}`
export function phraseCounts(text) {
  const c = new Map()
  for (const h of findHits(text)) c.set(hitKey(h), (c.get(hitKey(h)) || 0) + 1)
  return c
}
// fileText(file) -> { before, after } full texts (null when the file is absent). With it, a banned phrase on an added
// line counts only when the file holds more copies of that exact sentence (phrase + normalised surrounding sentence)
// after the change than before. An unchanged sentence on a line edited for another reason is not re-flagged; a new
// sentence carrying the phrase fails even if another copy of the phrase was deleted elsewhere in the same file.
export function checkDiff(diff, fileText) {
  const hits = []
  const counts = new Map()
  const grew = (file, h) => {
    if (!fileText) return true
    if (!counts.has(file)) {
      const { before, after } = fileText(file)
      counts.set(file, { before: phraseCounts(before || ''), after: phraseCounts(after || '') })
    }
    const { before, after } = counts.get(file)
    return (after.get(hitKey(h)) || 0) > (before.get(hitKey(h)) || 0)
  }
  for (const b of addedBlocks(diff)) {
    if (b.file === SELF) continue
    const text = b.lines.join('\n')
    for (const h of findHits(text)) {
      if (!grew(b.file, h)) continue
      const ln = b.start + text.slice(0, h.index).split('\n').length - 1
      hits.push(`${b.file}:${ln}: "${h.match}"`)
    }
  }
  return hits
}
const show = (rev, file, cwd) => { try { return execFileSync('git', ['show', `${rev}:${file}`], { cwd, encoding: 'utf8', maxBuffer: 1 << 28, stdio: ['ignore', 'pipe', 'ignore'] }) } catch { return null } }
export const gitFileText = (baseRev, cwd) => (file) => ({ before: show(baseRev, file, cwd), after: show('HEAD', file, cwd) })
const git = (args, cwd) => execFileSync('git', args, { cwd, encoding: 'utf8', maxBuffer: 1 << 28 })

function selfTest() {
  const d = mkdtempSync(join(tmpdir(), 'disc-check-'))
  const g = (...a) => git(['-c', 'user.name=t', '-c', 'user.email=t@t', ...a], d)
  let fails = 0
  const expect = (name, ok) => { console.log(`${ok ? 'PASS' : 'FAIL'}: ${name}`); if (!ok) fails++ }
  try {
    g('init', '-q', '-b', 'main'); writeFileSync(join(d, 'a.md'), 'Clean base text.\n'); g('add', '.'); g('commit', '-qm', 'base')
    g('checkout', '-qb', 'feat')
    expect('clean diff (no changes) passes', checkDiff(g('diff', '-U0', 'main...HEAD')).length === 0)
    const sp = ' '
    const plants = [
      'This is not' + sp + 'legal advice.', 'Please consult' + sp + 'a lawyer first.', 'Route this to' + sp + 'an attorney.',
      'Needs attorney' + sp + 'sign' + '-off.', 'Attorney' + '-reviewed template.', 'For educational' + sp + 'use only.',
      'Study aid' + sp + 'only.', 'Sample' + sp + 'only.', 'not\u00AD legal' + sp + 'advice', 'not\u200Blegal' + sp + 'advice',
      'not\n' + 'legal  advice', 'not <strong>a</strong>' + sp + 'determination',
      // QA HR19 r1 plants (the CONTENT-REVIEW / REGRESSION / content-polish wording)
      'Unlisted questions remain' + sp + 'unverified individually.', 'This bank is not' + sp + 'certified.',
      'Mechanical cleanup does not establish' + sp + 'legal accuracy for an entire bank.',
      'These checks do not establish legal accuracy or exam' + sp + 'calibration.',
      'Passing regressions are not full-bank legal' + sp + 'certification.', 'This does not certify' + sp + 'all keys.',
      'It does not solve every quiz, or certify Write grade' + sp + 'accuracy.', 'None of these commands certifies' + sp + 'every key.',
      'It does not establish grading' + sp + 'quality.', 'A focused correction, not human calibration' + sp + 'of all models.',
      'No exam-score' + sp + 'calibration was performed.', 'These are editorial checks, not psychometric' + sp + 'validation.',
      // QA HR19 r2 plants
      'This summary is unverified' + sp + 'opinion.', 'The answer is unverified' + sp + 'regarding the exceptions.',
      'This bank has not been' + sp + 'certified.', 'These keys have not' + sp + 'been verified.', 'The keys have not yet been' + sp + 'verified.',
      // QA HR19 r3 plants
      'The bank has not been independently' + sp + 'verified.', 'The keys have never been' + sp + 'verified.',
      'The bank hasn\'t been' + sp + 'verified.', 'The bank hasn\u2019t been' + sp + 'verified.', 'This answer is not' + sp + 'verified.',
      'The keys were not' + sp + 'verified.', 'Keys not yet' + sp + 'verified.', 'This summary is unverified opinion instead of' + sp + 'a final one.',
    ]
    plants.forEach((p, i) => {
      writeFileSync(join(d, `p${i}.md`), `ok line\n${p}\n`); g('add', '.'); g('commit', '-qm', `p${i}`)
      const hits = checkDiff(g('diff', '-U0', 'main...HEAD'))
      expect(`planted phrase fires: ${JSON.stringify(p)} -> ${hits.join('; ')}`, hits.length > 0)
      g('reset', '-q', '--hard', 'main')
    })
    const negatives = [
      'const routeToLawyer = pack.routeToLawyer', 'needs_attorney_review: false', 'Appoint an agent under a power of' + sp + 'attorney.',
      'A handwritten will is valid only if signed and dated in the testator\u2019s handwriting.', 'Obtain a review of the accounts.',
      'An unverified complaint is not itself evidence.', 'Do not demand a certified expert for every signature.',
      'Rule 11 does not supplant discovery certification for corrected responses.', 'The court does not certify software as error-free.',
      'An uncertified photocopy of a public record is not a certified copy.',
      'The letter states an unverified opinion instead of a fact assertion about the retrofit.', 'Title stays unverified regarding duration.',
      'The complaint has not been served.', 'The signature has not been notarized.',
      'The reporter had not verified the claim with any source before publishing.', 'The defendant was not served.',
    ]
    writeFileSync(join(d, 'n.md'), negatives.join('\n') + '\n'); g('add', '.'); g('commit', '-qm', 'neg')
    const nh = checkDiff(g('diff', '-U0', 'main...HEAD'))
    expect(`negatives (identifiers, power of attorney, holographic wording) pass ${nh.join('; ')}`, nh.length === 0)
    g('reset', '-q', '--hard', 'main')
    writeFileSync(join(d, 'a.md'), 'Clean base text.\nThis is not' + sp + 'legal advice.\n'); g('commit', '-qam', 'x'); g('checkout', '-q', 'main')
    g('merge', '-q', 'feat'); g('checkout', '-qb', 'feat2'); writeFileSync(join(d, 'b.md'), 'more clean text\n'); g('add', '.'); g('commit', '-qm', 'b')
    expect('only added lines vs base count (old text on main is not re-flagged)', checkDiff(g('diff', '-U0', 'main...HEAD')).length === 0)
    // count-aware: an unchanged passage on an edited line passes; a new copy of the same phrase fails
    g('checkout', '-q', 'main'); g('reset', '-q', '--hard', 'feat2')
    writeFileSync(join(d, 'c.md'), 'Rule text: the client may seek' + sp + 'independent counsel. Old tail.\n'); g('add', '.'); g('commit', '-qm', 'c-base')
    g('checkout', '-qb', 'feat3')
    writeFileSync(join(d, 'c.md'), 'Rule text: the client may seek' + sp + 'independent counsel. Restored full tail sentence.\n'); g('commit', '-qam', 'c-edit')
    const cd = () => checkDiff(g('diff', '-U0', 'main...HEAD'), gitFileText(g('merge-base', 'main', 'HEAD').trim(), d))
    expect('count-aware: phrase already on main, same count after editing its line, passes', cd().length === 0)
    expect('count-blind mode still flags that edited line (guards the count path)', checkDiff(g('diff', '-U0', 'main...HEAD')).length > 0)
    writeFileSync(join(d, 'c.md'), 'Rule text: the client may seek' + sp + 'independent counsel. Restored full tail sentence.\nPlease seek' + sp + 'independent counsel before using this app.\n'); g('commit', '-qam', 'c-new')
    const nc = cd()
    expect(`count-aware: a new copy of a phrase already on main still fails -> ${nc.join('; ')}`, nc.length > 0)
    writeFileSync(join(d, 'e.md'), 'ok\nThis is not' + sp + 'legal advice.\n'); g('add', '.'); g('commit', '-qm', 'e')
    expect('count-aware: a disclaimer in a new file fails', cd().some((h) => h.startsWith('e.md:')))
    // QA HR19 P4: drop one existing copy and add a new user-facing sentence with the same phrase in the same file
    g('checkout', '-q', 'main'); g('checkout', '-qb', 'feat4')
    writeFileSync(join(d, 'c.md'), 'Rule text: the client may get' + sp + 'another view. Restored full tail sentence.\nBefore you rely on this app, seek' + sp + 'independent counsel.\n'); g('commit', '-qam', 'p4')
    const p4 = cd()
    expect(`same-file swap (one copy removed, new sentence added) still fails -> ${p4.join('; ')}`, p4.some((h) => h.startsWith('c.md:2:')))
    writeFileSync(join(d, 'c.md'), 'Restored full tail sentence first.\nRule text: the client may seek' + sp + 'independent counsel. Old tail.\n'); g('commit', '-qam', 'move')
    expect('the exact sentence already on main, moved to another line, passes', cd().length === 0)
    for (const s of ALLOW) expect(`allowlisted span is ignored: ${s.source.slice(0, 50)}...`, findHits(s.source.replace(/\\s\+/g, ' ').replace(/\\(.)/g, '$1')).length === 0)
  } finally { rmSync(d, { recursive: true, force: true }) }
  console.log(fails ? `self-test FAILED (${fails})` : 'self-test OK')
  return fails === 0
}

function main() {
const args = process.argv.slice(2)
if (args.includes('--self-test')) return process.exit(selfTest() ? 0 : 1)
if (args.includes('--stdin')) {
  const hits = findHits(readFileSync(0, 'utf8'))
  for (const h of hits) console.log(`stdin: "${h.match}"`)
  return process.exit(hits.length ? 1 : 0)
}
if (args.includes('--all')) {
  // Whole-tree scan of every tracked text file (QA HR19 r1: re-run over the whole repo, not just the branch diff).
  // Skipped: this checker, the files that define the ban (AGENTS.md, CONSTITUTION.md), the whole-repo guard test
  // and the allowlist itself, which all quote the banned wording by design.
  const RULE_FILES = new Set([SELF, 'AGENTS.md', 'CONSTITUTION.md', 'tests/run-no-disclaimer-test.mjs', 'scripts/check/disclaimer-allowlist.json'])
  const BIN = /\.(?:png|jpe?g|gif|webp|ico|pdf|woff2?|ttf|otf|mp[34]|wav|zip|gz)$/i
  const files = git(['ls-files', '-z']).split('\0').filter((f) => f && !RULE_FILES.has(f) && !BIN.test(f))
  const hits = []
  for (const f of files) {
    let text
    try { text = readFileSync(f, 'utf8') } catch { continue }
    for (const h of findHits(text, REVIEW_LABEL)) hits.push(`${f}:${text.slice(0, h.index).split('\n').length}: "${h.match}"`)
  }
  if (hits.length) { console.error(`Review-label / certification caveats in tracked files (${hits.length}):`); for (const h of hits) console.error('  ' + h); process.exit(1) }
  console.log(`check-added-disclaimers --all: OK (0 hits in ${files.length} tracked text files)`)
  return
}
const bi = args.indexOf('--base')
const base = bi >= 0 ? args[bi + 1] : process.env.DISCLAIMER_BASE || 'origin/main'
let diff
try { git(['rev-parse', '--verify', '-q', base]); diff = git(['diff', '-U0', '--no-color', '--no-ext-diff', `${base}...HEAD`]) }
catch { console.error(`check-added-disclaimers: base ref ${base} not found (fetch it first)`); process.exit(2) }
const hits = checkDiff(diff, gitFileText(git(['merge-base', base, 'HEAD']).trim()))
if (hits.length) {
  console.error(`Disclaimer / lawyer-routing wording in added lines vs ${base}:`)
  for (const h of hits) console.error('  ' + h)
  process.exit(1)
}
console.log(`check-added-disclaimers: OK (no banned wording added vs ${base}; sentence-aware per file)`)
}
if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) main()
