# Experiment G6 — score consequence follows the rubric

**Hypothesis (one prompt change):** Score consequence follows the exercise
rubric. Needs Work or Missing is only for a required defect (a true gap
the rubric names, a material fact error, outside authority, or a
misstated supplied rule). A paraphrase that omits section numbers, and
file facts the student did not write, cannot be the reason a section score
is lowered. A teaching suggestion that is not a required correction must
not share that scoring consequence.

The G5 prompt already forbids citation deductions and undemonstrated file
facts. G6 states the scoring consequence explicitly. This is not a regex
expansion and not a general grader.

**Unpromoted:** `WRITE_GRADE_PROMPT_VERSION` stays `2026-09-10-g5`. G6 is
`2026-09-10-g6` and is selected only by the comparison runner. Hosted Write
is unchanged.

**Frozen inputs:** property `2026-09-10-g5-v3` (duration qualification
kept) and MPT `2026-09-10-g6` (same students/reference/rubric as the G5
MPT archive, version-stamped). Historical G5 property outputs used a
different reference and must not be the baseline. Students were not
rewritten. Holdout is not loaded.

**Paired run:** unchanged G5 prompt vs G6 on exactly those frozen inputs,
same model and Ollama options. Baseline artifact:
`g5-v3-baseline-first-attempt.json`. G6 artifact:
`g6-dev-first-attempt.json`. Do not overwrite G1–G5 first attempts.

**Review method:** claim-by-claim manual review of every feedback field.
Automated checks (`2026-09-10-g5-checks-v3`) are candidate-finding aids
only. Review unflagged text too. Letters are not gold.

**Reject if:** students are edited, holdout is used, historical G5
property grades are treated as the v3 baseline, either prompt is
promoted, or this is treated as a hosted-Write improvement.

**Run:** `python scripts/run_write_g6_comparison.py`

**Live paired comparison (2026-09-10):** model `irac-coach` Q4_K_M,
`num_ctx` 4096, `num_predict` 1536. Frozen property-v3 and MPT-g6 hashes
matched across arms. Historical G5 property grades were not used.

- G5-v3 baseline: 4/4 clean in 251.543s, prompt `2026-09-10-g5`.
- G6: 0/4 first-attempt token-admission failures (longer system prompt vs
  reserved output). Feedback empty. Artifact preserved.

Claim-by-claim review:
`evals/write/reviews/g6-paired-comparison-2026-09-10.md`.
Not a quality pass. Neither prompt is promoted.
