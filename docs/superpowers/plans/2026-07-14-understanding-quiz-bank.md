# Understanding-First Quiz Bank Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Give each of the 235 Professional Responsibility and Civil Procedure rules exactly ten realistic questions, with a 3 `variant` / 5 `transfer` / 2 `synthesis` reasoning mix.

**Architecture:** Add a small, explicit `mode` field to every question; validate both the per-rule bank contract and question integrity in the existing subject validator. Extend the existing least-seen question picker so a rule’s recent exposure also avoids repeating the same mode whenever another mode is available. Generate the 1,432 missing questions in independently reviewed JSON batches, then merge only batches that pass the validator.

**Tech Stack:** Static JSON subject databases, vanilla JavaScript browser app, Node.js validation scripts, Playwright smoke test.

## Global Constraints

- Preserve every existing question’s legal meaning, `id`, `ruleId`, `linkedPostId`, option order, correct index, and explanations unless a validator fix is required.
- Each rule ends with exactly 10 questions: exactly 3 `variant`, 5 `transfer`, and 2 `synthesis`.
- A question has four options, a valid `correct` index, a linked in-subject post, a 300+ character stem ending in `?`, and no rule citation in its stem.
- Explanations and distractor notes must not refer to answer letters; correct options must not create an answer-length tell above the existing 40% global limit.
- Retain existing content-naturalness, media, expand-control, and feed launch validations.
- No production generator scripts or scratch batch artifacts are committed; batch source and review artifacts live under `/tmp/legaldoomscrolling-understanding-bank/`.

---

### Task 1: Add mode-aware validation and picker tests

**Files:**
- Modify: `tests/validate-subjects.mjs:132-176`
- Create: `tests/run-quiz-mode-test.mjs`
- Modify: `package.json:6-11`

**Interfaces:**
- Consumes: question records with `id`, `ruleId`, `mode`, `stem`, `options`, and `correct`.
- Produces: `node tests/run-quiz-mode-test.mjs`, which exits nonzero if picker behavior regresses.

- [ ] **Step 1: Write the failing structural-mode checks in the subject validator**

  Immediately after `const perRule = {};`, add a mode counter and permitted modes:

  ```js
  const MODES = ["variant", "transfer", "synthesis"];
  const perRuleMode = {};
  ```

  Inside the question loop, after incrementing `perRule[q.ruleId]`, add:

  ```js
  if (!MODES.includes(q.mode)) {
    console.log(`FAIL quiz ${q.id} invalid mode ${String(q.mode)}`); ok = false;
  }
  const modes = perRuleMode[q.ruleId] || (perRuleMode[q.ruleId] = {});
  modes[q.mode] = (modes[q.mode] || 0) + 1;
  ```

  Replace the existing per-rule coverage loop with a ten-question contract:

  ```js
  for (const r of db.rules) {
    const n = perRule[r.id] || 0;
    if (n !== 10) { console.log(`FAIL rule ${r.id} has ${n} questions, need exactly 10`); ok = false; }
    const modes = perRuleMode[r.id] || {};
    for (const [mode, expected] of [["variant", 3], ["transfer", 5], ["synthesis", 2]]) {
      if ((modes[mode] || 0) !== expected) {
        console.log(`FAIL rule ${r.id} has ${modes[mode] || 0} ${mode} questions, need ${expected}`); ok = false;
      }
    }
  }
  ```

- [ ] **Step 2: Add a deterministic picker unit test before changing `app.js`**

  Create `tests/run-quiz-mode-test.mjs`. Load `app.js` as text, extract a testable `pickVariant` helper through a small pure module described in Task 2, and use these fixtures:

  ```js
  const questions = [
    { id: "v", mode: "variant" }, { id: "t", mode: "transfer" },
    { id: "s", mode: "synthesis" }
  ];
  assert.equal(pickQuestionId(questions, { v: 0, t: 0, s: 0 }, "variant"), "t");
  assert.equal(pickQuestionId(questions, { v: 0, t: 3, s: 1 }, "transfer"), "v");
  assert.equal(pickQuestionId([{ id: "only", mode: "variant" }], {}, "variant"), "only");
  ```

  The test must assert: least-seen wins among eligible modes; a different mode is preferred when tied/available; and the sole available mode remains selectable.

- [ ] **Step 3: Run the new tests and record expected initial failure**

  Run: `node tests/run-quiz-mode-test.mjs && node tests/validate-subjects.mjs`

  Expected: picker test fails because the pure helper does not yet exist; subject validation fails because existing records lack `mode`.

- [ ] **Step 4: Wire the test into the normal suite**

  Change the `test` script to:

  ```json
  "test": "node tests/validate-subjects.mjs && node tests/run-quiz-mode-test.mjs && node tests/run-expand-test.mjs && node tests/run-media-test.mjs && node tests/run-feed-launch.mjs"
  ```

