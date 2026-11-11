# Write promotion gate

**Date:** 2026-09-12
**Status:** Blocked. G7 extract-then-grade first attempt is recorded and
**not** diagnostically accepted. Hosted Write stays G5-shaped.
**Do not:** copy G6i or G7 into `/api/write-feedback`, rewrite `app.js` Write JSON, or send local IRAC Coach drafts to Workers AI on failure.

Phase 1 result (IRAC Coach, 2026-09-12): product-clean 4/4 on the frozen
G6d pairs. Independent review: extract preserved the frozen target
needles but with-MPT dropped the explicit no-merits instruction; grade
still credited file/library facts as student work. Do not port G7.
Rejecting incomplete hosted feedback and blocking invalid grades from
updating progress is deployed (`4daee4c`, Pages `ffeaf2c3`). That is
integrity work, not G7 promotion. It does not establish that
valid-looking feedback is accurate; complete letters can still update
progress. Four frozen pairs remain regression evidence, not sufficient
evidence of general tutoring quality. A future hosted-quality decision
needs broader reviewed Family/MPT cases. See
`tests/run-write-feedback-test.mjs` and `tests/run-write-view-test.mjs`.

## Why this is not a prompt paste

Legaldoomscrolling Write is the hosted product (`POST /api/write-feedback` on Workers AI). IRAC Coach is the offline twin. Public JSON stays `{summary, strengths, improvements, sections, letter}`. Promotion needs:

1. Phase 1 extract-then-grade **accepted** on the frozen G6d pairs (no invented student application; extract omission and downstream invention both checked).
2. A **shared** version string and prompts in both repos.
3. A hosted parity check on those same four pairs: product-clean plus the Phase 1 semantic criteria.
4. `rubric` and `acceptable_alternatives` passed through if Family/MPT banks have them. Today the API body is `prompt, facts, model, answer, area, library, kind` only.

Product-clean hosted JSON is not a good grade. Passing letters `A`–`B-` in the UI stay a progress rule, not a quality claim.

## When Phase 1 is accepted

1. Register the accepted extract-then-grade version in IRAC Coach as the engine default only if the review says to promote. Until then engine default stays `2026-09-10-g5`.
2. Port the two-stage flow into `functions/api/write-feedback.js` (student-only extract call, then grade-from-extract). Keep the response schema unchanged.
3. Accept optional `rubric` and `acceptable_alternatives` on the request body; omit them when banks have none.
4. Run the four frozen pairs against the hosted function (fixture text only; do not load holdout). Record product-clean and the semantic criteria separately.
5. Leave offline failure as a local error. Never fall back to Workers AI from IRAC Coach.

## Current hosted contract (do not change until the gate opens)

- Model: `@cf/meta/llama-3.3-70b-instruct-fp8-fast`
- Body: `{ prompt, facts, model, answer, area?, library?, kind? }`
- MPT requires `library`
- Response: `{ summary, strengths, improvements, sections, letter }`
