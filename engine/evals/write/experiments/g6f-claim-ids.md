# Experiment G6f — nonempty generation-time claim IDs

**Keep unpromoted:** engine default stays `2026-09-10-g5`. G6e stays
`2026-09-11-g6e`. This diagnostic is `2026-09-11-g6f`. Hosted Write is
unchanged. Existing students and G5–G6e artifacts are not rewritten.
Holdout is not loaded. Keeping G5 as default is continuity, not a new
endorsement of its quality.

**Hypothesis:** G6e asked for claim IDs but the JSON skeleton showed empty
`claim_id` strings and the schema treated empty `claims` / empty
`claim_id` as valid. The model copied the empties. Constraining IDs to
the product shape (`summary:i`, `strength:i`, `improvement:i`,
`section:<key>`, never `rule:0`) and filling the skeleton should make
coverage a decoding constraint. Coverage means linked, not supported.

**Cases:** the frozen G6d matched pairs. No new students.

**Quote matching:** exact substring provenance only.

**Reviewer assessment** stays explicit or unreviewed.

**Preflight (2026-09-11, no generate):** `num_ctx` 4096, `num_predict`
1536, margin 64, template 48. All four frozen cases admit.

| Case | System | User | Prompt | Total | Headroom |
|------|--------|------|--------|-------|----------|
| MPT without | 986 | 1402 | 2436 | 4036 | 60 |
| MPT with | 986 | 1435 | 2469 | 4069 | 27 |
| Property without | 944 | 1086 | 2078 | 3678 | 418 |
| Property with | 944 | 1112 | 2104 | 3704 | 392 |

Tightest is MPT with-residence at 27 tokens of headroom. Do not bump
`num_ctx`.

**Live (2026-09-11):** `python3 scripts/run_write_g6f_claim_ids.py`

Model `irac-coach` Q4_K_M, digest `996cd2fac2d6`, `num_ctx` 4096,
`num_predict` 1536. 4/4 first-attempt clean completions in 283.729s.
Finish reason `stop`. No truncation. Artifact
`g6f-claim-ids-first-attempt.json`. Engine default remained
`2026-09-10-g5`. G6e artifacts were not rewritten.

`diagnostic_evidence.claims` was nonempty. `claim_id` strings were
nonempty and product-shaped (`rule:0` did not return). The claims index
is still incomplete: section comments are unaccounted on all four rows,
and some IDs point at the wrong product comment. Coverage means linked, not
supported. This is not a quality pass.

| Measure | G6f |
|---|---|
| Product-clean completion | 4/4 |
| Complete diagnostic index | 0/4 |
| Correct evidence pairing | Demonstrated failures |
| Tutoring quality | Unresolved, with documented errors |

Product `write_clean_completion` stays independent of diagnostic
acceptance. Incomplete diagnostics fail a diagnostic gate; they do not
turn a well-formed product response into a parse failure, change the
letter, or add `claim_id` to the public schema. Product-clean 4/4 is not
four successful grades.

No G6g that merely repeats “list every comment.” G6f tested a real
intervention and fixed empty/malformed IDs. It did not solve complete
enumeration or correct pairing. Offline consistency validation against
the parsed product (IDs, locations, texts, duplicates, evidence
references) can still clarify bookkeeping without another model call.
Deterministically constructing the comment inventory would eliminate
redundant model-generated bookkeeping; it would not establish evidence
pairing or support.

If generation is revisited later, it needs a different, narrowly
specified hypothesis. Requiring known section IDs through a supported
schema mechanism would test section enumeration specifically; it would
not test tutoring quality or solve wrong quote/comment pairing. No
context increase is needed or justified.

Offline report: `python3 scripts/report_write_g6f_claim_coverage.py`.
Review: `evals/write/reviews/g6f-claim-ids-2026-09-11.md`.

Reject if holdout is used, existing students are edited, G6e is promoted,
`num_ctx` is bumped, or the admission guard is bypassed.
