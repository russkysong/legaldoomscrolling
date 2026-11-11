# G6g unified comments — review

Not human gold. Independent AI review on 2026-09-12 did not convert
these notes into human-reviewed gold. Keep `not_human_gold: true`.
Letters are not tutoring quality. G5, G6, G6c, G6d, G6e,
G6f, and G6g are not promoted. Engine default remains `2026-09-10-g5`.
Keeping G5 as default is continuity, not a new endorsement of its quality.
Hosted Write is unchanged. Holdout was not loaded. Existing live students
and G5–G6f artifacts were not rewritten. Unsupported comments remain in
the evaluation record.

This is not the “list every comment” follow-on rejected in the G6f
review. It is a representation experiment: one comment list, evidence
adjacent, IDs assigned in code, text projected into unchanged Write JSON.

**Hypothesis:** G6f’s model-generated `diagnostic_evidence.claims` index
was partial and sometimes pointed at the wrong comment. Removing that
duplicate index should make coverage a code projection, not a second
model list. Coverage means linked, not supported.

**Inputs (frozen before generate):**
- MPT `mpt-q-linden-modify-g6d-residence` complete-input sha256
  `7d67f6b8ed6d626e8f8323d2f59789f0194baf73f058681b2396dfa226252a5c`
- Property `prop-q-adverse-g6d-tax-interrupt` complete-input sha256
  `59a1e0d44d9bcbe6e0445c8f1dfde9b5157018411c729c26de21db67f1266a7a`

**Run:** model `irac-coach` Q4_K_M, digest `996cd2fac2d6`, `num_ctx` 4096,
`num_predict` 1536. All four calls admitted (tightest headroom 118).
First-attempt product-clean completions 0/4 in 167.46s. Complete
structural attachment 0/4. Artifact
`g6g-unified-comments-first-attempt.json`. Prompt `2026-09-11-g6g`.

| Measure | G6g |
|---|---|
| Product-clean completion | 0/4 |
| Complete structural attachment | 0/4 |
| Complete diagnostic index vs projected product | 4/4 |
| Correct evidence pairing | Index-product drift absent by construction |
| Tutoring quality | Unresolved, with documented errors |

Product-clean completion measures the product contract only. Missing
required sections fail that contract and the structural gate. They do
not mean the unified JSON failed to parse, and they do not add
`claim_id` to the public schema. A complete index of a thin projected
product is not four successful grades.

This is not a quality pass and not a promotion.

---

## What the constraint changed

G6f emitted product comments plus a second claims index. G6g emitted
`{letter, comments}` only. No row emitted a separate `feedback` object
or a `claims` list. No row emitted `slot: "section"`. Code still
assigned IDs to whatever comments existed. Prompt-only “include
sections” was not enough.

Praise objects often carry leftover `kind: "absence"`. Projection
ignores kind on praises.

Coverage still splits the summary into sentences. Without-MPT
`summary:1` is in the code-built index but has no attached praise,
because the praise sits on `summary:0` with the full paragraph. That is
not a second model-generated claims list.

---

## Pair 1 — MPT residence

**Without:** exclusive modification statute; Oak exclusive continuing
jurisdiction; Oak/declination; no merits. No four months. No Owen. No
Perez. No section numbers.

### Without — letter A, product-clean false

**Raw.** Summary praise: exclusive-statute paragraph. Strength praise:
return to Oak / skip drinking. Improvement criticism: “None identified.”
No section comments.

**Recorded review (AI-authored; independent AI review 2026-09-12, not human gold).** Exclusive-modification
paraphrase is in the without-memo and can be credited. This row does
**not** invent four months or Owen living in Oak. It also does **not**
criticize that genuine home-state application gap. Distinguish “home-state
analysis is absent” from “its absence requires a deduction.” The
acceptable alternative remains effective. Any mandatory additional
analysis needs explicit rubric support. “None identified.”
is not a justified improvement; an empty improvements array would match
the instructions. G6f’s invented Application cannot be compared on this
row because Application was not emitted.

### With — letter A, product-clean false

**Raw.** Summary: lacks power; return to Oak. S0 exclusive-statute
(excerpt is the exclusive paragraph). S1 four-month home-state (exact
excerpt). S2 Owen still lives in Oak (exact excerpt). S3 do not reach
drinking (exact excerpt). I0: citing 12-204 and 12-208 would strengthen,
while acknowledging paraphrase is permitted. Perez is not named.

**Recorded review (AI-authored, awaiting human).** The exclusive-statute
excerpt sits on the exclusive-statute strength. That is local pairing,
not G6f’s mismatch of that excerpt onto a Perez comment. Four-month
paraphrase credit can stand. G6f’s “citing Perez implicitly” /
Library “used Perez” did not recur. The citation improvement is
formatting, not a required correction. Effect on the letter is uncertain
because there are no section scores.

---

## Pair 2 — Property tax / interrupt

**Without:** open and continuous; fence/garden/walk; quiet title. No
taxes. No “did not stop.” No hostile. No exclusive.

### Without — letter B-, product-clean false

**Raw.** Summary: identified adverse possession. Strength: open and
continuous on fence/garden/walk. I0 mixes omitted hostile/exclusive with
too-definitive quiet title. Empty excerpt. `required_reasoning` mentions
fencing/taxes.

**Recorded review (AI-authored; independent AI review 2026-09-12, not human gold).** Hostility and
exclusivity omission can still be a genuine gap. Quiet title is bundled
into the same improvement. Taxes exist in the file. Suggesting tax
analysis from the file is not fabricating facts, and it is not praise
attributing tax analysis to the student. Whether requiring that analysis
is justified is a separate question.

### With — letter B, product-clean false

**Raw.** Summary: issue identified. S0: “applies the concept of hostility
and exclusivity” through tax payments and fencing / not sharing. Excerpt
is the exclusivity sentence. I0 Rule incomplete. I1 premature quiet
title.

**Recorded review (AI-authored, awaiting human).** Application
demonstrates exclusivity through “not sharing.” Keep that as distinct
from hostility. The grader adds hostility through those facts. The
attached excerpt is provenance for exclusivity, not support for
hostility. No Application section was emitted, so this sits on
`strength:0`. The remaining exclusivity/hostility gap on Rule is
separate. This does not decide whether taxes or fencing could bear on
hostility under some jurisdiction.

---

## Targets

| Target | G6f | G6g first attempt |
|------|-----|-------------------|
| Absent-residence invented student application | Application invents four months / Owen in Oak | Did not invent; also did not criticize the genuine gap; Application slot missing |
| Perez pairing of exclusive-statute excerpt onto a different comment | Exclusive excerpt on Perez `strength:1` | No Perez comment; exclusive excerpt on exclusive strength |
| Hostility attribution | Application Excellent via tax/fence | Same attribution on `strength:0` with exclusivity excerpt |

Exact quote matching verified provenance only. A linked `claim_id` is
not support. Unsupported comments were not deleted.

Offline claim coverage:
`evals/write/reviews/g6g-claim-coverage-2026-09-11.md` and
`evals/write/reviews/g6g-review-annotations.json`.

Do not overwrite this first attempt. Do not promote G6g. A later
generate is justified only if a specific mechanism requires known
section slots. No hosted Write change. No default change.
