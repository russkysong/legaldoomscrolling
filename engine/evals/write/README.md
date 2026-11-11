# Write evaluation cases

Representative Legaldoomscrolling Write exercises. Target later: 60 cases,
36 development / 24 holdout. Batch 1 is in `manifest.json`.

All case text in this folder is **AI-authored and awaiting human verification**.
It is not human gold.

| File | Split | Kind | Covers |
|------|--------|------|--------|
| `family_layers.json` | development | IRAC | alternative, missing elements |
| `mpt_linden.json` | development | MPT | outside library, paraphrase |
| `contracts_mailbox.json` | development | IRAC | paraphrase without citation |
| `torts_battery_long.json` | development | IRAC | longer essay |
| `crim_larceny.json` | development | IRAC | fresh wording, missing elements |
| `property_adverse.json` | development | IRAC | paraphrase, missing element, wrong fact |
| `holdout/contracts_consideration.json` | holdout | IRAC | do not use in prompt tuning |

Grade with `core.grade_against_reference`, not `core.grade`.

`evaluator_examples.json` and `claim_error_cases.json` are **evaluator
regression** fixtures, not a quality score. Current evaluator version is
`2026-09-10-v5`. Rescore saved runs with
`python scripts/rescore_write_grades.py` so evaluator edits cannot be
reported as model improvement. Historical artifacts bind to archived
complete inputs and hashes (`evals/write/archive/historical_inputs.json`),
not the live fixture filename. G1 first-attempt grades on new
development cases: `python scripts/run_write_g1_dev.py`. G2–G5:
`python scripts/run_write_dev_experiment.py g2` (or `g3`, `g4`, `g5`). These
do not overwrite the six-case pilots or load holdout. Existing first-attempt
artifacts are not overwritten. G6 is an unpromoted paired comparison of the
frozen G5 prompt against `2026-09-10-g6` on archived property-v3 and MPT
inputs: `python scripts/run_write_g6_comparison.py`. It does not use
historical G5 property grades as the v3 baseline and does not promote
either prompt. G6c is an unpromoted compact candidate on the same frozen
inputs: `python scripts/run_write_g6c_candidate.py`. It preflights every
case before any generate call and does not overwrite the failed G6
artifact. G6d is an unpromoted source-grounding diagnostic on new
matched development pairs: `python scripts/run_write_g6d_grounding.py`.
It does not edit existing students or overwrite G5–G6c artifacts. G6e is
an unpromoted generation-time claim-ID diagnostic on those same pairs:
`python scripts/run_write_g6e_claim_ids.py --preflight-only`. It does not
change Write's public schema. G7 is an unpromoted extract-then-grade
architecture on the same frozen G6d pairs:
`python scripts/run_write_g7_extract_then_grade.py --preflight-only`.
It does not change Write's public schema.

Recorded local pilot (completion only):

```bash
python scripts/run_write_grade_pilot.py
python scripts/rescore_write_grades.py
```

### Family reference correction — October 27, 2026

The active Family reference, rubric and acceptable-alternative guidance now distinguish marriage recognition from judgment recognition and require Obergefell/28 USC1738C limits. The original complete fixture is preserved in `archive/family_layers.pre-2026-10-27.json`. All historical student strings and `student_hashes.json` are unchanged; strong/alternative labels are historical diagnostic names, not human legal-quality ratings. Do not compare new grading results as if the reference input were unchanged.
