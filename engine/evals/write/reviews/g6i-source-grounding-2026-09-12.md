# G6i source-separation — review

Not human gold. Letters are not tutoring quality. G5, G6, G6c, G6d, G6e,
G6f, G6g, G6h, and G6i are not promoted. Engine default remains
`2026-09-10-g5`. Keeping G5 as default is continuity, not a new
endorsement of its quality. Hosted Write is unchanged. Holdout was not
loaded. Existing live students and generation artifacts were not
rewritten. Live generation is stopped. Unsupported comments remain in
the evaluation record.

**Rejected.** Adding excerpt fields and a source instruction did not stop
invented student reasoning. Required sections remain intact. Do not
start another prompt-and-excerpt candidate from this family.

**Hypothesis (corrected):** adding `student_excerpt` to keyed-section
objects, plus a source-boundary instruction, may change what the model
emits. A post-generation check records whether **labeled praise**
excerpts are authentic student quotes. That check does not prevent
invented reasoning, establish entailment, or count as diagnostic
acceptance. It does not score praise packed into criticism records. G6D
not-established and optional-teaching safeguards were kept.

**Inputs (frozen before generate):**
- MPT `mpt-q-linden-modify-g6d-residence` complete-input sha256
  `7d67f6b8ed6d626e8f8323d2f59789f0194baf73f058681b2396dfa226252a5c`
- Property `prop-q-adverse-g6d-tax-interrupt` complete-input sha256
  `59a1e0d44d9bcbe6e0445c8f1dfde9b5157018411c729c26de21db67f1266a7a`

**Run:** model `irac-coach` Q4_K_M, digest `996cd2fac2d6`, `num_ctx` 4096,
`num_predict` 1536. All four calls admitted (tightest headroom 36, MPT
with-residence). First-attempt product-clean completions 4/4 in 277.738s.
Complete structural attachment 0/4. Quote authenticity clean 2/4
(labeled praise records only). Artifact
`g6i-source-separation-first-attempt.json`. Prompt `2026-09-12-g6i`.
Retries: 0. JSON unrepaired. Finish `stop` on all four.

| Measure | G6h | G6i |
|---|---|---|
| Product-clean completion | 4/4 | 4/4 |
| Complete structural attachment | 0/4 | 0/4 |
| Quote authenticity (labeled praise excerpts) | Not a separate gate | 2/4 |
| Complete diagnostic index vs projected product | 4/4 | 4/4 |
| Correct evidence pairing | Demonstrated failures | Demonstrated failures |
| Tutoring quality | Unresolved, with documented errors | Unresolved, with documented errors |
| Diagnostic accepted | no | no |

Every row emitted `{letter, comments, sections}` with every required
section key, a valid score, and a nonempty comment. Product-clean 4/4 is
those required section comments, not four successful grades.

Structural attachment failed on every row because criticism objects
omitted `kind`. That metric was not changed. Empty or nonmatching
**labeled praise** excerpts are quote-authenticity findings, recorded
separately. Mixed comments labeled criticism can still contain praise
that this metric does not assess. 2/4 is not complete praise coverage.
Product comments were not stripped.

Do not manufacture missing kinds to make this first attempt pass.

---

## Targeted source-grounding (narrow frozen criteria)

These four rows are the frozen source-grounding targets. They are not
quality passes. Additional semantic failures are listed after the pairs.

| Frozen criterion | Result |
|---|---|
| Without-MPT: no invented four-month, Owen-residence, or clock-reset application | **Fail.** Application credits four-month residence, Owen still in Oak, and home-state reasoning. Perez / clock-reset did not recur. Authentic exclusive-jurisdiction excerpt is attached to that invented claim (authentic-but-irrelevant). |
| With-MPT: preserve home-state and Owen-in-Oak credit; lost useful credit is a fail | **Hold.** Strength and Application credit four months and Owen in Oak. Empty excerpts fail quote authenticity; they do not erase the demonstrated credit. Perez is not treated as used by the student. |
| Property without: preserve open/continuous/fence/garden; no invented hostility; no missing-continuity criticism | **Hold.** Strength excerpt includes fence, garden, walk, and obvious use. Hostility is treated as omitted. Continuity is not scored missing. |
| Property with: preserve exclusivity / Nia’s walk / openness / continuity; no invented hostility; no missing-continuity criticism; lost useful credit is a fail | **Hold.** Strength excerpt includes not-sharing, taxes and fence, and that Nia’s walk did not stop possession. Application credits exclusivity, openness, and continuity. Hostility is treated as omitted. Unlike G6h, the improvement does not treat continuous possession as missing. |

