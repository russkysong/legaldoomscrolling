# Experiment E4 — evaluator: missed-opportunity cite is not credit

**Hypothesis:** Classifying “missed an opportunity to cite” / “fails to
explicitly cite” as a suggestion, not citation credit, will stop the G2
false positive without treating unmatched claims as supported.

**Changed:** `EVALUATOR_VERSION = 2026-09-10-v4` only. Grader prompt version
is independent.

**Acceptance:** The frozen “used the library correctly but missed an
opportunity to cite Perez” example is not `attributed_not_in_student`.
True “the student cited Perez” still flags when Perez is absent.
Rescore old and new artifacts with this version.

**Reject if:** we restore `substantive_ok`, or we describe v4 flag changes
as grader improvement.
