# Experiment G6c — compact required-reasoning candidate

**Corrected hypothesis (one compact prompt, not an appended paragraph):**
Assess required reasoning using the task, supplied rules, and rubric.
Credit equivalent wording and only reasoning the student demonstrates.
Missing necessary factual application can justify criticism. Do not
require every reference-answer detail or exact citation wording.
Distinguish “not established” from “established false.” Optional
teaching must not create unsupported deductions. Do not forbid Application
deductions for omitted necessary facts. The short exercise rubric is not
an exhaustive list of substantive deficiencies.

Failed G6 (`2026-09-10-g6`) appended a score-consequence paragraph and
overflowed the frozen context budget. That prompt and
`evals/artifacts/g6-dev-first-attempt.json` are preserved. G6c
(`2026-09-10-g6c`) replaces redundant G5 instructions instead of
appending. The JSON feedback schema is unchanged.

**Unpromoted:** `WRITE_GRADE_PROMPT_VERSION` stays `2026-09-10-g5`. G6 and
G6c are selectable only by experiment runners. Hosted Write is unchanged.

**Frozen inputs:** same property `2026-09-10-g5-v3` and MPT
`2026-09-10-g6` archives as the G6 comparison. Students, references, and
rubrics are not rewritten. `num_ctx`, `num_predict`, model, and admission
margin/template are unchanged. Holdout is not loaded.

**Preflight:** every frozen case is admitted with the G6c system prompt
before any model call. Admission never truncates facts. A reject stops
the run.

**Candidate run:** one attempt per case under
`g6c-dev-first-attempt.json`. Reuse `g5-v3-baseline-first-attempt.json`
only after matching complete-input hashes, model identity, and effective
Ollama options. Do not overwrite G1–G6 first attempts.

**Review method:** claim-by-claim manual review of every feedback field.
Automated checks (`2026-09-10-g5-checks-v3`) are candidate-finding aids
only. Review unflagged text too. Letters are not gold.

**Reject if:** students are edited, holdout is used, historical G5
property grades are treated as the v3 baseline, any prompt is promoted,
the failed G6 artifact is overwritten, or the admission guard is bypassed
to obtain output.

**Run:** `python scripts/run_write_g6c_candidate.py`

**Live candidate (2026-09-10):** model `irac-coach` Q4_K_M, digest
`996cd2fac2d6`, `num_ctx` 4096, `num_predict` 1536. All four frozen cases
admitted before generate. G5-v3 baseline reused after matching complete
inputs, model identity, and options. G6c 4/4 clean in 226.181s.
Failed G6 artifact was not overwritten.

Claim-by-claim review:
`evals/write/reviews/g6c-compact-candidate-2026-09-10.md`.
Not a quality pass. G5, G6, and G6c are not promoted.
