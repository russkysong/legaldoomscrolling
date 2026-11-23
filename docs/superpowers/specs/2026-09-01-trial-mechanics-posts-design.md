# Trial Mechanics posts (FRE 106, 614, 615)

## Goal

Give Advanced Evidence students three new Legaldoomscrolling Evidence rules for the course’s first unit: completeness (FRE 106), excluding witnesses (FRE 615), and the court’s calling or examining a witness (FRE 614). Each rule gets one teaching post and ten class-exam-style multiple-choice hypos. Do not rewrite the existing FRE 611 bundle.

## Why this exists

The course’s first block is Trial Mechanics (RA 5–6 plus the Trial Mechanics PowerPoint). The closed-book final is 60 multiple-choice questions on the rules this course covers. 611 already has a post and ten quizzes. 106, 614, and 615 do not. 106 belongs here because Sklansky places it in the order-of-proof chapter and the course’s first deck lists completeness as a main theme next to 611, 615, and 614.

This is class-exam coverage, not a bar-prep expansion. The new rules stay on the Course Trial mechanics chip. They are not hidden behind Bar prep.

## Scope

In:

- New catalog ids `ev-106-completeness`, `ev-615-exclude-witnesses`, `ev-614-court-witness`
- One source bundle file with post + 10 quizzes per id
- Compiler rebuild of `subjects/evidence.json`
- Trial mechanics chip: `ev-611-examination`, `ev-106-completeness`, `ev-615-exclude-witnesses`, `ev-614-court-witness` in that order (the course’s lecture: 611, completeness, sequester, judge)
- Blackletter notes for the three ids
- Layout/validator updates so every rule still appears in exactly one layout block

Out:

- Rewriting the existing 611 post or its ten quizzes, unless a compiler/validator error forces a mechanical fix
- FRE 103 preservation, motions in limine, or “steps of a trial” slides as their own rules
- Best E&E page packets
- Committing unless the user asks

## Architecture

Follow the existing Evidence pipeline. Do not add a new subject or a new app view.

1. Catalog row in `scripts/data/evidence/catalog.mjs` (unit 5, topic `impeachment`, same home as 611).
2. Bundles in a new file `scripts/data/evidence/u05-trial.mjs` so `u05.mjs` is not enlarged.
3. `node scripts/build/build-new-subjects.mjs evidence` writes `subjects/evidence.json`.
4. `subjects.json` layout `course` block `trial-mechanics` lists the four rule ids.
5. App already filters feed, quiz, review, and progress by that chip. `subjects.json` and subject files are fetched with `cache: "no-cache"`, so `index.html` cache-bust is only needed if `app.js` itself changes (it should not).

After compile: 80 rules, 80 posts, 800 quiz items. Course mode becomes 56 rules / 560 questions. Bar-prep extras stay 24 rules / 240 questions.

## Rule doctrine (must be accurate)

### ev-106-completeness — FRE 106 (2023 restyled/amended text)

- If a party introduces all or part of a statement, an adverse party may require introduction, at that time, of any other part — or any other statement — that in fairness ought to be considered at the same time.
- The completing material may come in over a hearsay objection. That is the amendment the course’s ACN handout flags.
- Fairness is the standard (misleading impression / context), not a free-standing excuse to dump the rest of a file.
- Timing is now, during the opponent’s use of the excerpt, not “wait for your case-in-chief.”
- Related statements can complete; it is not limited to the remainder of the same page.
- Traps: treating 106 as a hearsay exception that independently proves a case; using 106 to smuggle unrelated bad acts; thinking completeness waits until redirect as a matter of right.

### ev-615-exclude-witnesses — FRE 615

