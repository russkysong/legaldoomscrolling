# QUIZ_QUALITY runtime migration (Evidence, CrimPro, WTE)

**Date:** 2026-09-12
**Status:** Shipped for Evidence, CrimPro, and WTE. PR and Civil Procedure stay outside this update.
**Do not:** mix this cleanup into Write diagnostic acceptance, restore `STEM_PAD` on rebuild, or describe the pipeline as enforcing the remaining proposed QUIZ_QUALITY items.

## What ships

1. `padStem` in `scripts/lib/subject-bundle.mjs` no longer inserts `STEM_PAD` and no longer pads to 300 characters. It still sanitizes and joins scenario + call ending in `?`.
2. Validators treat leftover `STEM_PAD` (`The parties preserved every objection`) as a failure on Evidence, CrimPro, and WTE. PR and CivPro keep the old 300-character stem contract and “more than one pad” overuse check.
3. The 28-character wrong-option floor on those three subjects is removed. Four-option structure, answer validity, and length-tell screening stay (`correct` 50+ characters longer than the next option; correct option strictly longest on more than 40% of a bank).
4. `npm run build:subjects` regenerates `subjects/evidence.json`, `subjects/wte.json`, and `subjects/crimpro.json`. A later rebuild must not reinsert filler because the compiler no longer has that loop.

## What stays proposed

- Broader option-length rank quotas (2/3/3/2) for new banks — still editorial, not a compiler rewrite of existing PR/CivPro.
- Automatic rewrite of legal prose when boilerplate heuristics fire. Heuristics remain review prompts.
- PR / CivPro stem padding in `scripts/generate-pr-themis-expansion.mjs`.

## Regression

`npm test` and `npm run gate` remain the product gate. Feed, For You, Review, Dense Daily, Drill-10, FSRS, and guest/PIN are shipped UX. Failures there are regression bugs, not writing-AI findings.
