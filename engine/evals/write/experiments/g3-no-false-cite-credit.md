# Experiment G3 — no Restatement rigor / no false citation credit

**Hypothesis:** After G2, one added instruction — do not require extra
citations when paraphrase is enough, and do not write that the student
applied/used an authority that is not in the student text — will stop
Restatement-as-rigor and named-statute credit without undoing G2’s
label/omission fixes.

**Changed:** `WRITE_GRADE_PROMPT_VERSION = 2026-09-09-g3`. Evaluator stays
`2026-09-09-v3`. G2 language is kept.

**Cases:** same first-attempt development set as G2. Do not overwrite G2
artifacts. Do not load holdout.

**Acceptance:** G2 keep criteria, plus:
- Mailbox alternative does not ask for a Restatement citation.
- MPT alternative praise (summary/strengths) does not name 12-204 / 12-208 /
  Perez as if the student wrote them. Suggestions in improvements are allowed.
- Battery joke/injury and mailbox dispatch-label checks still pass.

**Reject if:** student answers are edited, `substantive_ok` returns, or this
is treated as a hosted-Write improvement.

**Run:** `python scripts/run_write_dev_experiment.py g3`

**Live first-attempt (2026-09-09):** 4/4 clean completions in 175.077s,
retries 0, prompt `2026-09-09-g3`, evaluator `2026-09-09-v3`, flags 0 / 47
unreviewed.

Mechanical G3 checks passed: no Restatement ask; MPT praise did not name
12-204 / Perez as student-written; dispatch-label Needs Work did not
return; battery credited joke and no-injury instead of asking to add them.

Not a tutoring-quality keep. Mailbox strong and alternative still asked the
student to state that revocation is effective on receipt, which both
answers already said. Zero flags is not a quality score. Hosted Write is
unchanged.

