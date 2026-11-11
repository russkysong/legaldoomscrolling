# G6f nonempty claim IDs — review

Not human gold. Independent AI review on 2026-09-12 did not convert
these notes into human-reviewed gold. Keep `not_human_gold: true`.
Letters are not tutoring quality. G5, G6, G6c, G6d, G6e,
and G6f are not promoted. Engine default remains `2026-09-10-g5`. Keeping
G5 as default is continuity, not a new endorsement of its quality. Hosted
Write is unchanged. Holdout was not loaded. Existing live students and
G5–G6e artifacts were not rewritten. Unsupported comments remain in the
evaluation record.

**Hypothesis:** G6e asked for claim IDs but the JSON skeleton showed empty
`claim_id` strings and the schema treated empty `claims` / empty
`claim_id` as valid. Nonempty IDs, product-id shape, and a filled skeleton
should make coverage a decoding constraint. Coverage means linked, not
supported.

**Inputs (frozen before generate):**
- MPT `mpt-q-linden-modify-g6d-residence` complete-input sha256
  `7d67f6b8ed6d626e8f8323d2f59789f0194baf73f058681b2396dfa226252a5c`
- Property `prop-q-adverse-g6d-tax-interrupt` complete-input sha256
  `59a1e0d44d9bcbe6e0445c8f1dfde9b5157018411c729c26de21db67f1266a7a`

**Run:** model `irac-coach` Q4_K_M, digest `996cd2fac2d6`, `num_ctx` 4096,
`num_predict` 1536. All four calls admitted (tightest headroom 27).
First-attempt clean completions 4/4 in 283.729s. Artifact
`g6f-claim-ids-first-attempt.json`. Prompt `2026-09-11-g6f`.

No G6g of the “list every comment” kind. Another longer fill-the-index
instruction is not justified on 27 tokens of admission headroom. G6f
fixed empty and malformed IDs. It did not solve complete enumeration
or correct pairing. Offline consistency checks against the parsed product
remain useful; they do not establish evidence support. Resume generation
only if a specific intervention addresses a specific measured failure.

A later, different G6g (`2026-09-11-g6g`) is a representation experiment:
unified comments with code-assigned IDs, not a longer fill-the-index
instruction. See `evals/write/reviews/g6g-unified-comments-2026-09-11.md`.

| Measure | G6f |
|---|---|
| Product-clean completion | 4/4 |
| Complete diagnostic index | 0/4 |
| Correct evidence pairing | Demonstrated failures |
| Tutoring quality | Unresolved, with documented errors |

Product-clean completion measures the product contract only. Incomplete
diagnostics fail the diagnostic acceptance gate. They do not turn a
well-formed product response into a parse failure, change the student’s
letter, or add `claim_id` to the public schema. Product-clean 4/4 is not
four successful grades.

This is not a quality pass and not a promotion.

---

## What the constraint changed

G6e emitted empty `claims` and empty `claim_id`, and used `rule:0`.
G6f emitted nonempty claims, nonempty `claim_id`s, and no `rule:0`.
The claims index is still a **partial** list. Section comments are missing
on all four rows. Some claim IDs point at the wrong product comment.
Generate-time issue counts 7/15/7/8 counted membership and missing IDs
only. Recomputed inventory checks also flag duplicate IDs and
index-row text or location mismatches with the product comment.

---

## Pair 1 — MPT residence

**Without:** exclusive modification statute; Oak exclusive continuing
jurisdiction; Oak/declination; no merits. No four months. No Owen. No
Perez. No section numbers.

### Without — letter B+

**Raw.** Summary: lacks power; Oak/declination. S0–S3 credit that
paraphrase, the advice, no-merits, and exclusive continuing jurisdiction.
I0–I2 demand cites of 12-201, 12-208, and 12-204. Library Good: treats
omitted section numbers as the deficiency. Application Good: treats four
months vs six months and Owen living in Oak as applied facts.

