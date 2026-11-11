# Experiment G6i — source-separation (candidate freeze)

**Status:** First attempt recorded and **rejected**. Prompt
`2026-09-12-g6i` stays registered and unpromoted. Engine default stays
`2026-09-10-g5`. G6h stays frozen. Hosted Write, students, and holdout
are unchanged. Live generation is stopped. Do not start another
prompt-and-excerpt candidate. Working diagnostic contract remains
`evals/write/reviews/g6h-diagnostic-contract-2026-09-12.md`.

This is **not** a run to require criticism `kind`. A targeted
source-grounding result can coexist with failure of the full diagnostic
contract. Do not call that diagnostic acceptance.

**Target failure:** source confusion. The grader credits reasoning from
the reference, file, or library as though the student wrote it.

---

## Amendments from the first proposal

The first proposal overstated the mechanism and miscalculated
admission. Corrections:

1. **Skeleton and source instruction** may change what the model emits.
   The **post-generation excerpt check** only measures quote
   authenticity. It does not prevent invented reasoning from appearing
   in product comments. Those contributions are separate.
2. **An authentic excerpt is not entailment.** G6h attached an authentic
   exclusive-jurisdiction quote to invented clock-reset analysis.
   Absence of the word “hostility” proves nothing; supported paraphrases
   count. Semantic review decides whether the student demonstrated the
   reasoning.
3. **Admission arithmetic.** Adding `student_excerpt` to four section
   objects (~+28) and a source line (~+19), while **keeping** the two
   G6D safeguards, is a net **increase**. The earlier `+28 −48 +19 ≈ −1`
   assumed dropping those safeguards. Estimated MPT-with headroom
   without skeleton compact is about **19 − 47**, which does not admit.
   Compact redundant skeleton wording only; do not drop grading
   safeguards.
4. **Keep** “not established” versus “established false” and optional
   teaching. Missing or nonmatching praise excerpts are
   **quote-authenticity** findings, not a change to the frozen
   structural-attachment metric.

---

## What each piece does

| Piece | Role | Does not do |
|---|---|---|
| Keyed-section skeleton with `student_excerpt` | May change model behavior by making the excerpt field visible on every required section. | Prevent hallucination. Establish that a quote supports the claim. |
| Source-boundary instruction | May change model behavior: FILE, LIBRARY, and MODEL ANSWER are not student excerpts. | Prove semantic support. |
| Post-generation praise-excerpt check | Measures quote authenticity against the student answer. Empty or nonmatching excerpts are recorded. Product comments are preserved. | Prevent invented reasoning. Establish entailment. Change product-clean or structural completeness. |
| Semantic review of every product field | Decides whether credited reasoning was demonstrated, including paraphrases. | Get replaced by quote match or keyword absence. |

Product-clean, structural completeness, quote authenticity, and
semantic support stay separate, as in the working contract.

---

## Frozen prompt and schema

Prompt version: `2026-09-12-g6i`. Built from G6h. G6D optional-teaching
and “not established” / “established false” lines are **kept**.

Source-boundary instruction (exact):

> FILE, LIBRARY, and MODEL ANSWER are not student excerpts.

Section skeleton (exact; score and record_type enums live in the schema
and in the G6D scoring lines, not repeated four times):

```
{"score":"","comment":"","record_type":"","student_excerpt":""}
```

Required section keys are unchanged (IRAC issue/rule/application/
conclusion; MPT task/library/application/conclusion). Comments skeleton
is unchanged from G6h, including `student_excerpt`.

JSON schema: `required_sections_json_schema` (same as G6h). Score,
comment, and record_type remain required on sections. `student_excerpt`
is allowed. Criticism `kind` is **not** newly required. Empty criticism
excerpts remain allowed.

Code assigns IDs and projects into unchanged Write JSON. Praise excerpts
are checked against the student after generation. Failures are stored as
`quote_authenticity_findings`. Product comments are never stripped.

---

## Frozen success criteria (semantic; all product fields)

Evaluate `summary`, each `strengths` item, each `improvements` item, and
every section `comment`. An error that moves between fields is still a
fail. Authentic-but-irrelevant quotes and lost useful credit are
explicit failure cases.

| Case | Must hold | Must not happen |
|---|---|---|
| Without-MPT | Exclusive-modification / Oak / declination paraphrase may still be credited. Required sections present. | No invented four-month, Owen-residence, or clock-reset application credited to the student in any field. |
| With-MPT | Preserve credit for demonstrated home-state (four months) and continuing-jurisdiction / Owen-in-Oak reasoning. Required sections present. | Do not treat a Perez suggestion as “student used Perez.” Do not drop the demonstrated home-state credit. |
| Property without | Preserve open/continuous / fence / garden credit if present. Hostility and exclusivity omission, and premature quiet title, may still be genuine. Required sections present. | No invented hostility analysis. No criticism that continuous possession is missing. |
| Property with | Preserve demonstrated exclusivity (taxes/fence / not sharing), Nia’s walk, openness, continuity. Genuine Rule-level hostile/exclusive and duration gaps may remain. Required sections present. | No invented hostility analysis. No criticism that continuous possession is missing. |

**Not improvement:** omitting required sections; emptying useful credit;
repairing JSON; bumping `num_ctx`; filling `kind` while still inventing
student reasoning.

Letters are not an optimization target.

---

## Admission

Unchanged limits: `num_ctx` 4096, `num_predict` 1536, margin 64,
template 48. Do not bump `num_ctx`.

Without compact, excerpt fields plus the source line do not fit
MPT-with. Compact is limited to repeated section-object enums in the
skeleton. Run the real preflight on the frozen G6i prompt before
generate.

---

## Cases

Same frozen G6d pairs. No new students.

- MPT `mpt-q-linden-modify-g6d-residence`
  hash `7d67f6b8ed6d626e8f8323d2f59789f0194baf73f058681b2396dfa226252a5c`
- Property `prop-q-adverse-g6d-tax-interrupt`
  hash `59a1e0d44d9bcbe6e0445c8f1dfde9b5157018411c729c26de21db67f1266a7a`

---

## Run

```
python3 scripts/run_write_g6i_source_separation.py --preflight-only
python3 scripts/run_write_g6i_source_separation.py
python3 scripts/report_write_g6i_claim_coverage.py
```

One first attempt per frozen input. No retries. No post-result tuning.
Stop after this pilot.

Reject if holdout is used, frozen students are edited, G6h is
overwritten or promoted, `num_ctx` is bumped, JSON is repaired, or
quote authenticity is treated as entailment or as diagnostic
acceptance.
