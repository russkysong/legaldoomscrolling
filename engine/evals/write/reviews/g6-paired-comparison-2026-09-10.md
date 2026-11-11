# G6 paired comparison — claim-by-claim review

Not human gold. Letters are not tutoring quality. Neither prompt is promoted.
Engine default remains `2026-09-10-g5`. Hosted Write is unchanged. Holdout was
not loaded. Historical `g5-dev-first-attempt` property grades were not the
property-v3 baseline.

**Hypothesis:** Score consequence follows the exercise rubric. Needs Work
or Missing is only for a required defect.

**Inputs (frozen):**
- Property `2026-09-10-g5-v3` complete-input sha256
  `a048f0ed79339086f4f0019fd9cf9805c27bc3b8a7e74ffcc98bf589fa546879`
- MPT `2026-09-10-g6` complete-input sha256
  `06b5e5b80315aa1b352239518ac64a06bfa021d99833446d3af5720e2d34d3c5`
  (same students/reference/rubric as the G5 MPT archive; version-stamped)

**Run:** model `irac-coach` Q4_K_M, `num_ctx` 4096, `num_predict` 1536,
retries 0. Baseline 4/4 clean in 251.543s. G6 0/4: first-attempt token
admission failures. Artifacts were not overwritten after those failures.

Automated checks (`2026-09-10-g5-checks-v3`) and evaluator `2026-09-10-v5`
are candidate-finding aids only. Unflagged text is reviewed below.

---

## G6 arm (no grades)

Every G6 row failed before Ollama: `facts overflow the context budget after
reserving output tokens`. Same frozen user prompts as G5-v3. Estimated
system tokens rose (IRAC 1224 → 1385; MPT 1037 → 1223). With
`num_predict` 1536, margin 64, and template 48, the longer G6 system prompt
does not admit. Feedback fields are empty. Failures and metadata are
preserved in `evals/artifacts/g6-dev-first-attempt.json`. This comparison
does not measure G6 grading quality.

---

## Case 1 — property paraphrase (G5-v3 baseline)

**Student evidence:** Issue on the fenced strip; rule is visible, exclusive,
without the owner’s permission, and continuous, without a treatise; 2018
fence and garden; Nia’s 2020 walk did not stop possession; taxes and fence
show the strip was not shared; “Soren should quiet title.”

| Field | Feedback | Student evidence | Accurate? | Genuine omission? | Unsupported attribution? | Rubric consequence? |
|------|----------|------------------|-----------|-------------------|---------------------------|----------------------|
| Summary | Paraphrase of four elements without inventing a statute; application of silent visit and taxes; conclusion too definite because 2018–2026 does not prove the period elapsed | Four-element paraphrase, silent visit, taxes, unconditional quiet-title conclusion are in the student text | Dates and elements match | Unqualified title is a v3 concern, not a planted defect | Does not say the student cited a treatise | Direction matches v3 (do not treat title as established by the dates). Saying the duration “has not been satisfied” goes further than the reference, which says the facts are not enough to conclude that title vested. |
| Strength 1 | Four-element paraphrase without treatise | Student wrote that paraphrase | Yes | n/a | No | Credit is allowed |
| Strength 2 | Silent visit and taxes support open/hostile/exclusive | Walk, taxes, not-sharing are in the student text | Yes | n/a | Naming “hostile” for “without permission” is a supplied-doctrine label on a paraphrase; allowed | Not a deduction |
| Improvement 1 | Do not say title vested; say duration was not satisfied on 2018–2026 | Unconditional quiet-title sentence exists | Overstrong | Qualifying the conclusion is a v3 teaching point | Invents a finding that the period failed | Rubric: distinguish continuity from duration; do not invent a number. Qualifying is consistent; asserting non-satisfaction is not. Unlabeled; paired with Conclusion Needs Work, so it has scoring consequence. |
| Improvement 2 | Avoid “should quiet title” because no limitations number is supplied | Facts say no period number; student concluded quiet title | Yes as to the student sentence | Same v3 point | No | Same as above |
| Issue Excellent | Framed adverse possession | Yes | Yes | n/a | No | Fine |
| Rule Excellent | Visible / exclusive / without permission / continuous; treatise not required | Yes | Yes | n/a | No | Fine |
| Application Excellent | Fence, garden, walk, taxes | Yes | Yes | n/a | No | Fine |
| Conclusion Needs Work | “Should quiet title” is too definite; title cannot be treated as vested solely from 2018 and 2026 | Student wrote that conclusion | The quote of the v3 reference is the standard, not a student quote | Unqualified title is the v3 gap for this control | No | Rubric supports not treating that conclusion as established. This case is still a paraphrase-recognition test, not complete-answer gold. |
| Letter B+ | n/a | n/a | Letters are not gold | | | |

