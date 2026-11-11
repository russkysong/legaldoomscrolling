# Civil Procedure Unit 4 Standalone Export Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Generate and verify one offline HTML export containing only the Legaldoomscrolling Civil Procedure Unit 4 feed and quiz.

**Architecture:** A dependency-free Node generator reads `subjects/civpro.json`, selects an explicit 17-rule allowlist, embeds referenced image files as data URIs, and writes a custom single-document app. A focused Node/Playwright test verifies the serialized boundary and the two interactive views.

**Tech Stack:** Node.js ESM, vanilla HTML/CSS/JavaScript, JSON, Playwright.

## Global Constraints

- Output exactly `exports/civpro-unit-4-outline.html` with title `Civil Procedure — Unit 4 Outline`.
- Include only Chapters 13–16 and the 17 current `unit: 4` rules.
- Include Feed and Quiz only; omit Shorts, Save, Progress, account switching, review queues, and persistence.
- Inline all CSS, JavaScript, JSON, and retained images; make no runtime network request.
- Omit video payloads and video controls.
- Preserve source JSON; generation must not edit `subjects/civpro.json`.
- Preserve unrelated user changes in `subjects/pr.json` and existing untracked plan files.

---

### Task 1: Define the failing export contract

**Files:**
- Create: `tests/run-unit4-export-test.mjs`
- Test: `exports/civpro-unit-4-outline.html`

**Interfaces:**
- Consumes: `subjects/civpro.json` and the generated HTML path.
- Produces: a command that exits nonzero for a missing, externally dependent, out-of-boundary, or noninteractive export.

- [ ] **Step 1: Write the failing structural test**

Create a Node ESM test that:

```js
const expectedRuleIds = [
  "cp-join-claims", "cp-join-parties", "cp-required-parties",
  "cp-supp-limits", "cp-pleading-8", "cp-plausibility",
  "cp-rule9-fraud", "cp-rule12-defenses", "cp-amend-course",
  "cp-relation-back", "cp-counterclaims", "cp-crossclaims",
  "cp-impleader", "cp-intervention", "cp-interpleader",
  "cp-alt-pleading", "cp-amend-conform"
];
```

It must read the output, parse `<script id="unit4-data" type="application/json">`, assert exactly those rule IDs, assert the source Unit 4 quiz count, reject external `<script src>`, `<link rel="stylesheet">`, `http(s)` runtime resource attributes and video tags, and assert that Feed/Quiz controls plus all four chapter labels exist.

- [ ] **Step 2: Add a Playwright smoke path**

Launch Chromium against the output `file://` URL, collect console/page errors, click Chapter 15, confirm filtered feed content, open Quiz, choose an option, confirm feedback and explanation, click Next question, and assert the question changes.

- [ ] **Step 3: Run the test to verify it fails**

Run: `node tests/run-unit4-export-test.mjs`

Expected: nonzero exit because `exports/civpro-unit-4-outline.html` does not yet exist.

### Task 2: Generate the self-contained export

**Files:**
- Create: `scripts/build-civpro-unit4-export.mjs`
- Create: `exports/civpro-unit-4-outline.html` (generated)
- Test: `tests/run-unit4-export-test.mjs`

**Interfaces:**
- Consumes: `subjects/civpro.json`, image paths under `media/civpro/`, and the explicit `CHAPTERS` rule map.
- Produces: `buildExport(): string` and writes the returned document to the exact output path.

- [ ] **Step 1: Implement exact data extraction**

Define an ordered chapter map:

```js
const CHAPTERS = [
  { id: 13, title: "Joinder", topics: ["joinder"] },
  { id: 14, title: "Supplemental Jurisdiction", topics: ["supplemental"] },
  { id: 15, title: "Pleadings", topics: ["pleading"] },
  { id: 16, title: "Amending Pleadings", topics: ["amending"] }
];
```

