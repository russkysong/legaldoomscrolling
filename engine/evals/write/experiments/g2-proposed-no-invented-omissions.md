# Experiment G2 — no invented omissions / label-only penalties

**Hypothesis:** Forbidding the grader from treating a missing doctrine
*label* as a missing *idea*, and from asking the student to add a point
already present in the essay, will cut invented omissions on development
paraphrases without dropping first-attempt schema completion.

**Changed:** `WRITE_GRADE_PROMPT_VERSION = 2026-09-09-g2` in
`evals/write_grade.py` only. Evaluator version is unchanged
(`2026-09-09-v3`).

**Not in scope:** Autoresearch loop, weight training, hosted Write, localhost
wiring, `num_ctx`, launcher default, holdout cases, G1 few-shots.

**Acceptance:**
- First-attempt clean JSON; retries counted separately and not mixed in.
- Mailbox alternative: Rule is not Needs Work solely because the words
  “dispatch rule” are missing, if Rule already states that a mailed
  acceptance is effective on mailing.
- Battery strong: do not ask to add joke-is-not-consent or no-injury
  if those sentences are already in the student essay.
- Mailbox strong must still not require a Restatement citation.
- MPT alternative may suggest citing Perez; it must not credit Perez
  as if the student wrote it.
- Report completion, flagged regressions, unreviewed spans, letters,
  and latency separately. Do not use letter agreement or zero flags as
  tutoring quality.

**Reject if:** we edit student answers, restore `substantive_ok`, or
treat G2 as a hosted-Write improvement.

**Run:** `python scripts/run_write_dev_experiment.py g2`

**Live first-attempt (2026-09-09):** 4/4 clean completions in 244.769s,
retries 0, prompt `2026-09-09-g2`, evaluator `2026-09-09-v3`, flags 2 / 55
unreviewed.

Keep: mailbox alternative Rule Excellent with the student’s mailing paraphrase
quoted; battery strong credited the joke and no-injury sentences instead of
asking to add them; mailbox strong did not require a Restatement cite.

Unsuccessful: mailbox alternative still asked for Restatement (Second) sections
40/42 as “academic rigor.” MPT alternative summary credited 12-204 / 12-208
the student did not write. Evaluator also flagged a mixed “used the library
correctly but missed an opportunity to cite Perez” sentence. G2 is not a keep
on citation/Restatement. G3 follows.
