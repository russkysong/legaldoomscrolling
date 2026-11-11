# Understanding-first quiz bank

## Goal

Expand every Professional Responsibility and Civil Procedure rule to ten questions that distinguish doctrinal understanding from simple fact-pattern recognition.

## Per-rule mix

- 3 `variant` questions: core doctrine through materially different fact patterns.
- 5 `transfer` questions: one legally significant change in fact, timing, party, exception, or procedural posture changes the analysis.
- 2 `synthesis` questions: distinguish a nearby doctrine or select the next required procedural step.

## Data and delivery

Each quiz question receives a `mode` field: `variant`, `transfer`, or `synthesis`.

Existing least-seen selection tracks exposure per question and additionally avoids serving the same mode twice in a row for the same rule when another mode is available. Existing correctness, option-length, shuffled-option, explanation, and content-naturalness validation remain in force.

## Success criteria

- Every rule has exactly ten questions with the 3 / 5 / 2 mode distribution.
- Questions remain legally accurate, realistic, and non-gameable.
- Repeated drilling rotates through modes before returning to the same type of reasoning task.
