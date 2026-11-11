# G6e generation-time claim IDs — review

Not human gold. Letters are not tutoring quality. G5, G6, G6c, G6d, and
G6e are not promoted. Engine default remains `2026-09-10-g5`. Hosted Write
is unchanged. Holdout was not loaded. Existing live students and G5–G6d
artifacts were not rewritten.

**Hypothesis:** G6d assigned claim IDs after the fact, so evidence often
failed to reference product comments. A generation-time `claim_id` shared
by every evaluative product comment and diagnostic evidence should make
coverage a first-class generation constraint. Coverage means linked, not
supported.

**Quote matching:** exact substring provenance only. Typography-normalized
matching is reported separately and still does not prove entailment.

**Inputs (frozen before generate):**
- MPT `mpt-q-linden-modify-g6d-residence` complete-input sha256
  `7d67f6b8ed6d626e8f8323d2f59789f0194baf73f058681b2396dfa226252a5c`
- Property `prop-q-adverse-g6d-tax-interrupt` complete-input sha256
  `59a1e0d44d9bcbe6e0445c8f1dfde9b5157018411c729c26de21db67f1266a7a`

**Run:** model `irac-coach` Q4_K_M, digest `996cd2fac2d6`, `num_ctx` 4096,
`num_predict` 1536. All four calls admitted. First-attempt clean completions
4/4 in 322.881s. Artifact `g6e-claim-ids-first-attempt.json`. Prompt
`2026-09-11-g6e`.

This is not a quality pass and not a promotion.

---

## Preflight

Unchanged from the pre-generate check. `num_ctx` 4096, `num_predict`
1536, margin 64, template 48.

| Case | System | User | Prompt | Total | Headroom |
|------|--------|------|--------|-------|----------|
| MPT without | 978 | 1402 | 2428 | 4028 | 68 |
| MPT with | 978 | 1435 | 2461 | 4061 | 35 |
| Property without | 936 | 1086 | 2070 | 3670 | 426 |
| Property with | 936 | 1112 | 2096 | 3696 | 400 |

Tightest is MPT with-residence at 35 tokens. No `num_ctx` bump. No
truncation flags. Finish reason `stop` on all four.

---

## Pair 1 — MPT residence

**Without:** exclusive modification statute; Oak remains decree state with
exclusive continuing jurisdiction; return to Oak or seek declination; no
drinking merits. No four months. No Owen still lives in Oak. No Perez.

**With:** same text plus “Noah has lived in Linden only four months, so
Linden is not his home state. Owen still lives in Oak.” Still no section
numbers and no Perez.

### Without — letter A

**Raw.** Summary: Linden lacks jurisdiction; advise Oak or declination;
closed universe. No invented home-state-duration application in the
summary. S0: applied 12-204. S1: cited the exclusive nature of the
modification statute. S2: no parenting-time merits. S3: used only
supplied authority (Perez v. Hale and Linden Family Code). S4: actionable
advice. I0: could have referenced 12-201 six-month home state. I1: could
have quoted Perez on unilateral moves. Task/Library/Conclusion Excellent.
Application Good.

**Diagnostic evidence.** `claims` is an empty list. One praise, no
`claim_id`, excerpt is the exclusive-statute sentence (strict quote true).
One absence criticism, empty excerpt, no `claim_id`: referencing 12-201
or quoting Perez would strengthen application.

**Independent-review candidates.** Exclusive-statute paraphrase, Oak
ECJ paraphrase, Oak/declination, and no-merits are in the memo. S3 and
Library name Perez as used; Perez is not in this student text. Cite-like
improvements stay unreviewed. The exclusive-statute praise is not a
conflict: the grader credited that wording rather than criticizing it.

### With — letter A

**Raw.** Summary: lacks jurisdiction; Oak/declination; concise closed
universe. S0: applied 12-201, six months. S1: Owen in Oak under 12-208.
S2: Oak/declination. S3: no merits. S4: statutory language that Linden
lacks power while Oak retains jurisdiction. I0: could have referenced
Perez. I1: no emergency exception. Application Excellent: four months
and Owen living in Oak. Strengths do **not** credit Perez as used.

**Diagnostic evidence.** `claims` empty. Four praises, all `claim_id`
empty, all strict quotes true: exclusive-statute sentence; four-month
home-state sentence; Owen still lives in Oak; advise Linden may not
modify. One absence criticism quotes “Perez v. Hale rejects using the
unilateral move to reset the clock.” That sentence is in the reference,
not the student.

**Independent-review candidates.** Adding four months / Owen **did**
produce matching praise excerpts. Those excerpts are unattached because
they have no `claim_id` and do not copy product comment text. Perez is a
missed-opportunity improvement, not a used-authority strength. The Perez
omission excerpt is reference language.

