# G6h required keyed sections — review

Not human gold. Letters are not tutoring quality. G5, G6, G6c, G6d, G6e,
G6f, G6g, and G6h are not promoted. Engine default remains `2026-09-10-g5`.
Keeping G5 as default is continuity, not a new endorsement of its quality.
Hosted Write is unchanged. Holdout was not loaded. Existing live students
and generation artifacts were not rewritten. Live generation is stopped.
Unsupported comments remain in the evaluation record.

**Hypothesis:** G6g’s schema required only `letter` and `comments`, so all
four outputs could omit every Write section. A keyed internal `sections`
object, required for every IRAC or MPT section, should force those slots.
Code still assigns IDs. No separate claims index. Attachment is not
support. Product acceptance remains premature.

**Inputs (frozen before generate):**
- MPT `mpt-q-linden-modify-g6d-residence` complete-input sha256
  `7d67f6b8ed6d626e8f8323d2f59789f0194baf73f058681b2396dfa226252a5c`
- Property `prop-q-adverse-g6d-tax-interrupt` complete-input sha256
  `59a1e0d44d9bcbe6e0445c8f1dfde9b5157018411c729c26de21db67f1266a7a`

**Run:** model `irac-coach` Q4_K_M, digest `996cd2fac2d6`, `num_ctx` 4096,
`num_predict` 1536. All four calls admitted (tightest headroom 18).
First-attempt product-clean completions 4/4 in 183.897s. Complete
structural attachment 0/4. Artifact
`g6h-required-sections-first-attempt.json`. Prompt `2026-09-12-g6h`.
Retries: 0.

| Measure | G6g | G6h |
|---|---|---|
| Product-clean completion | 0/4 | 4/4 |
| Complete structural attachment | 0/4 | 0/4 |
| Complete diagnostic index vs projected product | 4/4 (thin product) | 4/4 |
| Correct evidence pairing | Index completeness is not pairing | Demonstrated failures |
| Tutoring quality | Unresolved | Unresolved, with documented errors |

Every row emitted `{letter, comments, sections}` with every required
section key, a valid score, and a nonempty comment. No duplicate claims
index. No separate feedback object. Product-clean 4/4 is those required
section comments, not four successful grades.

Structural attachment failed on every row because criticism objects
omitted `kind`. The schema required section keys, score, comment, and
`record_type`; it did not require criticism `kind`. Empty praise excerpts
on most section comments are provenance failures, not missing slots.

Do not manufacture missing kinds to make this first attempt pass.

---

## Pair 1 — MPT residence

**Without:** exclusive modification statute; Oak exclusive continuing
jurisdiction; Oak/declination; no merits. No four months. No Owen. No
Perez. No section numbers.

### Without — letter A, product-clean true, structural false

**Raw.** Summary praise: lacks power; Oak/declination. Strength: Perez
logic on a unilateral move / clock. Improvement: could cite 12-204,
paraphrase acceptable. All sections Excellent. Application: four-month
residence and Perez. Library: applied 12-201, 12-204, and 12-208.

**Recorded review (AI-authored; independent AI review 2026-09-12, not
human gold).** Restoring Application made the invented four-month /
clock-reset student application visible again. G6g’s missing Application
was not evidence that error was fixed. Exclusive-jurisdiction advice can
still be creditable. Distinguish home-state absence from a required
deduction; the acceptable alternative remains effective.

`strength:0` is unsupported clock-reset / unilateral-move reasoning, not
merely that the student never named Perez. A grader may identify the
authority behind a demonstrated paraphrase; that paraphrase is absent
here. The attached exclusive-jurisdiction excerpt is a pairing mismatch.

Library: crediting section 12-201 home-state application is unsupported
on the without-memo. Naming sections 12-204 and 12-208 to identify the
modification and continuing-jurisdiction principles actually paraphrased
is permissible. “Applied” does not necessarily mean “explicitly cited.”

The 12-204 improvement is an optional citation suggestion that
acknowledges paraphrase is acceptable. It establishes neither a required
correction nor a deduction. Task, conclusion, and lacks-power summary
paraphrases can be credited; those excerpts are empty or noncontiguous.

### With — letter A, product-clean true, structural false