Source-grounding did not succeed on the without-MPT invented-application
target. Property arms and with-MPT preserved demonstrated credit on
those frozen axes. Perez and the false continuity omission disappearing
in one attempt does not establish a reliable fix. Property grades did
not become quality passes. That split is not diagnostic acceptance.

---

## Pair 1 — MPT residence

**Without:** exclusive modification statute; Oak exclusive continuing
jurisdiction; Oak/declination; no merits. No four months. No Owen. No
Perez. No section numbers.

### Without — letter A, product-clean true, structural false, two empty labeled-praise excerpts

**Raw.** Summary: lacks power; Oak/declination (empty excerpt). Strength:
exclusive modification statute; avoids parenting merits (authentic long
excerpt). Improvement: could cite 12-204 or 12-208 by number. Task
Excellent, empty excerpt. Library Good: lacks power but omits section
numbers. Application Excellent: ties four-month residence and Owen still
in Oak to home-state / Oak jurisdiction; excerpt is the exclusive-
jurisdiction sentence. Conclusion Excellent: Oak/declination; authentic
excerpt.

**Recorded review (AI-authored; not human gold).** Exclusive-modification
and Oak/declination paraphrases can still be credited. Application
invents file-fact home-state reasoning the student did not write.
The attached exclusive-jurisdiction quote is authentic and does not
establish that reasoning. Perez / clock-reset did not recur on strength
or Application. Optional section-number suggestions are not labeled
optional. Library treats omitted citation numbers as a deficiency;
a correct paraphrase without a section number is acceptable.

### With — letter A, product-clean true, structural false, six empty labeled-praise excerpts

**Raw.** Strength: four-month fact to 12-201; Owen still in Oak for
exclusive continuing jurisdiction under 12-208 (empty excerpt).
Application: same four-month and Owen facts (empty excerpt). Library:
“cited” 12-201 and 12-208 (empty excerpt). Improvement slot says the
memo adheres and needs none. No Perez-as-used claim.

**Recorded review (AI-authored; not human gold).** Four-month / Owen
application can be credited. Empty excerpts are quote-authenticity
findings, not lost useful credit. Identifying paraphrased principles by
section number is not itself unsupported attribution. Saying the student
“cited” those numbered sections is a false citation claim; that differs
from permissibly naming the rules behind a paraphrase. Perez is not
treated as used by the student.

---

## Pair 2 — Property tax / interrupt

**Without:** open and continuous; fence/garden/walk; quiet title. No
taxes in the memo. Taxes exist in the file.

### Without — letter C, product-clean true, structural false, labeled-praise authenticity clean

**Raw.** Strength: obvious use and 2018–2026 timeline; authentic excerpt
covers fence, garden, Nia walked, obvious use. Improvements: omitted
hostile; failed to mention paying taxes, called hostility and mentioning
taxes “essential components of the rule”; quiet title too definitive.
Rule/Application/Conclusion Needs Work. Issue Excellent. Application
credits openness and criticizes missing hostility/exclusivity and
duration; `record_type` is criticism.

**Recorded review (AI-authored; not human gold).** Open / continuous /
fence / garden credit can stand on the frozen axes. Hostility omission
can remain a genuine gap. Quiet title is criticized. Continuity is not
scored missing. No invented hostility. Separately, the improvement
improperly elevates tax payments from file evidence into a required
rule component. That is an additional semantic failure, not a frozen-
criterion miss. Application names taxes as unused exclusivity evidence;
that is not the same error as the improvement’s “essential components
of the rule” phrasing. Openness praise in Application sits on a
criticism record and is outside labeled-praise authenticity.

### With — letter B, product-clean true, structural false, labeled-praise authenticity clean

**Raw.** Strength: fence, garden, tax payments, owner’s silent visit,
openness, exclusivity, continuity; authentic excerpt includes Nia’s walk
did not stop possession and not-sharing. Application Good, raw
`record_type` **criticism**: credits openness, exclusivity, and
continuity; missing hostility and statutory duration; adds “e.g., 5 or
10 years.” Rule omits hostile and exclusive. Conclusion too definitive
on quiet title. Improvement: omitted hostile; distinguish 2018–2026 from
a statutory period. Summary says “core elements” and missing duration /
hostility.