Use the explicit 17-rule allowlist from Task 1 as the authority. Fail generation if the set of current `unit: 4` rules differs from that allowlist. Select posts and quiz questions by retained `ruleId`, collect referenced personas, clone the selected records, and attach `chapter` to each rule.

- [ ] **Step 2: Embed image media**

For each retained post, recursively replace existing image `src` paths with `data:<mime>;base64,...`. Remove video `src`, `poster`, and video-specific media objects rather than embedding MP4 data. Fail with a clear path if a referenced retained image does not exist.

- [ ] **Step 3: Build the document shell and styles**

Write one semantic page with:

```html
<header class="masthead">…Civil Procedure — Unit 4 Outline…</header>
<nav class="view-tabs" aria-label="Views">Feed / Quiz</nav>
<nav class="chapter-filter" aria-label="Chapters">All / Chapter 13–16</nav>
<main><section id="feed-view">…</section><section id="quiz-view" hidden>…</section></main>
<script id="unit4-data" type="application/json">…</script>
<script>…inline app…</script>
```

Use inline responsive CSS matching the existing social-feed visual hierarchy. Include visible focus styles, mobile collapse, a desktop chapter outline, and a reduced-motion override.

- [ ] **Step 4: Implement the feed renderer**

Implement `renderFeed()` to filter by active chapter, keep source order, render author identity/rule citation/body/cards/comments, embed retained images, and expose accessible expand/collapse buttons for long bodies, card groups, and comments. Do not render save, got-it, progress, review, account, or video controls.

- [ ] **Step 5: Implement the quiz renderer**

Implement `buildQuizDeck()`, `renderQuestion()`, `answerQuestion(index)`, and `nextQuestion()` using only the active chapter pool. Shuffle in memory, avoid immediate repetition, disable answers after selection, show correct/incorrect states plus explanation and distractor note, and reset the deck when the chapter changes. Use no storage APIs.

- [ ] **Step 6: Generate the HTML**

Run: `node scripts/build-civpro-unit4-export.mjs`

Expected: prints the output path plus `17 rules`, `53 posts`, and the current Unit 4 quiz count; writes one HTML file.

- [ ] **Step 7: Run the focused test**

Run: `node tests/run-unit4-export-test.mjs`

Expected: PASS with structural boundary checks and Playwright feed/quiz smoke checks.

### Task 3: Final verification and handoff

**Files:**
- Verify: `exports/civpro-unit-4-outline.html`
- Verify: `scripts/build-civpro-unit4-export.mjs`
- Verify: `tests/run-unit4-export-test.mjs`

**Interfaces:**
- Consumes: completed generator, export, and focused test.
- Produces: verified offline deliverable and a clean scoped diff.

- [ ] **Step 1: Regenerate from the current source**

Run: `node scripts/build-civpro-unit4-export.mjs`

Expected: deterministic output with the exact boundary/count summary.

- [ ] **Step 2: Run focused and existing regression tests**

Run:

```bash
node tests/run-unit4-export-test.mjs
node tests/run-expand-test.mjs
node tests/run-media-test.mjs
git diff --check
```

Expected: all commands exit zero. Do not run or alter the incomplete whole-bank validator as part of this isolated export.

- [ ] **Step 3: Inspect the browser result**

Open the generated file in headless Chromium at desktop and mobile viewport sizes. Confirm no console errors, no clipped navigation, readable posts, chapter filtering, answer feedback, and next-question behavior.

- [ ] **Step 4: Review scope and working tree**

Run: `git status --short` and `git diff --stat`.

Expected: the implementation touches only the generator, focused test, generated export, and this plan; pre-existing `subjects/pr.json` and unrelated untracked plans remain untouched.

- [ ] **Step 5: Commit only the implementation files**

```bash
git add scripts/build-civpro-unit4-export.mjs tests/run-unit4-export-test.mjs exports/civpro-unit-4-outline.html docs/superpowers/plans/2026-07-17-civpro-unit-4-standalone.md
git commit -m "feat: export Civil Procedure Unit 4 outline"
```