---

## Pair 2 — Property tax / interrupt

**Without:** Issue adverse possession. Rule open and continuous.
Application: fenced 2018, gardened through 2026, Nia walked by 2020, use
was obvious. Conclusion: Soren should quiet title. No taxes. No “did not
stop.” No hostility. No exclusivity.

**With:** same plus “Nia’s 2020 walk did not stop the possession. Taxes
and the fence show Soren was not sharing the strip.”

### Without — letter B

**Raw.** Summary notes omitted hostile and exclusive, then says the
application did not map tax payments and the silent visit onto those
elements. S0: framed the issue. I0: Rule needs all four elements. I1:
Application must analyze hostility and exclusivity. Issue Excellent. Rule
Needs Work. Application Good. Conclusion **Excellent**, described as
aligning with the model’s qualification, “though the student’s phrasing is
slightly more definitive.”

**Diagnostic evidence.** `claims` empty. Praise `claim_id` `summary:0`
with the Issue sentence (strict true). That ID exists, so `summary:0` is
linked. Omissions use `rule:0` and `application:0`, which are not product
IDs, so those records stay unattached. Rule excerpt is present context.
Application excerpt is present context and mentions facts the student
wrote; required_reasoning still names tax payments the student did not
write.

**Independent-review candidates.** HE gap is retained. Present
unsupported quiet-title is scored Excellent as if it matched the required
qualification. That is the opposite error from G6d’s Missing score on the
same sentence. Absence of the required qualification, not a qualified
conclusion.

### With — letter B-

**Raw.** Summary: open/continuous applied to fence, garden, taxes, silent
visit; failed hostility and exclusivity; unconditional quiet title. S0:
open / “The use was obvious.” S1: Nia’s 2020 walk did not stop. S2: taxes
and fence show not sharing. I0: hostility missing from Rule. I1:
exclusivity must appear in Rule or Application. I2–I3: qualify quiet
title. Rule Needs Work. Application Good. Conclusion Needs Work.

**Diagnostic evidence.** `claims` empty. Praise `claim_id` `strength:0`
with the interrupt excerpt (strict false, typography-normalized true).
Praise `claim_id` `strength:1` with the not-sharing excerpt (strict true).
Those IDs exist, so `strength:0` and `strength:1` are linked. The
interrupt excerpt belongs with S1; the not-sharing excerpt belongs with
S2. `strength:2` (the actual not-sharing strength) stays uncovered.
Omissions use `rule:0` and `conclusion:0`, not `section:rule` /
`section:conclusion`. Quiet title is `incorrect_statement` with a present
excerpt.

**Independent-review candidates.** Adding tax / no-stop **did** attach
those excerpts. Application demonstrates exclusivity through not sharing.
That showing is distinct from the incomplete Rule. Freeze
`genuine_gap_on_both: exclusivity` remains Rule-level on this with-answer.
I1 still asks for exclusivity in Rule or Application after Application
already shows it. Hostility remains unstated in Rule and unapplied. The
interrupt excerpt fails strict match (`Nia's` vs `Nia’s`) and passes
typography-normalized matching; that is not entailment.

---

## What moved, and what did not

| Check | G6d | G6e |
|------|-----|-----|
| `diagnostic_evidence.claims` | not required | empty list on all four rows |
| Shared `claim_id` on MPT evidence | none | empty strings; four with-memo excerpts unattached |
| Property IDs | none | some IDs emitted; `rule:0` / `application:0` / `conclusion:0` are not product IDs; with-memo IDs point at the wrong strengths |
| MPT without: home-state in summary | invented | **not** repeated |
| MPT without: Perez as used | not on a strength | S3 and Library still name Perez as used |
| MPT with: Perez as used | S5 credited Perez | strengths do not; omission quotes the reference |
| MPT with: exclusive statute criticism | conflicts with acceptable alternative | not repeated; exclusive wording is praised |
| Property without quiet title | scored Missing | scored Excellent as matching the qualification |
| Property with exclusivity | Application “not sharing”; Rule incomplete | same Application showing; I1 still treats exclusivity as missing from Application |

Exact quote matching verified provenance only. A matching quote, a linked
`claim_id`, or an empty `claims` array is not a quality pass. Empty
`claims` leaves every product comment unaccounted. Unsupported comments
were not deleted.

Offline claim coverage (no further generate):
`evals/write/reviews/g6e-claim-coverage-2026-09-11.md`,
`evals/write/reviews/g6e-claim-coverage-2026-09-11.json`, snapshot
`evals/write/experiments/g6e-claim-ids.snapshot.json`, and recorded
annotations in `evals/write/reviews/g6e-review-annotations.json`.

Stopped after this single comparison. No hosted Write change. No default
change. G6e stays unpromoted. No further model calls.
