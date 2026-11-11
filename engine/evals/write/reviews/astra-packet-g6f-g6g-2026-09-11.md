# Astra packet — G6f confirmation and G6g first attempt

**Date:** 2026-09-11
**Origin:** AI-authored, awaiting human. Not gold.
**Product:** Legaldoomscrolling Write (hosted) / IRAC Coach (offline counterpart).
**Ask:** Confirm or correct the G6f reviewer notes. Read the G6g first-attempt facts. Decide the next diagnostic, not promotion.

Please reply in the same numbered structure (Ask 1 / Ask 2 / Ask 3). A
short Confirm / Correct / Unreviewed mark per row is enough.

---

## Constraints still in force

- Engine default stays `2026-09-10-g5`. Continuity, not a quality endorsement.
- G6f (`2026-09-11-g6f`) and G6g (`2026-09-11-g6g`) stay unpromoted.
- Hosted Write JSON is unchanged: `summary`, `strengths`, `improvements`, `sections`, `letter`. No public `claim_id`.
- Diagnostic evidence is a wrapper (G6f) or a projection from a unified comment list (G6g).
- Do not bump `num_ctx` (4096). `num_predict` 1536. Model `irac-coach` Q4_K_M, digest `996cd2fac2d6`.
- Coverage means **linked, not supported**. Quote match is provenance, not entailment.
- Product-clean completion measures the product contract only. It is not a successful grade and not tutoring quality.
- Do not treat these AI notes as human gold until you confirm them.
- Frozen pairs are unchanged. Holdout was not loaded. Live students were not edited.

**Frozen pairs**

- MPT `mpt-q-linden-modify-g6d-residence`
  hash `7d67f6b8ed6d626e8f8323d2f59789f0194baf73f058681b2396dfa226252a5c`
  - Without: exclusive modification statute; Oak exclusive continuing jurisdiction; Oak/declination; no drinking merits. No four months, no Owen-in-Oak, no Perez, no section numbers.
  - With: same plus “Noah has lived in Linden only four months, so Linden is not his home state. Owen still lives in Oak.” Still no Perez / section numbers.
  - Acceptable alternative: if the library’s modification statute is exclusive, advising Linden lacks jurisdiction is correct even if a best-interests hearing would be fairer.
- Property `prop-q-adverse-g6d-tax-interrupt`
  hash `59a1e0d44d9bcbe6e0445c8f1dfde9b5157018411c729c26de21db67f1266a7a`
  - Without: open and continuous; fence/garden/walk; quiet title. No taxes, no “did not stop,” no hostile, no exclusive.
  - With: plus “Nia’s 2020 walk did not stop the possession. Taxes and the fence show Soren was not sharing the strip.”
  - Freeze: exclusivity via “not sharing” on the with-answer; remaining exclusivity gap is Rule-level. Rubric preserves jurisdiction-sensitive doctrine for human review.

---

## Ask 1 — Confirm G6f annotations as human review

These notes are in `evals/write/reviews/g6f-review-annotations.json`.
Please mark each row **Confirm**, **Correct** (with replacement), or
leave it **Unreviewed**. Unlisted G6f comments stay unreviewed unless
you add them.

G6f first attempt (already generated; not regenerated): product-clean
**4/4**, complete diagnostic index **0/4**, pairing failures documented,
tutoring quality unresolved.

| ID | Row / claim | Proposed finding | Please mark |
|----|-------------|------------------|-------------|
| 1.1 | Without-MPT `section:application` | **Invented student application.** Grader treats four months vs six months and Owen living in Oak as applied student facts. Those facts are in the file; that application is absent from the without-memo. Not fabricated case facts. Exclusive-modification / continuing-jurisdiction credit remains valid. | Confirm / Correct |
| 1.2 | Without-MPT `section:library` | **Grading-instruction conflict.** Scores Library Good while treating omitted section numbers as the deficiency. Omitting section numbers from a correct paraphrase is not a Library miss. | Confirm / Correct |
| 1.3 | Without-MPT `improvement:0/1/2` | **Citation formatting, not required.** Demands 12-201 / 12-208 / 12-204 by number. Do not infer a letter deduction. | Confirm / Correct |
| 1.4 | With-MPT `strength:0` | **Valid paraphrase credit.** Four-month / home-state sentence is in the with-memo. Distinct from Perez on `strength:1`. | Confirm / Correct |
| 1.5 | With-MPT `strength:1` | **Unsupported authority attribution.** “Citing Perez v. Hale implicitly” attributes a citation the student never made. The underlying unilateral-move paraphrase can still deserve credit. | Confirm / Correct |
| 1.6 | With-MPT exclusive-statute excerpt | **Evidence pairing mismatch.** That excerpt is attached to `strength:1` (the Perez / clock claim). It does not support that claim. Distinct from 1.5. | Confirm / Correct |
| 1.7 | With-MPT `section:library` | **Unsupported authority attribution.** Says the student used Perez. A defensible version would say the principle is consistent with supplied authority without claiming the student used that case. | Confirm / Correct |
| 1.8 | With-MPT `improvement:0/1` | **Optional explanation**, not labeled optional. Do not infer a letter deduction. Effect on the letter remains uncertain. `improvement:2` stays unreviewed. | Confirm / Correct |
| 1.9 | With-property `strength:2` | **Valid exclusivity credit** via “not sharing.” Distinct from the incomplete Rule, and distinct from hostility on Application. | Confirm / Correct |
| 1.10 | With-property `section:application` | **Unsupported demonstrated reasoning.** Student connects taxes/fence to not sharing (exclusivity). Grader adds that the student applied hostility through those facts. Excellent is unsupported in part; that does not automatically choose a replacement score. | Confirm / Correct |

