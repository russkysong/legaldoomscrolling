# G5 targeted checks v3

**Hypothesis:** The v2 predicates were reasonable, but classifications
were wrong in two frozen examples, and five counterexamples showed the
regexes matching words without speaker, negation, or evidence. Regex
hits are candidate findings requiring review. They are not a general
grading system.

**Changed:** `G5_CHECK_VERSION = 2026-09-10-g5-checks-v3`. The G5 prompt
is unchanged and unpromoted. Evaluator `2026-09-10-v5` is unchanged.
Examples in `g5-check-examples.json` now freeze classifications as well
as predicate booleans. v2 examples are in `g5-check-examples.v2.json`.

**Narrow guards only (frozen cases):**
- “not missing” is not a hostility/exclusivity catch.
- “not an error” / “no correction to 2018 is needed” is not a year catch.
- “did not explicitly cite” is not an explicit-cite claim.
- “did not discuss Owen” is not praise of file facts.
- “improperly cited Troxel” when the student never wrote Troxel is false
  attribution, not a rubric-supported deduction.
- “Applies §…” is allowed. It is not unsupported praise of an absent
  statute.
- “The student explicitly cited § 12-204” is false attribution, not an
  invented required correction.
- “Relied exclusively on the supplied statutes” is not an explicit-cite
  claim.

**Reject if:** this is treated as a model improvement, holdout is used,
regex hits are treated as semantic support, or
`caught_specific_defect_without_inventing` returns as a quality pass.