- [ ] **Step 5: Commit the failing test-only checkpoint**

  ```bash
  git add tests/validate-subjects.mjs tests/run-quiz-mode-test.mjs package.json
  git commit -m "test: specify understanding quiz modes"
  ```

### Task 2: Make adaptive selection mode-aware

**Files:**
- Create: `quiz-picker.js`
- Modify: `app.js:635-644,715-716`
- Test: `tests/run-quiz-mode-test.mjs`

**Interfaces:**
- Produces `pickQuestionId(questions, seen, previousMode, random)` from `quiz-picker.js`.
- Consumes `questions` as `{ id: string, mode: "variant"|"transfer"|"synthesis" }[]`, counts keyed by id, prior mode or `null`, and an optional tie-break function.
- Produces `S.quiz.lastModeByRule[ruleId]` as the last served mode for that rule.

- [ ] **Step 1: Implement the pure picker**

  Create `quiz-picker.js`:

  ```js
  export function pickQuestionId(questions, seen = {}, previousMode = null, random = Math.random) {
    const alternatives = previousMode
      ? questions.filter(q => q.mode !== previousMode)
      : questions;
    const eligible = alternatives.length ? alternatives : questions;
    let lowest = Infinity;
    for (const q of eligible) lowest = Math.min(lowest, seen[q.id] || 0);
    const tied = eligible.filter(q => (seen[q.id] || 0) === lowest);
    return tied[Math.floor(random() * tied.length)].id;
  }
  ```

- [ ] **Step 2: Import the helper and migrate persisted state safely**

  In `app.js`, load `pickQuestionId` the same way its existing static browser modules are loaded, and change `freshQuiz()` to include `lastModeByRule: {}`. After the existing tally migration, add:

  ```js
  if (!S.quiz.lastModeByRule || typeof S.quiz.lastModeByRule !== "object") S.quiz.lastModeByRule = {};
  ```

- [ ] **Step 3: Replace the picker implementation without changing round ordering**

  Replace the body of `pickVariant` with:

  ```js
  const seen = S.quiz.qseen || (S.quiz.qseen = {});
  const ids = (byRuleQuiz[rid] || []).filter(id => !avoid || !avoid.includes(id));
  const source = ids.length ? ids : (byRuleQuiz[rid] || []);
  const questions = source.map(id => byQuiz[id]);
  return pickQuestionId(questions, seen, S.quiz.lastModeByRule?.[rid]);
  ```

  In `answer`, after incrementing `qseen`, add:

  ```js
  (S.quiz.lastModeByRule || (S.quiz.lastModeByRule = {}))[q.ruleId] = q.mode;
  ```

- [ ] **Step 4: Run picker and browser-free regression tests**

  Run: `node tests/run-quiz-mode-test.mjs && node tests/run-expand-test.mjs`

  Expected: both pass.

- [ ] **Step 5: Commit picker behavior**

  ```bash
  git add quiz-picker.js app.js tests/run-quiz-mode-test.mjs
  git commit -m "feat: rotate quiz reasoning modes"
  ```

### Task 3: Build and review Professional Responsibility batches

**Files:**
- Modify: `subjects/pr.json`
- Create outside repository: `/tmp/legaldoomscrolling-understanding-bank/pr-*.json`
- Create outside repository: `/tmp/legaldoomscrolling-understanding-bank/reports/pr-*.md`

**Interfaces:**
- Each scratch batch is a JSON array of complete question records keyed by existing PR rule IDs and post IDs.
- Each PR rule’s final ten records satisfy `{ variant: 3, transfer: 5, synthesis: 2 }`.

- [ ] **Step 1: Make the batch ledger and deterministic audit command**

  Create the scratch directories and record all 104 PR rules, current count, missing count, and required modes. The ledger’s total must equal 792 new PR questions.

  Use this audit after every batch:

  ```bash
  node tests/validate-subjects.mjs
  ```

- [ ] **Step 2: Generate rule-scoped PR question batches**

  For every PR rule, retain enough existing questions to reach the target mix and write only the missing complete question objects. Every new record must include:

  ```json
  {
    "id": "pr-<rule-id>-<sequence>",
    "ruleId": "<existing-rule-id>",
    "linkedPostId": "<existing-post-id-for-rule>",
    "mode": "transfer",
    "stem": "A realistic 300+ character fact pattern ending in a question?",
    "options": ["…", "…", "…", "…"],
    "correct": 0,
    "explanation": "…",
    "distractorNote": "…"
  }
  ```

  `transfer` records must alter a legally dispositive fact, timing, party, exception, or posture. `synthesis` records must choose between a nearby doctrine or the required next procedural step. Do not use terminology-only questions.