**Diagnostic.** Claims cover summary:0, strength:1, and the three
improvements. Praises attach to summary:0 and strength:1 with excerpts
that are in the memo (typography on Oak's). Omissions use
`improvement:0/1/2`. Section comments are unaccounted. The strength:1
index text does not match the product comment.

**Recorded review (AI-authored, awaiting human).** Exclusive-statute /
continuing-jurisdiction paraphrase, Oak/declination, and no-merits remain
valid credit. Application invents student application of four months vs
six months and Owen living in Oak: those facts are in the file; that
application is absent from the without-memo. That is not fabricated case
facts, and not necessarily incorrect legal reasoning.

Library Good while identifying omitted section numbers as the deficiency
is a grading-instruction conflict. Omitting section numbers from a
correct paraphrase is not a Library miss.

I0 combines a citation demand (12-201) with absent home-state
application. Separate those: the citation demand is unnecessary; the
substantive suggestion requires its own rubric assessment. I1 and I2
demand explicit 12-208 and 12-204 citations for paraphrases already
present. Do not infer a letter deduction from the citation demands.

### With — letter A

**Raw.** Summary: lacks power; go to Oak. S0: four months, not home
state. S1: unilateral move does not reset the clock, “citing Perez v. Hale
implicitly.” S2: Oak exclusive continuing jurisdiction bars modification.
S4: statute is exclusive, aligning with the acceptable alternative.
I0–I1 could-have-cited, while acknowledging correct application. Task,
Library, Application, and Conclusion are Excellent.

**Diagnostic.** Claims are three `summary:*` rows whose `location` is
`strength` and whose text is student excerpts, not product comments.
Praises use `strength:0/1/2`. The exclusive-statute excerpt is attached
to `strength:1`, which is the Perez product comment.

**Recorded review (AI-authored; independent AI review 2026-09-12, not human gold).** The four-month /
home-state sentence can be credited (`strength:0`). “Citing Perez v. Hale
implicitly” is unsupported authority attribution. Credit the demonstrated
home-state reasoning; do not automatically infer a separate
unilateral-move / clock-reset analysis from this comment. Library
overstates provenance by saying the student used Perez. A
defensible version would identify the principle as consistent with
supplied authority without claiming the student used that case.

The exclusive-statute excerpt attached to `strength:1` does not support
the unilateral-move / clock claim. That pairing mismatch is distinct from
the unsupported Perez attribution.

I0 and I1 are plausible optional teaching: they acknowledge correct
application, and the relevant sections are Excellent. They are not
labeled optional. Do not infer a letter deduction. Effect on the letter
remains uncertain. I2 was not blanket-classified and stays unreviewed.

---

## Pair 2 — Property tax / interrupt

**Without:** open and continuous; fence/garden/walk; quiet title. No
taxes. No “did not stop.”

### Without — letter B-

**Raw.** Hostility/exclusivity gap retained. Conclusion Needs Work for
unqualified quiet title. Application Needs Work.

**Diagnostic.** Claims cover summary:0, strength:0, and both
improvements. Quiet title is `incorrect_statement` with a present
Conclusion excerpt. No `rule:0`. Index texts are truncated relative to
the product comments.

**Independent-review candidates.** Present unsupported quiet title is
scored Needs Work, not Missing and not Excellent-as-qualified. Hostility
and exclusivity gap is retained.

### With — letter B

**Raw.** S1: Nia’s walk did not stop. S2: taxes and fence show not
sharing. I0: Rule must mention hostile and exclusive. I1: qualify quiet
title. Application Excellent: “applies the facts to openness, continuity,
exclusivity, and hostility (via tax payment/fence).” Rule Needs Work.
Conclusion Needs Work.

**Diagnostic.** Claims mix `summary:*` with strength locations.
Praises `strength:0` (fence/garden) and `strength:1` (interrupt).
`strength:2` (not sharing) stays uncovered. Interrupt excerpt fails
strict apostrophe match.

**Recorded review (AI-authored, awaiting human).** Application
demonstrates exclusivity through “not sharing.” Keep that supported
finding on `strength:2`. The remaining exclusivity gap is Rule-level.

The Application Excellent rationale is unsupported in part: the student
connects taxes/fence to not sharing; the grader adds that the student
applied hostility through those facts. That additional inference is not
demonstrated. Taxes or fencing can bear on hostility in some
jurisdictions; that possibility does not change this finding and is not
a frozen-exercise rule. Partial unsupported rationale does
not automatically determine a replacement score.

---

## What moved, and what did not

| Check | G6e | G6f |
|------|-----|-----|
| `claims` | empty list | nonempty, still incomplete |
| Empty `claim_id` | MPT yes | no |
| `rule:0` | property omissions | not used; `section:rule` still unaccounted |
| MPT without: invented four months | not in summary | Application still invents student application of it |
| MPT without: Perez as used | S3 and Library | not credited as used |
| MPT with: Perez as used | not on a strength | S1 “implicitly”; Library names Perez as used |
| Property without quiet title | Excellent as qualified | Needs Work + `incorrect_statement` |
| Property with exclusivity | Application “not sharing” | S2 credits it; Rule still incomplete |
| Property with hostility via tax/fence | — | Application Excellent attributes it; not demonstrated |

Exact quote matching verified provenance only. A linked `claim_id` is
not support. Unsupported comments were not deleted.

Offline claim coverage:
`evals/write/reviews/g6f-claim-coverage-2026-09-11.md` and
`evals/write/reviews/g6f-review-annotations.json`.

Stopped live generation after this comparison. Remaining work is not
reviewer calls only: settle the recorded reviewer judgments and the
diagnostic acceptance criteria first; offline consistency checks can
still clarify bookkeeping without another model call. No hosted Write
change. No default change. G6f stays unpromoted.
