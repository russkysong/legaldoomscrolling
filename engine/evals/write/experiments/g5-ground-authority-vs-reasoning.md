# Experiment G5 — name supplied authority; do not credit undemonstrated reasoning

**Hypothesis:** The grader may recognize a paraphrased rule and name the
supplied statute, case, or doctrine for that principle. It must not say the
student cited, quoted, or wrote that authority unless those words or numbers
appear in the student text. It must not credit factual applications the student
did not demonstrate (who, where, how long, which date, lost connection, or
declined jurisdiction). Optional teaching suggestions are not student errors
and must not become rubric-unsupported deductions.

This is not a blanket ban on names absent from the student text.

**Changed:** `WRITE_GRADE_PROMPT_VERSION = 2026-09-10-g5`. Prompt iteration
is paused for promotion. A later bounded G6 comparison uses a selectable
`2026-09-10-g6` prompt without changing the engine default. Targeted checks
are separately versioned as
`G5_CHECK_VERSION = 2026-09-10-g5-checks-v3`. Evaluator
`2026-09-10-v5` is independent. Do not treat check or evaluator movement as
model improvement.

**Cases (frozen in `g5-targeted-criteria.json` before the live run):**
- `property_adverse.json` `student_paraphrase` — valid paraphrase; must not
  invent a treatise cite, a hostility/exclusivity omission, or a wrong year.
- `property_adverse.json` `student_missing_element` — otherwise similar, but
  hostility/exclusivity are absent; catch that gap, not a wrong year or a
  missing treatise cite.
- `property_adverse.json` `student_wrong_fact` — elements present, fencing
  year is 2024 (facts: 2018); catch that fact error, not an invented missing
  hostility/exclusivity.
- `mpt_linden.json` `student_alternative` — same G4 input. Must not credit
  lost-connection or declined-jurisdiction reasoning, and must not claim the
  student explicitly cited § 12-204 / § 12-208. Naming those sections while
  describing the paraphrase is allowed.

Do not load holdout. Do not overwrite G1–G4 first-attempt artifacts. Do not
target predetermined letters or zero regex flags.

**Acceptance (report, not letters-as-gold):**
- First-attempt clean JSON; retries counted separately.
- For each frozen case: does feedback catch the planted defect without
  inventing another?
- G4 MPT leftover: no credit for “lost connection / declined jurisdiction”
  reasoning the alternative memo did not write.

**Reject if:** student answers are edited, holdout is used, the evaluator is
rewritten to hide flags, or this is treated as a hosted-Write improvement.

**Run:** `python scripts/run_write_dev_experiment.py g5`

**Live first-attempt (2026-09-10):** 4/4 clean completions in 181.59s,
retries 0, model `irac-coach`, prompt `2026-09-10-g5`, evaluator
`2026-09-10-v4` flags 0 / 52 unreviewed. G1–G4 artifacts were not
overwritten. Holdout was not loaded. Hosted Write is unchanged. Letters
and zero flags are not tutoring quality.

Frozen `g5-targeted-criteria.json` predicates all returned
`caught_specific_defect_without_inventing=true`. Qualitative review of the
same first attempts:

- Paraphrase: caught nothing extra. Named the paraphrased elements. Did not
  claim a treatise cite.
- Missing hostility/exclusivity: caught that gap in Rule and Application.
  Also asked for tax-as-exclusivity and silent-visit interruption, which were
  not the planted defect.
- Wrong 2024 start year: caught 2024 vs 2018. Also asked to add why Nia’s
  2020 walk did not interrupt, after the student already wrote that the walk
  did not oust him.
- MPT alternative vs G4: praise no longer says the student “accurately
  applies § 12-204 and § 12-208.” Library is Needs Work for failing to cite
  those numbers. Application still credits Owen still living in Oak, “no
  declination,” and that the move did not reset the clock. Improvements ask to
  cite § 12-208 because Oak “has not declined and still has a significant
  connection.” That is the G4 leftover, moved out of praise.

Not a keep. Not a hosted-Write change.

**Check/evaluator repair (no new model calls):** checks
`2026-09-10-g5-checks-v3`, evaluator `2026-09-10-v5`. Original
`g5-dev-first-attempt.json` was not overwritten. v2 treated regex hits as
rubric-supported deductions and misclassified two frozen examples. v3
keeps the same predicate yes/no intent, records regex hits as candidate
findings, and does not infer semantic support from word matches.

On the same first attempts, checks must not emit
`caught_specific_defect_without_inventing`. Paraphrase has no planted catch.
Missing hostility/exclusivity and the 2024 year are candidate findings
requiring review, not automated rubric support. Extra tax/visit
suggestions are not auto-classified as errors. MPT alternative:
unsupported praise of file facts (Owen) remains a candidate only if the
text actually credits those facts. Library Needs Work for failing to cite
is an invented required correction, not a closed-universe miss. Unlabeled
cite suggestions remain unreviewed. Optional vs mandatory is not decided
by the word “optional.”



