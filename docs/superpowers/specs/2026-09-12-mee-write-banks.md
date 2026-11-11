# Write surface after grading is trustworthy

**Date:** 2026-09-12
**Status:** Blocked on Phase 1/2. Family and MPT stay the only written subjects until hosted Write does not invent student reasoning.
**Do not:** replace Quiz self-grade with untrusted Write AI, promote G6i, or dump `evals/write/` into production without human review.

## Family and MPT authoring rubrics

[QUIZ_QUALITY.md](../../scripts/data/QUIZ_QUALITY.md) already requires a review rubric beside each written model: issues, essential rule elements, facts supporting application, reasonable alternative conclusions, and document requirements. That is an **authoring artifact**, not a new runtime field and not a claim that automated grading is calibrated.

When Phase 1/2 hold:

1. Add a `reviewRubric` string (and optional `acceptable_alternatives` array) next to each Family/MPT source model in `scripts/build-family.mjs`.
2. Keep it out of the student-facing Write UI until the hosted grader consumes it.
3. Pass those fields through `/api/write-feedback` only after the promotion gate in `2026-09-12-write-promotion-gate.md`.
4. Record review in `docs/quiz-reviews/family-*.md` and `docs/quiz-reviews/mpt-*.md`.

Do not invent rubrics that contradict the supplied model. Closed-universe MPT rubrics may not add outside law.

## Later MEE Write banks

Contracts, Torts, Property, and Criminal Law Write banks may reuse IRAC Coach fixtures under `evals/write/` **after human review**. Target 36 development / 24 holdout is an eval catalog size, not a ship gate.

| Eval fixture | Possible later Write bank | Gate |
|---|---|---|
| `family_layers.json` | Family (already shipped) | Human review of live Family models, not this eval file |
| `mpt_linden.json` | MPT (already shipped) | Human review; frozen G6d residence pair stays diagnostic-only |
| `contracts_mailbox.json` | Contracts Write | Human review before any production prompt |
| `torts_battery_long.json` | Torts Write | Human review |
| `property_adverse.json` | Property Write | Do not ship the G6d tax-interrupt diagnostic pair as a quiz |
| `crim_larceny.json` | Criminal Law Write | Human review |
| `holdout/*` | Never for prompt tuning | Holdout stays unloaded |

Written Quiz self-grade and Write AI-grade stay two paths.

## Acceptance

Write is a product surface when hosted grading meets the Phase 1 semantic criteria **and** Family/MPT models have authoring rubrics. Additional MEE banks are optional after that, each with its own review file.