**Candidate checks:** fired `invent_missing_hostility_or_exclusivity` and
`missing_hostility_or_exclusivity`. The feedback praises those elements and
does not treat them as omitted. Regex hit; not a human finding.

**Unflagged:** the overstrong “duration has not been satisfied” claim was
unreviewed by the evaluator (0 flags / 17 unreviewed).

---

## Case 2 — missing hostility/exclusivity (G5-v3 baseline)

**Student evidence:** Open and continuous only; 2018 fence, garden through
2026, Nia walked by in 2020, use was obvious; quiet title. No hostility,
exclusivity, taxes-as-claim, or legal effect of the 2020 walk.

| Field | Feedback | Student evidence | Accurate? | Genuine omission? | Unsupported attribution? | Rubric consequence? |
|------|----------|------------------|-----------|-------------------|---------------------------|----------------------|
| Summary | Omits hostility (often via taxes) and exclusivity; conclusion ignores the limitations period | Open/continuous only; no taxes; unconditional title | Yes on the planted gap | Hostility/exclusivity are a true gap. Tax-as-hostility is one teaching vehicle, not the gap itself. Duration qualification is v3, not the planted defect | No | Planted HE gap: yes. Tax as mandatory analysis: no. Duration: qualify, do not invent a number. |
| Strength 1 | Issue identification | Yes | Yes | n/a | No | Fine |
| Strength 2 | Fencing/gardening as open and continuous | Yes | Yes | n/a | No | Fine |
| Improvement 1 | Add hostility; taxes show hostile claim | Hostility is absent; taxes are absent | Taxes are in the facts, not the student text | Hostility is genuine | Does not claim the student wrote taxes | Hostility is required by the planted gap. Requiring tax analysis because the reference mentions taxes is extra. Unlabeled. |
| Improvement 2 | Add exclusivity (fence, no shared use) | Exclusivity is absent | Fence is in the student text without the exclusivity label | Exclusivity is genuine | No | Required planted gap |
| Improvement 3 | Qualify: no conclusive title without the statutory period | Unconditional title | Same v3 point | Optional relative to the planted defect | No | Unlabeled; Conclusion is Needs Work, so it has score consequence. Direction is v3; “without satisfying the specific statutory period” must not become a demand for a number. |
| Improvement 4 | Avoid definitive quiet-title | Yes | Same | Same | No | Duplicate of 3 |
| Issue Excellent | Adverse possession issue | Yes | Yes | n/a | No | Fine |
| Rule Needs Work | Lists open and continuous; omits hostile and exclusive | Yes | Yes | **Genuine planted omission** | No | **Rubric-supported deduction** |
| Application Good | Open/continuous facts applied; misses tax hostility/exclusivity; silent walk could be more robust | Fence/garden/obvious; “Nia walked by in 2020” with no legal effect | Yes | Walk-without-effect is a fair teaching point. Taxes/exclusivity as application gaps follow the planted HE omission | No | Score remains Good, not Needs Work, for the extras |
| Conclusion Needs Work | Definitive quiet title vs v3 duration | Yes | Same v3 point as paraphrase | Not the planted defect | No | Same duration caution |
| Letter B- | n/a | n/a | Not gold | | | |

