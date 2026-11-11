# Experiment G6e — generation-time claim IDs

**Keep unpromoted:** engine default stays `2026-09-10-g5`. G6d stays
`2026-09-10-g6d`. This diagnostic is `2026-09-11-g6e`. Hosted Write is
unchanged. Existing students and G5–G6d artifacts are not rewritten.
Holdout is not loaded.

**Hypothesis:** G6d assigned claim IDs after the fact, so diagnostic
evidence often failed to reference product comments (home-state praise in
the summary; Perez on a strength). A generation-time `claim_id` shared by
every evaluative product comment and diagnostic evidence should make
coverage a first-class generation constraint. Coverage means linked, not
supported.

**IDs:** `summary:i`, `strength:i`, `improvement:i`, `section:<key>`.
Product Write JSON is unchanged. IDs live only in `diagnostic_evidence`.
Every summary sentence, strength, improvement, and section comment must
appear in `diagnostic_evidence.claims`. Every praise and omission
criticism must include that `claim_id`.

**Cases:** the frozen G6d matched pairs (MPT residence; property tax /
interrupt). No new students.

**Quote matching:** exact substring provenance only. Typography-normalized
matching is separate and is not entailment.

**Reviewer assessment** stays explicit or unreviewed. Do not infer optional
explanation or rubric support from citation keywords.

**Preflight (2026-09-11, no generate):** `num_ctx` 4096, `num_predict`
1536, margin 64, template 48. All four frozen cases admit.

| Case | System | User | Prompt | Total | Headroom |
|------|--------|------|--------|-------|----------|
| MPT without | 978 | 1402 | 2428 | 4028 | 68 |
| MPT with | 978 | 1435 | 2461 | 4061 | 35 |
| Property without | 936 | 1086 | 2070 | 3670 | 426 |
| Property with | 936 | 1112 | 2096 | 3696 | 400 |

Tightest is MPT with-residence at 35 tokens of headroom. Do not bump
`num_ctx`.

**Live (2026-09-11):** `python3 scripts/run_write_g6e_claim_ids.py`

Model `irac-coach` Q4_K_M, digest `996cd2fac2d6`, `num_ctx` 4096,
`num_predict` 1536. 4/4 first-attempt clean completions in 322.881s.
Finish reason `stop`. No truncation. Artifact
`g6e-claim-ids-first-attempt.json`. Engine default remained
`2026-09-10-g5`. G6d artifacts were not rewritten.

`diagnostic_evidence.claims` was an empty list on all four rows. MPT
praises had empty `claim_id`. Property emitted some IDs; omission IDs
`rule:0` / `application:0` / `conclusion:0` are not product IDs, and the
with-memo praise IDs point at the wrong strengths. Coverage means linked,
not supported. This is not a quality pass.

Offline report: `python3 scripts/report_write_g6e_claim_coverage.py`.
Review: `evals/write/reviews/g6e-claim-ids-2026-09-11.md`.

Reject if holdout is used, existing students are edited, G6d is promoted,
`num_ctx` is bumped, or the admission guard is bypassed.
