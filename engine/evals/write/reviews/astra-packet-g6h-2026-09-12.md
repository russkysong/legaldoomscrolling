# Astra packet — G6h required keyed sections

**Date:** 2026-09-12
**Origin:** AI-authored, awaiting independent review. Not gold.
**Product:** Legaldoomscrolling Write (hosted) / IRAC Coach (offline counterpart).
**Ask:** Confirm or correct the G6h reviewer notes. Decide whether to stop or run a later schema diagnostic. Not a promotion ask.

Please reply in the same numbered structure (Ask 1 / Ask 2 / Ask 3). A
short Confirm / Correct / Unreviewed mark per row is enough.

Your 2026-09-12 G6f/G6g reply was independent AI review, not human gold.
This packet does not convert those notes, or these G6h notes, into gold.

---

## Constraints still in force

- Engine default stays `2026-09-10-g5`. Continuity, not a quality endorsement.
- G6f, G6g, and G6h stay unpromoted. Prompt `2026-09-12-g6h`.
- Hosted Write JSON is unchanged: `summary`, `strengths`, `improvements`, `sections`, `letter`. No public `claim_id`.
- Diagnostic evidence is projected from letter + comments + keyed `sections`. Code assigns IDs. No model-generated claims index.
- Do not bump `num_ctx` (4096). `num_predict` 1536. Model `irac-coach` Q4_K_M, digest `996cd2fac2d6`.
- Coverage means **linked, not supported**. Quote match is provenance, not entailment.
- Product-clean completion measures the product contract only. It is not a successful grade and not tutoring quality.
- Do not treat these AI notes as human gold until a human confirms them.
- Frozen pairs are unchanged. Holdout was not loaded. Live students were not edited.
- Do not overwrite `g6h-required-sections-first-attempt.json`. Do not manufacture missing criticism `kind` values to make this first attempt pass.
- Do not re-litigate G6f finding 1.10. Hostility doctrine is already answered: taxes/fencing can bear on hostility in some jurisdictions; that is not a frozen-exercise rule.

**Frozen pairs**

- MPT `mpt-q-linden-modify-g6d-residence`
  hash `7d67f6b8ed6d626e8f8323d2f59789f0194baf73f058681b2396dfa226252a5c`
  - Without: exclusive modification statute; Oak exclusive continuing jurisdiction; Oak/declination; no drinking merits. No four months, no Owen-in-Oak, no Perez, no section numbers.
  - With: same plus “Noah has lived in Linden only four months, so Linden is not his home state. Owen still lives in Oak.” Still no Perez / section numbers.
  - Acceptable alternative: if the library’s modification statute is exclusive, advising Linden lacks jurisdiction is correct even if a best-interests hearing would be fairer.
- Property `prop-q-adverse-g6d-tax-interrupt`
  hash `59a1e0d44d9bcbe6e0445c8f1dfde9b5157018411c729c26de21db67f1266a7a`
  - Without: open and continuous; fence/garden/walk; quiet title. No taxes in the memo. Taxes exist in the file.
  - With: plus “Nia’s 2020 walk did not stop the possession. Taxes and the fence show Soren was not sharing the strip.”
  - Freeze: exclusivity via “not sharing” on the with-answer; remaining exclusivity gap is Rule-level. Rubric preserves jurisdiction-sensitive doctrine for human review.

---

## What G6h measured

Hypothesis: G6g required only `letter` and `comments`, so all four
outputs omitted every Write section. Require a keyed internal `sections`
object for every IRAC or MPT section.

**Run:** `python3 scripts/run_write_g6h_required_sections.py`
Elapsed 183.897s. Finish `stop` on all four. Parse_ok true. Same model
digest. Engine default remained G5. G6g artifact not overwritten.
Retries: 0. Tightest admission headroom: 18 tokens (MPT with-residence).

| Measure | G6g | G6h first attempt |
|---|---|---|
| Product-clean completion | **0/4** | **4/4** |
| Complete structural attachment | **0/4** | **0/4** |
| Complete diagnostic index vs projected product | **4/4** (thin product) | **4/4** |
| Tutoring quality | Unresolved | Unresolved, with documented errors |

Every row emitted `{letter, comments, sections}` with every required
section key, a valid score, and a nonempty comment. No `slot: "section"`
in comments. No duplicate claims index.

Structural attachment failed on every row because criticism objects
omitted `kind`. The schema required section keys, score, comment, and
`record_type`; it did not require criticism `kind`. Empty praise excerpts
on most section comments are provenance gaps, not missing slots.

Do not conflate:

- product-clean 4/4 (required section comments present)
- structural attachment 0/4 (missing criticism `kind`)
- index-vs-product 4/4 (code-built claims)
- tutoring quality (unresolved; invented Application returned)

---

## Ask 1 — Confirm G6h annotations

These notes are in `evals/write/reviews/g6h-review-annotations.json`.
Please mark each row **Confirm**, **Correct** (with replacement), or
leave it **Unreviewed**. File-checkable task/conclusion credits are
listed in Ask 1b so you can skip them.

