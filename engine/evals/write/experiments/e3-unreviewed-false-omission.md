# Experiment E3 — evaluator semantics (not a grader change)

**Hypothesis:** Treating unmatched criticism/suggestion as unreviewed, and
flagging distinctive authorities the student already wrote when feedback
calls them absent, will catch the rephrased Full Faith and Credit error
without turning the auditor into a quality score.

**Changed:** `EVALUATOR_VERSION = 2026-09-09-v3` in
`evals/write_claim_audit.py` only. Grader prompt version is unchanged
(`2026-09-09-g1`).

**Not in scope:** Live re-run of the original six as a quality proof, hosted
Write, holdout prompt tuning.

**Acceptance:**
- Frozen Astra examples still flag.
- Unmatched claims are `unreviewed`, never `supported`.
- Rephrased “Full Faith and Credit is absent / mention it in Application”
  is `false_omission` when the student already wrote those words.
- Suggesting a case the student did not write is not `false_omission`.
- Rescore both preserved pilots with this version; do not describe flag
  count movement as model improvement.

**Reject if:** we restore a `substantive_ok` / quality pass rate, or we
pass by editing student answers.
