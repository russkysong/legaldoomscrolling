# Experiment G4 — ground praise and omissions in the student text

**Hypothesis:** One prompt change — credit only reasoning in the student
answer, treat equivalent wording as already present, and allow empty
improvements when there is no justified correction — will cut invented
omissions and imported file-fact praise without suppressing criticism of
truly missing analysis.

**Changed:** `WRITE_GRADE_PROMPT_VERSION = 2026-09-10-g4`. Evaluator repair
for mixed “used the library / missed an opportunity to cite” is separate:
`EVALUATOR_VERSION = 2026-09-10-v4`. Rescore saved artifacts with v4; do not
treat flag movement as model improvement.

**Cases:** the four G3 inputs, plus mailbox weak, family weak, and a new
larceny fixture (weak + strong) for missing-reasoning control and fresh
wording. Do not load holdout. Do not overwrite G3 artifacts.

**Acceptance (report, not letters-as-gold):**
- First-attempt clean JSON; retries counted separately.
- On the four G3 inputs: no restated revocation-on-receipt omission; no
  Owen / Noah / six-month credit on the MPT alternative; battery joke/injury
  praise remains grounded.
- Weak controls still identify a real gap (not all-Excellent / empty nits).
- Fresh larceny strong is not scored by copying mailbox comments.

**Reject if:** student answers are edited, `substantive_ok` returns, holdout
is used, or this is treated as a hosted-Write improvement.

**Run:** `python scripts/run_write_dev_experiment.py g4`

**Live first-attempt (2026-09-10):** 8/8 clean completions in 370.561s,
retries 0, prompt `2026-09-10-g4`, evaluator `2026-09-10-v4` flags 1 / 91
unreviewed. G3 artifacts were not overwritten.

On the four G3 inputs: revocation-on-receipt invented omissions did not
return; MPT application did not credit Owen / Noah / six months; battery
joke/injury praise stayed grounded. Weak mailbox, family, and larceny
answers were scored F with Missing issue/rule/application.

Remaining defects (not a keep): MPT alternative praise again named 12-204 /
12-208 as if the student wrote them (evaluator flag on 12-204). Mailbox weak
improvements said the revocation arrived Wednesday; the facts say Tuesday
afternoon. Empty improvements and letter A on the strong paraphrases are
not gold and are not hosted-Write progress.

**Evaluator E (separate):** v4 rescore of G2 dropped 2 → 0 flags on the
mixed “used the library / missed an opportunity to cite” sentence. That is
not a G4 grader improvement.