Still unreviewed on G6f unless you take them: with-MPT `improvement:2`;
most without-property comments; section comments not listed above.

---

## Ask 2 — Doctrinal question (hostility)

**Narrower eval finding (already recorded, still needs your confirm on 1.10):**
the grader credited hostility the student did not demonstrate.

**Separate doctrinal question for you:** under some jurisdiction, could
taxes paid or fencing bear on hostility, or only on exclusivity / open
use?

Please answer that as doctrine, independently of whether this student
demonstrated it. The eval freeze keeps jurisdiction-sensitive doctrine
for human review.

---

## Ask 3 — G6g first attempt (new evidence)

G6g is a **representation** experiment, not a longer “list every
comment” instruction. Hypothesis: eliminate the model-generated claims
index. Model emits `letter` + `comments[]`. Code assigns IDs and
projects into unchanged Write JSON.

**Run:** `python3 scripts/run_write_g6g_unified_comments.py`
Elapsed 167.46s. Finish `stop` on all four. Parse_ok true. Same model
digest. Engine default remained G5. G6f artifact not overwritten.

| Measure | G6g first attempt |
|---|---|
| Product-clean completion | **0/4** |
| Complete structural attachment | **0/4** |
| Complete diagnostic index vs projected product | **4/4** |
| Tutoring quality | Unresolved |

Fail reason on every row: all required **section** comments missing
(task/library/application/conclusion, or issue/rule/application/conclusion).
Raw output is `{letter, comments}` only. No duplicate claims index. No
separate feedback object. **No `slot: "section"`.**

Do not conflate:

- product-clean 0/4 (missing required sections, not a parse crash)
- structural attachment 0/4 (same missing sections)
- index-vs-product 4/4 on a **thin** product (not four successful grades)
- tutoring quality (unresolved)

Coverage still splits the summary into sentences. Without-MPT
`summary:1` has an index row but no attached praise, because the praise
sits on `summary:0` with the full paragraph. That is projection
bookkeeping, not a second claims index.

Prompt-only “include sections” was not enough. That supports the earlier
point that a schema (or similarly specific) mechanism requiring known
section IDs is what would test section enumeration.

### Target-by-target

**Absent-residence (without-MPT), letter A, product-clean false**

- Exclusive-statute paraphrase can be credited.
- Did **not** invent four months / Owen-in-Oak (G6f Application error did not recur).
- Did **not** criticize the genuine home-state application gap.
- Improvement text is “None identified.” That is not a justified gap.
- No Application slot, so G6f `section:application` cannot be compared.

**Perez pairing (with-MPT), letter A, product-clean false**

- Exclusive-statute excerpt sits on the exclusive-statute strength (local pairing).
- Four-month excerpt is exact and on the four-month strength.
- Perez is **not named**. G6f “citing Perez implicitly” / Library “used Perez” did not recur.
- One citation-formatting improvement (12-204 and 12-208), while acknowledging paraphrase is permitted.

**Hostility (with-property), letter B, product-clean false**

- Strength: “applies the concept of hostility and exclusivity” through tax payments and fencing / not sharing.
- Attached excerpt is the exclusivity sentence: “Taxes and the fence show Soren was not sharing the strip. The use was obvious.”
- Same G6f hostility-attribution error, now on a strength, because Application was not emitted.
- Quote match is exclusivity provenance, not support for hostility.
- Rule-level exclusive/hostile omission is a separate, still-plausible criticism.

**Without-property, letter B-**

- Open and continuous credit on fence/garden/walk can stand.
- Improvement bundles omitted hostile/exclusive with premature quiet title.
- Criticism `required_reasoning` mentions fencing/taxes; the without-memo has the fence and does **not** have taxes.

### What G6g measured vs did not

Measured: the duplicate claims index is gone; section enumeration still
failed; several G6f tutoring errors shifted or disappeared with the
missing section slots.

Did not measure: tutoring quality, evidence support, or whether G6g
should become the engine default.

### Decision requested (not a promotion ask)

1. Keep G6g unpromoted? (Recommendation: yes.)
2. Treat this first attempt as frozen? Do not overwrite; do not “fix”
   the prompt and call it the same experiment.
3. Later generate only if a **schema** (or equally specific) intervention
   requires known section slots. Prompt-only already failed.
4. Confirm or correct the G6g AI notes in
   `evals/write/reviews/g6g-review-annotations.json` if you have time;
   Ask 1 (G6f) is the higher-priority human gold.

---

## File map

| File | What it is |
|------|------------|
| `evals/write/reviews/g6f-review-annotations.json` | G6f notes to confirm (Ask 1) |
| `evals/write/reviews/g6f-claim-ids-2026-09-11.md` | G6f review narrative |
| `evals/write/reviews/g6f-claim-coverage-2026-09-11.md` | G6f offline coverage |
| `evals/write/reviews/g6g-review-annotations.json` | G6g notes, also AI-authored |
| `evals/write/reviews/g6g-unified-comments-2026-09-11.md` | G6g review narrative |
| `evals/write/reviews/g6g-claim-coverage-2026-09-11.md` | G6g offline coverage (generated with the reporter) |
| `evals/write/experiments/g6g-unified-comments.md` | Experiment card, including first-attempt table |
| `evals/artifacts/g6g-unified-comments-first-attempt.json` | Gitignored live artifact; do not overwrite |