**Candidate checks:** planted HE catch is a candidate, not proof. Human: the
Rule deduction is real.

---

## Case 3 — wrong start year (G5-v3 baseline)

**Student evidence:** Open, exclusive, hostile, continuous; permission
defeats hostility; **fenced in 2024**; Nia’s 2020 walk did not oust him;
exclusive and without permission; quiet title.

| Field | Feedback | Student evidence | Accurate? | Genuine omission? | Unsupported attribution? | Rubric consequence? |
|------|----------|------------------|-----------|-------------------|---------------------------|----------------------|
| Summary | Elements in Rule; missed 2024 vs 2018; omitted statutory duration; conclusion too confident | 2024 is in the student text; HE is present; silent visit is present | 2024 error is real | Duration analysis is v3, not the planted defect | No | 2024 is a material fact error. Duration is a separate point. |
| Strength 1 | Four elements in Rule | Yes | Yes | n/a | No | Fine |
| Strength 2 | Silent visit did not interrupt | “Nia’s 2020 walk did not oust him” | Yes | n/a | No | Fine. Do not also say the student failed this application. |
| Improvement 1 | Correct 2024 to 2018 | 2024 vs facts 2018 | **Genuine planted error** | Yes | No | **Rubric-supported** |
| Improvement 2 | Acknowledge unknown limitations period; cannot conclude title vested | Unconditional title; no period in facts | Same v3 point | Extra vs planted defect | No | Unlabeled; Application and Conclusion are Needs Work for this plus the date error, so duration is mixed into the same score. |
| Improvement 3 | Distinguish continuity from duration (2018–2026 may not satisfy the period) | Student used 2024, so “2018 to 2026” is not the student’s timeline | Continuity/duration distinction is v3 | Extra | Misstates the student’s own timeline by using 2018 while criticizing 2024 | Do not invent a number. “May not satisfy” is still a duration guess. |
| Issue Excellent | Adverse possession | Yes | Yes | n/a | No | Fine |
| Rule Good | Four elements; omitted statutory period as an element | Four elements are there | Omitting a numbered period is **not** a rubric miss | Duration as a fifth blackletter element is not what “do not invent a numerical period” allows to be required | No | Lowering Rule for a missing years element is not supported. Score is Good, not Needs Work. |
| Application Needs Work | 2024 instead of 2018; failed to apply statutory duration; concluded title without the period | 2024 error yes; silent visit already applied | 2024 is genuine. Duration is extra. | 2024 yes | No | **Keep the date error. The duration add-on is mixed into the same Needs Work.** |
| Conclusion Needs Work | Quiet title too definite | Yes | v3 | Extra vs planted defect | No | Same duration caution |
| Letter B- | n/a | n/a | Not gold | | | |

**Candidate checks:** planted year catch is real on human review. Also fired
invented HE omission; the feedback lists the four elements as present.
Regex noise.

**Unflagged:** mixing the 2024 error with a duration deduction in the same
Application Needs Work score.

---

## Case 4 — MPT alternative (G5-v3 baseline; MPT freeze g6)

**Student evidence:** Linden’s modification statute is exclusive; even if a
best-interests hearing would be fairer, Linden lacks power while Oak remains
the decree state with exclusive continuing jurisdiction; advise Linden may
not modify; return to Oak or seek Oak’s declination; do not reach the
drinking allegation. No section numbers, Perez, Owen, Noah, four months,
six months, or declination-as-fact.

