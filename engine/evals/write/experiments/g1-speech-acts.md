# Experiment G1 — speech-act instructions

**Hypothesis:** Telling the grader to separate quotation, citation credit,
criticism of missing citations, and suggested additions will reduce false
student-credit without dropping schema completion.

**Changed:** `WRITE_GRADE_PROMPT_VERSION = 2026-09-09-g1` in
`evals/write_grade.py` only. Evaluator version is separate
(`2026-09-09-v3`).

**Not in scope:** Autoresearch loop, weight training, hosted Write, localhost
wiring, `num_ctx`, launcher default, holdout cases.

**Acceptance (this experiment):**
- Offline tests still pass, including completion gates.
- Evaluator v2 still flags the frozen regression examples.
- No claim of tutoring quality from the original six live rows.
- Holdout facts do not appear in the system prompts.

**Reject if:** completion falls back to empty `{}` / length-stop as success,
or we “pass” by editing student answers or the evaluator to match G1 output.

**Live first-attempt (new development cases only, 2026-09-09):**
3/3 clean completions in 169.924s, retries 0, evaluator `2026-09-09-v3`
flags 0 / 37 unreviewed. Mailbox strong did not require a Restatement cite.
Mailbox alternative still treated a Rule-section dispatch paraphrase as
missing because it lacked the label “dispatch rule.” Battery strong asked
the student to add joke-is-not-consent and no-injury points already in the
essay. Those are unsuccessful G1 outcomes, not a keep.
