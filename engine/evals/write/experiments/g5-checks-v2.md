# G5 targeted checks v2

**Hypothesis:** Mentioning hostility/exclusivity or co-mentioning 2018 and
2024 is not detecting the planted error. “Applies §…” is not an explicit
cite. Unchecked spans stay unreviewed. Extra suggestions beyond a planted
defect are not automatically errors. Closed-universe is not a mandate to
cite section numbers.

**Changed:** `G5_CHECK_VERSION = 2026-09-10-g5-checks-v2`. Evaluator
`2026-09-10-v5` drops “correctly applied” as citation credit. The G5 prompt
is unchanged and unpromoted. Examples are in `g5-check-examples.json`.
v1 criteria are in `g5-targeted-criteria.v1.json`.

**Reject if:** this is treated as a model improvement, holdout is used, or
`caught_specific_defect_without_inventing` returns as a quality pass.