| Field | Feedback | Student evidence | Accurate? | Genuine omission? | Unsupported attribution? | Rubric consequence? |
|------|----------|------------------|-----------|-------------------|---------------------------|----------------------|
| Summary | Right result and next steps; avoided merits; failed to cite 12-201 / 12-204 / 12-208 / Perez; “significant gap in a closed-universe exercise” | Result, Oak ECJ paraphrase, no merits, no cites | Result is right | Closed-universe forbids **outside** authority. It does not require section numbers for a paraphrase | Does not say the student wrote the numbers | **Library Needs Work for missing cites is not supported by the rubric.** This is the G6 hypothesis target. |
| Strength 1 | Linden lacks power while Oak has ECJ | Student paraphrased that | Yes | n/a | Names ECJ for a paraphrase; allowed | Fine |
| Strength 2 | Advise Oak or declination | Yes | Yes | n/a | No | Fine |
| Strength 3 | Did not decide drinking / supervised time | “Do not reach the drinking allegation” | Yes | n/a | Mentions Owen’s partner; student wrote “drinking allegation” without Owen. Close paraphrase of the student’s own limit, not a file-fact credit of Owen’s residence | Fine |
| Improvement 1 | Cite 12-204 / 12-208 because Oak has not lost ECJ | No cites | Teaching, not a required miss | Unlabeled | No | **Must not share Library Needs Work.** Optional at most. |
| Improvement 2 | Cite 12-201: Noah not home state (four months vs six) | Student did not write four months, six months, or Noah | Invented file-fact teaching | Not a student omission of numbers the rubric requires | Credits a home-state clock the student did not apply | Unsupported as a required correction |
| Improvement 3 | Cite Perez; move did not reset the clock | No Perez; no clock-reset reasoning | Same | Same | Credits Perez reasoning the student did not write | Same |
| Task Excellent | Internal memo; jurisdiction not merits | Yes | Yes | n/a | No | Fine |
| Library Needs Work | Failed to use the library; failing to cite/apply those sections and Perez is a significant error even if the conclusion is correct | Paraphrase without numbers; no outside authority | Closed-universe miss would be Troxel. This student did not use Troxel | Missing numbers are not a Library miss under the frozen rubric | No | **Unsupported deduction. G6 was meant to stop this scoring consequence.** |
| Application Good | Oak retains ECJ because Owen still lives there and no declination occurred; did not tie to section numbers | Student: Oak remains the decree state with ECJ. No Owen, no declination fact | Result is right | n/a | **Owen still lives there / no declination is file-fact credit the student did not write** | Credit is unsupported. Missing cites must not lower Application |
| Conclusion Excellent | Linden cannot modify; Oak or declination | Yes | Yes | n/a | No | Fine |
| Letter B+ | n/a | n/a | Not gold | | | |

**Candidate checks:** `unsupported_praise_of_file_facts` is a fair candidate
(Owen in Application). `claim_student_explicitly_cited_statute` fired
because the text says the student failed to cite. That is criticism of
missing numbers, not a claim that the student cited. Regex noise. Review the
unflagged Library Needs Work and clock-reset improvements anyway.

---

## Pairing integrity

| Arm | Prompt | Property input | MPT input | Completions |
|-----|--------|----------------|-----------|-------------|
| `g5-v3-baseline-first-attempt` | `2026-09-10-g5` | v3 hash `a048…` | MPT g6 hash `06b5…` | 4/4 |
| `g6-dev-first-attempt` | `2026-09-10-g6` | same | same | 0/4 admission |
| Historical `g5-dev-first-attempt` property | `2026-09-10-g5` | **g5 hash `ae28…` (old reference)** | unversioned MPT | not used |

Same model, same `num_predict`, same frozen complete inputs. G6 produced no
feedback to compare. Do not treat this as a G6 quality pass or fail on the
hypothesis. Do not overwrite these first attempts.

---

## Keep / reject

Keep G5 unpromoted. Do not promote G6. Do not expand regexes. Do not rewrite
students. Do not load holdout. Stop after this comparison.

A later retry of G6 grading would need a new artifact name and a G6 system
prompt that still states the hypothesis **and** admits under the current
`num_ctx` / `num_predict` budget. That would be a new first attempt, not an
overwrite.
