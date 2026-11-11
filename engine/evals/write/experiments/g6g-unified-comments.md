# Experiment G6g — unified comments, code-assigned IDs

**Keep unpromoted:** engine default stays `2026-09-10-g5`. G6f stays
`2026-09-11-g6f`. This diagnostic is `2026-09-11-g6g`. Hosted Write is
unchanged. Existing students and G5–G6f artifacts are not rewritten.
Holdout is not loaded. Keeping G5 as default is continuity, not a new
endorsement of its quality. This is a targeted representation experiment,
not a promise of better grading.

**Hypothesis:** G6f asked the model to emit product comments and a second
`diagnostic_evidence.claims` index. The index was partial and sometimes
pointed at the wrong comment. Eliminate that duplicate index. The model
emits one comment list. Each product comment appears once, with its
evidence or criticism on the same object. Code assigns IDs
(`summary:i`, `strength:i`, `improvement:i`, `section:<key>`) and
projects `text` into the unchanged Write feedback schema. Summaries and
section comments are included. No separately generated evaluative text
is used. Coverage means linked, not supported.

**What this can measure.** Complete structural attachment: every required
slot is present and every emitted comment has an adjacent praise or
criticism record. Code-built claims cannot drift from product text.

**What this cannot measure.** Provenance, evidence relevance, and
unsupported attribution remain independent. Valid paraphrase credit and
genuine omission criticism must still be reviewed. Letters are not an
optimization target.

**Frozen acceptance criteria**
- complete structural attachment
- provenance reported separately
- independent review of evidence relevance and unsupported attribution
- preserved valid paraphrase credit and genuine omission criticism

**Targets (same frozen pairs):** absent-residence invented student
application; Perez pairing of an exclusive-statute excerpt onto a
different product comment; hostility attribution on Application.
Unsupported comments are not dropped.

**Cases:** the frozen G6d matched pairs. No new students.

**Quote matching:** exact substring provenance only. A matching quote is
not entailment and not support.

**Preflight (2026-09-11, no generate):**
`python3 scripts/run_write_g6g_unified_comments.py --preflight-only`

`num_ctx` 4096, `num_predict` 1536, margin 64, template 48. All four frozen
cases admit.

| Case | System | User | Prompt | Total | Headroom |
|------|--------|------|--------|-------|----------|
| MPT without | 895 | 1402 | 2345 | 3945 | 151 |
| MPT with | 895 | 1435 | 2378 | 3978 | 118 |
| Property without | 853 | 1086 | 1987 | 3587 | 509 |
| Property with | 853 | 1112 | 2013 | 3613 | 483 |

Tightest is MPT with-residence at 118 tokens of headroom (G6f was 27).
Do not bump `num_ctx`.

**First attempt (2026-09-11):**
`python3 scripts/run_write_g6g_unified_comments.py`

Model `irac-coach` Q4_K_M, digest `996cd2fac2d6`, `num_ctx` 4096,
`num_predict` 1536. Elapsed 167.46s. Finish `stop` on all four. Unified
JSON parsed. Artifact `g6g-unified-comments-first-attempt.json`. Engine
default remained `2026-09-10-g5`. G6f artifact was not overwritten.

| Measure | G6g first attempt |
|---|---|
| Product-clean completion | 0/4 |
| Complete structural attachment | 0/4 |
| Complete diagnostic index vs projected product | 4/4 |
| Correct evidence pairing | Index-product drift absent by construction |
| Tutoring quality | Unresolved, with documented errors |

Every row omitted all required section comments. Raw output is
`{letter, comments}` only: no duplicate claims index, no separate
feedback object, and no `slot: "section"`. Product-clean 0/4 is missing
required sections, not a parse crash. A complete index of that thin
product is not four successful grades.

Prompt-only “include sections” was not enough. A later generate is
justified only if a specific mechanism (for example a schema that
requires known section IDs) targets missing section slots. Do not
overwrite this first attempt. Do not promote G6g.

Reject if holdout is used, existing students are edited, G6f is promoted,
`num_ctx` is bumped, or the admission guard is bypassed.
