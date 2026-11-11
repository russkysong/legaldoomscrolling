# Experiment G6h — required keyed sections

**Keep unpromoted:** engine default stays `2026-09-10-g5`. G6g stays
`2026-09-11-g6g`. This diagnostic is `2026-09-12-g6h`. Hosted Write is
unchanged. Existing students and G5–G6g artifacts are not rewritten.
Holdout is not loaded. Keeping G5 as default is continuity, not a new
endorsement of its quality. This is a targeted schema diagnostic, not a
promise of better grading. Product acceptance remains premature.

**Hypothesis:** G6g’s schema required only `letter` and `comments`.
`"section"` was an allowed slot, not a required set of keys. All four
first-attempt outputs satisfied that schema while omitting every Write
section. Require a keyed internal `sections` object containing every
IRAC or MPT section, each with a valid score, a nonempty comment, and
adjacent evidence. Code assigns IDs and projects into the unchanged
Write schema. Do not restore a separate model-generated claims index.
Do not manufacture missing section grades to make validation pass.

**What this can measure.** Whether schema-required section keys produce
those product slots. Complete structural attachment includes every
required section with adjacent praise or criticism. Summary sentence
splitting must still attach every `summary:*` claim. Attachment is not
support.

**What this cannot measure.** Provenance, evidence relevance, and
unsupported attribution remain independent. Valid paraphrase credit,
genuine omission criticism, hostility attribution, and optional-citation
treatment still need review. Letters are not an optimization target.
Absence of a home-state discussion is not automatically a required
deduction; the acceptable alternative remains effective unless the
rubric says otherwise.

**Frozen acceptance criteria**
- complete structural attachment
- provenance reported separately
- independent review of evidence relevance and unsupported attribution
- preserved valid paraphrase credit and genuine omission criticism

**Targets (same frozen pairs):** required keyed sections; absent-residence
invented student application; Perez pairing; hostility attribution;
optional-citation treatment. Unsupported comments are not dropped.

**Cases:** the frozen G6d matched pairs. No new students.

**Quote matching:** exact substring provenance only. A matching quote is
not entailment and not support.

**Preflight (2026-09-12, no generate):**
`python3 scripts/run_write_g6h_required_sections.py --preflight-only`

`num_ctx` 4096, `num_predict` 1536, margin 64, template 48. All four frozen
cases admit.

| Case | System | User | Prompt | Total | Headroom |
|------|--------|------|--------|-------|----------|
| MPT without | 995 | 1402 | 2445 | 4045 | 51 |
| MPT with | 995 | 1435 | 2478 | 4078 | 18 |
| Property without | 952 | 1086 | 2086 | 3686 | 410 |
| Property with | 952 | 1112 | 2112 | 3712 | 384 |

Tightest is MPT with-residence at 18 tokens of headroom (G6g was 118).
Do not bump `num_ctx`.

**First attempt (2026-09-12):**
`python3 scripts/run_write_g6h_required_sections.py`

Model `irac-coach` Q4_K_M, digest `996cd2fac2d6`, `num_ctx` 4096,
`num_predict` 1536. Elapsed 183.897s. Finish `stop` on all four. Artifact
`g6h-required-sections-first-attempt.json`. Engine default remained
`2026-09-10-g5`. G6g artifact was not overwritten. Retries: 0.

| Measure | G6h first attempt |
|---|---|
| Product-clean completion | 4/4 |
| Complete structural attachment | 0/4 |
| Complete diagnostic index vs projected product | 4/4 |
| Correct evidence pairing | Demonstrated failures |
| Tutoring quality | Unresolved, with documented errors |

Every row emitted the keyed `sections` object with every required key.
Product-clean 4/4 is those section comments, not four successful grades.
Index 4/4 is bookkeeping, not correct pairing. Structural attachment
failed because criticism `kind` was omitted. Mixed praise/criticism
comments still receive only one `record_type`. Restoring Application
made the without-MPT invented four-month / clock-reset application
visible again. With-property Application did not credit hostility
through taxes/fence.

Do not overwrite this first attempt. Do not promote G6h. Stop live
generation. Do not start G6i merely to require criticism `kind`.
Working diagnostic contract:
`evals/write/reviews/g6h-diagnostic-contract-2026-09-12.md`.
Grading quality still unaccepted.

Reject if holdout is used, existing students are edited, G6g is
overwritten, G6h is promoted, `num_ctx` is bumped, or the admission
guard is bypassed.
