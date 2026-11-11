# Experiment G6d — source-grounding diagnostic

**Keep unpromoted:** engine default stays `2026-09-10-g5`. G6c stays
`2026-09-10-g6c`. This diagnostic is `2026-09-10-g6d`. Hosted Write is
unchanged. Existing students and G5–G6c artifacts are not rewritten.

**Hypothesis:** G6c’s admission improvement is verified, but grading still
credits reasoning absent from the student answer. An evidence-linked
candidate must attach a short exact student excerpt to praise. Omission
criticism must name the required reasoning and mark `absence` or
`incorrect_statement`. Diagnostic evidence is not part of the product
feedback JSON.

**Matched pairs (development only, new IDs):**
- MPT residence: existing alternative memo vs the same memo plus
  explicit four-month Linden residence and “Owen still lives in Oak”.
- Property tax/interruption: existing missing-element answer vs the same
  answer plus tax and “did not stop the possession”. Both still omit
  hostility and exclusivity from the Rule statement. The with-answer
  may demonstrate exclusivity in Application through “not sharing.”

Task, facts, reference, library, and rubric are copied from the frozen
G6/G6c archives. Expected evidence differences were frozen in
`g6d-expected-evidence.json` before any generate call.

**Quote matching:** exact substring provenance only. Typography-normalized
matching is reported separately and still does not prove entailment.
Independent review still decides whether the quote supports the claim.
A matching quote or zero regex flags is not a quality pass.

**Run:** `python scripts/run_write_g6d_grounding.py`

**Live diagnostic (2026-09-11):** model `irac-coach` Q4_K_M, digest
`996cd2fac2d6`, `num_ctx` 4096, `num_predict` 1536. All eight calls
admitted. G6c arm 4/4 in 238.897s. G6d arm 4/4 in 318.065s. Existing
students and G5–G6c artifacts were not overwritten.

Claim-by-claim review:
`evals/write/reviews/g6d-grounding-2026-09-11.md`.

Offline claim coverage (no model calls):
`python scripts/report_write_g6d_claim_coverage.py`
writes `evals/write/reviews/g6d-claim-coverage-2026-09-11.json`.
Reviewer assessments are
`evals/write/reviews/g6d-review-annotations.json`.
Uncovered Perez praise and home-state-duration praise stay visible.
Cite-like comments stay unreviewed unless annotated.

Next bounded experiment (not generated in this step):
`python scripts/run_write_g6e_claim_ids.py --preflight-only`
Not a quality pass. G5, G6, G6c, G6d, and G6e are not promoted.

Reject if holdout is used, existing students are edited, G6c is promoted,
`num_ctx` is bumped, or the admission guard is bypassed.
