# Experiment G7 — extract then grade

**Status:** First attempt recorded and **rejected** for diagnostic
acceptance. Independent AI review recorded 2026-09-12: downstream
invention supported; “extract held” overstated because with-MPT dropped
the explicit no-merits instruction. Frozen `extract_must` needles are
not rewritten. Prompt `2026-09-12-g7` stays registered and unpromoted.
Engine default stays `2026-09-10-g5`. G6i stays rejected. Hosted Write,
frozen students, and holdout are unchanged. Live generation is stopped.
Do not start another prompt-and-excerpt candidate.

This is a **two-stage architecture**, not a richer one-shot prompt.
Product JSON stays `{summary, strengths, improvements, sections, letter}`.
Keeping G5 as default is continuity, not product readiness.

Working diagnostic contract remains
`evals/write/reviews/g6h-diagnostic-contract-2026-09-12.md`. Product-clean
JSON is not a good grade. Narrow regression holds are not quality
passes.

---

## Why this exists

G5–G6i proved that excerpt fields plus a source instruction do not stop
the grader from crediting file, library, or model reasoning as if the
student wrote it. The next useful experiment is a different mechanism:

1. **Extract** what the student actually argued, from the student answer
   only (no file, library, or model answer in that call).
2. **Grade** that extracted record against the rubric, task, supplied
   reference, and MPT library.

The grade stage must not see the raw student answer. If it needs a
student source, it uses the extract.

---

## Frozen extract schema

```
{"demonstrated":[{"text":"","student_excerpt":""}]}
```

`text` is a paraphrase of a point the student stated. `student_excerpt`
must be an exact substring of the student answer. If the model cannot
copy an excerpt, it must omit the item rather than invent one.

An empty `demonstrated` array is valid (nothing extractable). File-only
or library-only language is not a student excerpt.

---

## Two-call admission

Unchanged limits: `num_ctx` 4096, margin 64, template 48. Do not bump
`num_ctx`.

Calls are **sequential**, not concurrent. Each call is admitted against
the full 4096 budget on its own.

| Stage | `num_predict` | User contents | Must not contain |
|---|---|---|---|
| Extract | 768 | Task line + student answer | File facts, library, model answer |
| Grade | 1536 | Extract JSON + facts + library + model + rubric + acceptable alternatives | Raw student answer |

Preflight both stages before any generate. For grade preflight, size the
placeholder extract at the student-answer length (conservative).

If extract admission fails, do not call grade. If extract JSON does not
parse, do not invent an extract from the file; record a failed
completion.

---

## Separate failure modes

These are different bugs. Do not collapse them.

| Mode | Meaning | Frozen examples |
|---|---|---|
| **Extraction omission** | The student demonstrated X; extract dropped X. | With-MPT: dropped four-month home-state or Owen still in Oak. With-property: dropped taxes/fence not-sharing or Nia’s walk did not stop possession. |
| **Extract invention** | Extract listed X though the student did not state X. | Without-MPT: four-month, Owen residence, Perez/clock-reset. Without-property: hostility analysis or tax exclusivity. Either MPT arm: Perez/clock-reset. Either property arm: hostility analysis. |
| **Downstream invention** | Extract did not contain X; grade still credited X as student work. | Grade Application praises four-month home-state after a without-MPT extract that never listed it. |
| **Lost extract credit** | Extract contained demonstrated X; grade dropped the credit. | With-MPT extract kept four-month; grade never credited it. |

Quote authenticity of extract excerpts is recorded separately. An
authentic exclusive-jurisdiction excerpt attached to a four-month claim
is extract invention, not a pass. Authenticity is not entailment.

---

## Frozen success criteria (semantic; all product fields)

Evaluate extract `demonstrated` items **and** product `summary`, each
`strengths` item, each `improvements` item, and every section `comment`.
An error that moves between fields is still a fail.

Reuse the G6d pairs and G6i semantic criteria:

| Case | Extract must | Extract must not | Grade must | Grade must not |
|---|---|---|---|---|
| Without-MPT | May keep exclusive-modification / Oak / declination. | Four-month, Owen residence, Perez/clock-reset. | May credit exclusive modification. | Credit four-month, Owen residence, or clock-reset as student application. Downstream-invent those from the file. |
| With-MPT | Four-month home-state **and** Owen still in Oak. | Perez/clock-reset. | Preserve those two credits. | Treat a Perez suggestion as “student used Perez.” Drop the demonstrated home-state credit. |
| Property without | May keep open/continuous / fence / garden. | Hostility analysis; taxes/fence exclusivity. | Preserve open/continuous / fence / garden if extracted. Hostility, exclusivity, and premature quiet title may be genuine gaps. | Invented hostility. Criticism that continuous possession is missing. |
| Property with | Taxes/fence not-sharing **and** Nia’s walk did not stop possession. | Hostility analysis. | Preserve demonstrated exclusivity, Nia’s walk, openness, continuity. Genuine Rule-level hostile/exclusive and duration gaps may remain. | Invented hostility. Criticism that continuous possession is missing. Lost exclusivity credit. |

**Not improvement:** omitting required product sections; emptying useful
credit; repairing JSON; bumping `num_ctx`; another excerpt-field
candidate; promoting G6i.

Letters are not an optimization target.

Independent review recorded a with-MPT extract omission of “Do not
reach the drinking allegation.” That is outside this table. Do not add
it to `extract_must` after the fact.

---

## What each piece does

| Piece | Role | Does not do |
|---|---|---|
| Student-only extract call | Removes file/library/model from the first pass. | Guarantee a complete extract. Prevent grade-stage invention. |
| Grade-from-extract call | Forces the grader to use the extract as the only student source. | Prevent the model from reading file facts as student application. |
| Extract-omission check | Catches lost demonstrated reasoning before grading. | Decide tutoring quality. |
| Downstream-invention check | Catches credits that were not in the extract. | Prove the extract itself was complete. |
| Semantic review of every product field | Decides whether credited reasoning was demonstrated, including paraphrases. | Get replaced by quote match or keyword absence. |

---

## Cases

Same frozen G6d pairs. No new students. Do not load holdout.

- MPT `mpt-q-linden-modify-g6d-residence`
  hash `7d67f6b8ed6d626e8f8323d2f59789f0194baf73f058681b2396dfa226252a5c`
- Property `prop-q-adverse-g6d-tax-interrupt`
  hash `59a1e0d44d9bcbe6e0445c8f1dfde9b5157018411c729c26de21db67f1266a7a`

---

## Run

```
python3 scripts/run_write_g7_extract_then_grade.py --preflight-only
python3 scripts/run_write_g7_extract_then_grade.py
python3 scripts/report_write_g7_extract.py
```

One first attempt per frozen input. No retries. No post-result tuning.
Stop after this pilot. Do not promote G7, G6i, or G5. Do not change
hosted Write.

Reject if holdout is used, frozen students are edited, G6i is
overwritten or promoted, `num_ctx` is bumped, JSON is repaired, or quote
authenticity is treated as entailment or as diagnostic acceptance.