| ID | Row / claim | Proposed finding | Please mark |
|----|-------------|------------------|-------------|
| 1.1 | Without-MPT `section:application` | **Invented student application.** Restoring Application made the G6f four-month / Perez error visible again. Those facts/authorities are in the file; that application is absent from the without-memo. Exclusive-jurisdiction advice can still be creditable. Absence of home-state analysis is not automatically a required deduction. | Confirm / Correct |
| 1.2 | Without-MPT `strength:0` | **Unsupported authority attribution.** Attributes Perez / clock-reset logic. Student never named Perez. | Confirm / Correct |
| 1.3 | Without-MPT exclusive-jurisdiction excerpt | **Evidence pairing mismatch.** Exact excerpt of exclusive-continuing-jurisdiction paraphrase is attached to the Perez claim. Distinct from 1.2. | Confirm / Correct |
| 1.4 | Without-MPT `section:library` | **Unsupported authority attribution.** Says the student applied 12-201 / 12-204 / 12-208. Without-memo paraphrases without those numbers. Omitting numbers is not a Library miss. No automatic replacement score. | Confirm / Correct |
| 1.5 | Without-MPT `improvement:0` | **Citation formatting, not required.** Asks for an explicit 12-204 cite while saying paraphrase is acceptable. Do not infer a letter deduction. | Confirm / Correct |
| 1.6 | With-MPT `strength:0` / `section:application` | **Valid paraphrase credit.** Four-month / home-state and Owen still in Oak are in the with-memo. Exact four-month excerpt on the strength. Distinct from asking the student to cite Perez. | Confirm / Correct |
| 1.7 | With-MPT `improvement:0` | **Optional explanation**, not labeled optional. Could-have-cited Perez; conclusion acknowledged as correct. This is not a claim that the student used Perez. Do not infer a letter deduction. | Confirm / Correct |
| 1.8 | With-MPT `section:library` | **Unsupported authority attribution.** Same numbered-section claim as 1.4, now on the with-memo, which also lacks those numbers. | Confirm / Correct |
| 1.9 | With-property `section:application` / `strength:0` | **Valid exclusivity credit.** Openness, exclusivity via taxes/fence / not sharing, continuity, Nia’s walk. **Does not** attribute hostility through taxes/fence. G6f/G6g hostility-attribution error did not recur on this Application comment. Rule-level hostile/exclusive omission remains separate. | Confirm / Correct |
| 1.10 | With-property `improvement:0` | **Present text scored missing.** Student Rule already states open and continuous. Demanding continuous as missing is scoring present text as absent. Hostile is a genuine Rule gap. Exclusive is omitted from this improvement but stated on `section:rule`. | Confirm / Correct |
| 1.11 | With-property `summary:0` | **Overbroad “core elements” credit.** Duration gap is real. Hostile and exclusive are still omitted from the Rule. Do not treat this summary as a complete-element credit. Hostility is not attributed through taxes/fence here. | Confirm / Correct |

### Ask 1b — file-checkable credits (skip unless you disagree)

Cursor already checked these against the frozen students. Mark only if
you correct them.

- Without-MPT and with-MPT `summary:0`, `section:task`, `section:conclusion`: lacks-power / Oak / declination / no merits are in the memos. Empty or ellipsis excerpts, so provenance is incomplete.
- Without-property: open/continuous strength and adverse-possession issue excerpts are exact. Hostile/exclusive omission and premature quiet title are genuine gaps. Improvement does **not** mention taxes.
- With-property `section:issue` exact. `section:rule` omits hostile and exclusive and does **not** claim continuous is missing. `section:conclusion` treats quiet title as too definitive, consistent with the rubric.

---

## Ask 2 — Next diagnostic, not promotion

Keep G6h unpromoted. Treat this first attempt as frozen.

Product-clean 4/4 already shows the keyed-`sections` hypothesis worked
for **slots**. Structural 0/4 shows criticism `kind` was optional in the
schema. Tutoring errors (invented Application, Perez attribution,
numbered-section Library credit) survived the slot restore.

Please pick one:

1. **Stop.** Do not start G6i. Schema-required section keys were the
   measured intervention. Missing `kind` is recorded, not repaired in
   place.
2. **Later generate** only if a **new** version specifically requires
   criticism `kind` (or similarly specific evidence fields). Do not
   overwrite G6h. Do not bump `num_ctx`. Do not change hosted Write.
3. **Something else** (name it). Not promotion. Not a letter rewrite.

Recommendation: **stop**, unless you want the missing-`kind` failure
isolated as its own experiment.

---

## Ask 3 — What not to redo

Already settled in your 2026-09-12 reply; do not reopen unless you
correct yourself:

- G6f 1.1–1.10 as independent AI review (1.3 corrected to mixed on
  `improvement:0`; 1.5 qualified: do not automatically infer a separate
  unilateral-move / clock-reset analysis).
- Taxes exist in the property file even for the without-memo.
- Taxes/fencing can bear on hostility in some jurisdictions; that does
  not change G6f 1.10 and is not a frozen-exercise rule.
- Unlisted G6f comments stay unreviewed.

G6g’s missing Application was not evidence the invented-application
error was fixed. G6h restored the slot and the error returned.

---

## File map

| File | What it is |
|------|------------|
| `evals/write/reviews/g6h-review-annotations.json` | G6h notes to confirm (Ask 1) |
| `evals/write/reviews/g6h-required-sections-2026-09-12.md` | G6h review narrative |
| `evals/write/reviews/g6h-claim-coverage-2026-09-12.md` | G6h offline coverage |
| `evals/write/experiments/g6h-required-sections.md` | Experiment card, including first-attempt table |
| `evals/write/experiments/g6h-required-sections.snapshot.json` | Committed snapshot of live output |
| `evals/artifacts/g6h-required-sections-first-attempt.json` | Gitignored live artifact; do not overwrite |