- At a party’s request the court must exclude witnesses so they cannot hear others’ testimony; the court may also exclude on its own.
- The rule does not authorize excluding: (1) a natural-person party; (2) one designated officer or employee of an entity party; (3) a person shown essential to presenting the claim or defense (typical expert who must hear the trial); (4) a person authorized by statute to be present.
- Subdivision (b): an exclusion order is only a courtroom-out order unless the court also prohibits disclosing trial testimony to excluded witnesses and/or prohibits those witnesses from accessing trial testimony.
- Traps: treating 615 as always discretionary after a request; excluding the criminal defendant; allowing multiple entity representatives; assuming a fact witness is “essential” without a showing; thinking a 615(a) order automatically bans reading transcripts overnight.

### ev-614-court-witness — FRE 614

- The court may call a witness on its own or at a party’s request. Each party may cross-examine that witness.
- The court may examine a witness regardless of who called the witness.
- A party may object to the court’s calling or examining either then or at the next opportunity when the jury is not present. That timing is the preservation rule, not optional courtesy.
- *United States v. Tilghman* (D.C. Cir. 1998), on the course’s last Trial Mechanics slide: the judge may not ask questions that signal belief or disbelief of a witness. Juries decide credibility. Harm is especially likely when the case is close and the questions go to a central credibility dispute.
- Traps: treating judicial questions as forbidden entirely; treating them as unlimited; requiring an immediate standing objection in front of the jury; confusing 614 with 706 (court-appointed experts).

## Post and quiz shape

Match existing Evidence bundles (`u01.mjs` / `u05.mjs` 611):

- One post per rule: `body`, four cards (Blackletter, How it works, Exam trap, plus one extra heading), comments in the usual kind mix (trap, banter, plain/etip, hypo, abox, dissent, case). Comment text unique in the subject.
- Ten quizzes per rule: correct option first in source; compiler applies index pattern `[0,0,1,1,1,2,2,2,3,3]` and modes 3 variant / 5 transfer / 2 synthesis.
- Stems ≥ 300 characters after sanitize; end with `?`; do not write `Rule 106`, `FRE 614`, `§`, or `U.S.C.` in stems (compiler also strips them).
- Four options of similar length; explanations and distractorNotes without “option (A)” language; no banned mail-merge phrases.
- Original hypos. No Sklansky, Best, or PowerPoint prose. Federal court facts. Use a new recurring world (Harborline clinic / mail-fraud indictment), not Lila Cho’s pallet stack from the 611 quizzes.
- Class-exam flavor: closed-universe FRE application, not California Evidence Code, not “what would Best say.”

## Files

| File | Change |
| --- | --- |
| `scripts/data/evidence/catalog.mjs` | Insert the three ids after `ev-611-examination` |
| `scripts/data/evidence/BLACKLETTER.md` | Three short bullets |
| `scripts/data/evidence/u05-trial.mjs` | New; export `bundles` |
| `scripts/build/build-new-subjects.mjs` | Bump evidence `version` string |
| `subjects/evidence.json` | Generated |
| `subjects.json` | Trial mechanics `rules` array |
| `tests/validate-subjects.mjs` | No hardcoded rule counts today; change only if a new assertion is required |
| `tests/run-evidence-layout-test.mjs` | Assert Course feed can show 106/614/615 cites and still hides 401 |

Do not modify `subjects/civpro.json` or `subjects/pr.json`.

## Testing

1. `node scripts/build/build-new-subjects.mjs evidence` succeeds; catalog alignment has no extra/missing ids.
2. `node tests/validate-subjects.mjs` — layout covers every evidence rule once; quiz padding and comment uniqueness still pass.
3. `node tests/run-evidence-layout-test.mjs` — Course chips unchanged in name; Course feed still hides relevance; new rules appear when Trial mechanics (or All) is selected in course mode.
4. Spot-check three quizzes (one per new rule) by reading compiled JSON: correct answer is not always index 0 after compile; stems contain no `Rule \d`.

## Success criteria

- Opening Evidence in Course mode, Trial mechanics chip, shows four rules: 611, 106, 615, 614.
- Each of 106, 615, 614 has a readable post and ten drillable questions.
- 611 content is bitwise unchanged in source.
- Bar prep still unhides relevance / 407–411 / authentication / presumptions / judicial notice only.
- No textbook text in the new copy.