- [ ] **Step 3: Independently review each batch before merge**

  Review every record for legal accuracy, whether its `mode` matches its reasoning demand, answer ambiguity, one-best-answer quality, repeated fact patterns, option-length tells, question-letter references, and IDs/links. Reject the entire batch if any rule’s required final mode count cannot be met.

- [ ] **Step 4: Merge reviewed PR batches and add `mode` to retained questions**

  Add an appropriate mode to every existing PR record; then merge only the approved records. Run:

  ```bash
  node tests/validate-subjects.mjs
  ```

  Expected final output includes `subjects/pr.json: quiz=1040 rules-with-questions=104` and no `FAIL` lines.

- [ ] **Step 5: Commit PR bank**

  ```bash
  git add subjects/pr.json
  git commit -m "content: expand PR understanding quiz bank"
  ```

### Task 4: Build and review Civil Procedure batches

**Files:**
- Modify: `subjects/civpro.json`
- Create outside repository: `/tmp/legaldoomscrolling-understanding-bank/civpro-*.json`
- Create outside repository: `/tmp/legaldoomscrolling-understanding-bank/reports/civpro-*.md`

**Interfaces:**
- Each scratch batch is a JSON array of complete question records keyed by existing CivPro rule IDs and post IDs.
- Each CivPro rule’s final ten records satisfy `{ variant: 3, transfer: 5, synthesis: 2 }`.

- [ ] **Step 1: Make the CivPro batch ledger**

  Record all 131 CivPro rules, current counts, missing counts, and required modes. The ledger total must equal 640 new CivPro questions.

- [ ] **Step 2: Generate rule-scoped CivPro question batches**

  Follow the complete-record schema from Task 3. Ensure the facts require a procedural consequence rather than recall alone—for example, a changed jurisdictional fact, timing, party alignment, joinder posture, service defect, discovery sequence, or preclusion consequence.

- [ ] **Step 3: Independently review each batch before merge**

  Apply the same accuracy, mode-fit, ambiguity, naturalness, uniqueness, option-balance, and linkage review from Task 3. Reject defective batch records before they touch `subjects/civpro.json`.

- [ ] **Step 4: Merge approved CivPro batches and classify retained questions**

  Add a mode to every retained CivPro record and merge reviewed additions. Run:

  ```bash
  node tests/validate-subjects.mjs
  ```

  Expected final output includes `subjects/civpro.json: quiz=1310 rules-with-questions=131` and no `FAIL` lines.

- [ ] **Step 5: Commit CivPro bank**

  ```bash
  git add subjects/civpro.json
  git commit -m "content: expand CivPro understanding quiz bank"
  ```

### Task 5: Verify the shipped application and publish

**Files:**
- Test: `tests/validate-subjects.mjs`
- Test: `tests/run-quiz-mode-test.mjs`
- Test: `tests/run-expand-test.mjs`
- Test: `tests/run-media-test.mjs`
- Test: `tests/run-feed-launch.mjs`

**Interfaces:**
- Consumes complete subject JSON and mode-aware browser state.
- Produces a clean committed, pushed branch and a Cloudflare Pages deployment made from the committed archive.

- [ ] **Step 1: Run the full test suite**

  Run: `npm test`

  Expected: subject validation, mode picker tests, expand tests, media tests, and feed launch smoke test all pass.

- [ ] **Step 2: Check the actual application behavior**

  Open a quiz round and answer one item from the same rule twice. Confirm the follow-up chooses another reasoning mode if the rule has one available, while option order continues to shuffle.

- [ ] **Step 3: Inspect final diff hygiene**

  Run:

  ```bash
  git diff --check
  git status --short
  ```

  Expected: no whitespace errors and only intended files staged/committed.

- [ ] **Step 4: Commit and push any final test/docs updates**

  ```bash
  git add package.json tests app.js quiz-picker.js subjects
  git commit -m "test: verify understanding-first quiz bank"
  git push origin codex/content-naturalness-overhaul
  ```

- [ ] **Step 5: Deploy the exact committed archive**

  Archive `HEAD` to a new `/tmp/legaldoomscrolling-deploy-<shortsha>` directory and deploy it to Cloudflare Pages project `legaldoomscrolling`, production branch `main`, using that commit hash and a non-dirty deployment. Report the resulting deployment URL.

## Self-review

- Spec coverage: Tasks 1–2 implement `mode` and mode-rotation; Tasks 3–4 implement exact 3/5/2 coverage and realistic content; Task 5 verifies and deploys.
- Placeholder scan: no deferred requirements; batch content must be complete JSON records and independently reviewed before merge.
- Type consistency: all code uses `mode`, `lastModeByRule`, and `pickQuestionId` consistently.