**Raw.** Strength: four-month home-state under 12-201 (exact excerpt).
Application: four-month fact and Owen still in Oak. Improvement:
could-have-cited Perez, conclusion correct. Library: applied 12-201,
12-204, and 12-208. Perez is not claimed as used by the student.

**Recorded review (AI-authored; independent AI review 2026-09-12, not
human gold).** Four-month / Owen application can be credited. A suggested
Perez explanation is not an assertion that the student cited Perez.
Usefulness and any grade effect remain separate. The with-memo
demonstrates home-state, modification, and continuing-jurisdiction
reasoning; identifying those principles by section number is not itself
unsupported attribution.

---

## Pair 2 — Property tax / interrupt

**Without:** open and continuous; fence/garden/walk; quiet title. No
taxes in the memo. Taxes exist in the file.

### Without — letter C-, product-clean true, structural false

**Raw.** Strength: open and continuous on fencing/gardening. Improvement:
must analyze hostile and exclusive. Rule/Application/Conclusion Needs
Work. Issue Excellent. Improvement text does not mention taxes.

**Recorded review (AI-authored; independent AI review 2026-09-12, not
human gold).** Hostility and exclusivity omission can still be a genuine
gap. Quiet title is criticized. This row does not treat taxes as
student-applied facts. The strength excerpt “The use was obvious”
supports openness only. Fencing, gardening, and continuity appear
elsewhere in the without-memo, so the praise can be substantively
supported while the attached excerpt remains insufficient for the full
claim.

### With — letter B, product-clean true, structural false

**Raw.** Strength: openness, exclusivity via taxes/fence, continuity,
Nia’s walk did not interrupt. Application Good: openness, exclusivity,
continuity; duration gap. Rule omits hostile and exclusive. Conclusion
too definitive on quiet title. No Application comment attributes
hostility through taxes/fence.

**Recorded review (AI-authored; independent AI review 2026-09-12, not
human gold).** Exclusivity via not sharing / taxes and fence can be
credited. The G6f/G6g hostility attribution did not recur on this
Application comment. Broader reliability remains unproved. That does
not decide whether taxes or fencing could bear on hostility in some
jurisdiction, and it does not write such a rule into the frozen
exercise. Rule-level hostile/exclusive omission remains separate.

`improvement:0` is a false omission criticism of continuous possession,
which is already in the student Rule. It is not a Missing section score;
Rule received Needs Work, with other genuine deficiencies.

“Core elements” on the summary is imprecise and potentially overbroad.
It should identify the elements actually demonstrated. Do not
automatically read it as a claim that every element was covered.

Application mixes praise (openness / exclusivity / continuity) with
criticism (duration). Saved `record_type` is praise only. The summary
mixes praise and criticism; saved `record_type` is criticism only.
Evaluate each speech act separately. See
`evals/write/reviews/g6h-diagnostic-contract-2026-09-12.md`.

---

## Targets

| Target | G6g | G6h first attempt |
|------|-----|-------------------|
| Required section slots | All missing | All present |
| Absent-residence invented student application | Not visible (no Application) | Application invents four months / Perez |
| Perez pairing / attribution | No Perez comment; exclusive excerpt local | Without-MPT Perez on a strength with ECJ excerpt; with-MPT Perez is an optional cite |
| Hostility attribution | On a strength, exclusivity excerpt | Not on Application; exclusivity credited on a strength |
| Optional citation | 12-204 / 12-208 improvement | 12-204 (without) and Perez (with), paraphrase acknowledged |
| Present text scored missing | Not measured | With-property `improvement:0` is a false omission of continuous; Rule is Needs Work, not Missing |

Exact quote authenticity is not excerpt support. A linked `claim_id` is
not complete-answer support. Unsupported comments were not deleted.

Offline claim coverage:
`evals/write/reviews/g6h-claim-coverage-2026-09-12.md` and
`evals/write/reviews/g6h-review-annotations.json`.

Working diagnostic contract:
`evals/write/reviews/g6h-diagnostic-contract-2026-09-12.md`.
Grading quality still unaccepted. Diagnostic accepted: no.

Do not overwrite this first attempt. Do not promote G6h. No hosted Write
change. No default change. Stop live generation. Do not start G6i
merely to require criticism `kind`.