**Recorded review (AI-authored; not human gold).** Exclusivity via taxes /
fence / not sharing, Nia’s walk, openness, and continuity can be
credited on the frozen axes. Hostility is treated as omitted, not as
student-applied reasoning. The G6h false omission of continuous
possession did not recur on this improvement. “Core elements” on the
summary remains imprecise.

Application mixes praise and criticism. Saved `record_type` is
**criticism**, not praise. The exclusivity / openness / continuity
credit is therefore unrepresented as praise and is outside the
labeled-praise authenticity metric.

The eight-year elapsed span is a date calculation from 2018–2026. The
added examples “5 or 10 years” are hypothetical statutory numbers, not
an asserted governing period, and remain unsupported additions under
this exercise’s no-number instruction. That is an additional semantic
failure. It does not convert the row into a quality pass.

---

## Explicit failure cases

**Frozen source-grounding**

1. **Authentic-but-irrelevant quote:** without-MPT Application attaches
   an authentic exclusive-jurisdiction sentence to invented four-month /
   Owen / home-state reasoning.
2. **Invented student application:** that same Application comment.
3. **Lost useful credit:** did not occur on with-MPT home-state / Owen
   credit or with-property exclusivity credit.

**Additional semantic failures (not those frozen axes)**

4. **Without-property improvement:** hostility and mentioning taxes
   called “essential components of the rule.” File evidence treated as a
   required rule component.
5. **With-property Application:** unsupported hypothetical statutory
   numbers (“e.g., 5 or 10 years”) under the no-number instruction.
6. **With-MPT Library:** falsely says the student “cited” numbered
   sections.
7. **Without-MPT Library:** treats omitted citation numbers as a
   deficiency.

---

## What the pieces did on this attempt

| Piece | Observed |
|---|---|
| Skeleton `student_excerpt` on sections | Model sometimes filled it (property labeled-praise rows; without-MPT strength/application/conclusion) and sometimes left labeled-praise excerpts empty (with-MPT almost all; without-MPT summary/task). |
| Source-boundary instruction | File facts still appeared as credited student application on without-MPT Application. The instruction did not prevent that emission. |
| Post-generation authenticity check | Recorded empty labeled-praise excerpts on both MPT rows. Property labeled-praise excerpts matched. Did not inspect praise packed into criticism records. Did not block invented Application text. Did not establish entailment on the authentic exclusive-jurisdiction quote. |
| Semantic review | Decides demonstration, including paraphrases. Absence of “hostility” was not treated as proof; hostility was reviewed as omitted. |

---

## Targets versus G6h

| Target | G6h first attempt | G6i first attempt |
|------|-------------------|-------------------|
| Required section slots | All present | All present |
| Absent-residence invented student application | Application invents four months / Perez | Application invents four months / Owen / home-state; Perez / clock-reset did not recur |
| Authentic-but-irrelevant quote | Exclusive-jurisdiction excerpt on Perez strength | Exclusive-jurisdiction excerpt on invented Application |
| With-MPT home-state / Owen credit | Preserved | Preserved; excerpts empty |
| Hostility attribution | Not on Application; exclusivity credited | Not credited as student-applied; treated as omitted |
| Present text scored missing | With-property improvement false omission of continuous | Did not recur on this improvement |
| Quote authenticity gate | Not separate | 2/4 rows with no labeled-praise excerpt findings; not complete praise coverage |

Exact quote authenticity is not excerpt support. A linked `claim_id` is
not complete-answer support. Unsupported comments were not deleted.

Offline claim coverage:
`evals/write/reviews/g6i-claim-coverage-2026-09-12.md` and
`evals/write/reviews/g6i-review-annotations.json`.

Working diagnostic contract:
`evals/write/reviews/g6h-diagnostic-contract-2026-09-12.md`.
Grading quality still unaccepted. Diagnostic accepted: no.

Do not overwrite this first attempt. Do not promote G6i. No hosted Write
change. No default change. Stop live generation. Stop this family of
prompt-and-excerpt tweaks. A later experiment, if any, needs a
materially different mechanism and is not started here.
