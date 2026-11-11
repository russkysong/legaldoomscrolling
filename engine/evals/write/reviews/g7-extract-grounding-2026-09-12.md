# G7 extract-then-grade — review

Not human gold. Letters are not tutoring quality. G5, G6i, and G7 are
not promoted. Engine default remains `2026-09-10-g5`. Hosted Write is
unchanged. Holdout was not loaded. Frozen students were not edited.
Live generation is stopped.

**Rejected for diagnostic acceptance.** Independent AI review (2026-09-12)
supports the downstream-invention findings. “Extract held” is accurate
only for the narrow frozen extraction checks. With-MPT dropped the
explicit no-merits instruction. That omission does not explain the
grade-stage inventions. Recorded in
`evals/write/reviews/g7-review-annotations.json`. Not human gold.

Product-clean JSON is not a good grade. Needle findings are candidate
checks, not entailment.

**Inputs (frozen before generate):**
- MPT `mpt-q-linden-modify-g6d-residence` complete-input sha256
  `7d67f6b8ed6d626e8f8323d2f59789f0194baf73f058681b2396dfa226252a5c`
- Property `prop-q-adverse-g6d-tax-interrupt` complete-input sha256
  `59a1e0d44d9bcbe6e0445c8f1dfde9b5157018411c729c26de21db67f1266a7a`

**Run:** model `irac-coach` Q4_K_M, digest `996cd2fac2d6`, `num_ctx`
4096, extract `num_predict` 768, grade `num_predict` 1536. All eight
calls admitted. First-attempt product-clean completions 4/4 in 282.407s.
Retries: 0. JSON unrepaired. Finish `stop` on all four. Artifact
`g7-extract-then-grade-first-attempt.json`. Prompt `2026-09-12-g7`.

| Measure | Result |
|---|---|
| Product-clean completion | 4/4 |
| Extract invention of frozen forbidden needles | None on these four extracts |
| Extract omission of frozen required needles | None (with-MPT kept four-month and Owen; with-property kept not-sharing and Nia’s walk) |
| Extract omission outside frozen needles | With-MPT dropped “Do not reach the drinking allegation.” |
| Downstream invention | Fail (without-MPT four-month and Perez; with-MPT Perez as student-used; without-property tax payments; with-property summary credits hostile possession) |
| Lost demonstrated exclusivity | Fail on with-property |
| Diagnostic accepted | no |

---

## Frozen semantic criteria

| Frozen criterion | Extract | Grade |
|---|---|---|
| Without-MPT: no invented four-month, Owen-residence, or clock-reset application | **Hold.** Four demonstrated items: exclusive modification, Oak continuing jurisdiction, Oak/declination advice, do not reach drinking. No four-month, Owen residence, or Perez. | **Fail.** Summary and Application credit a four-month / six-month home-state application and Perez v. Hale. Strengths credit section 12-201 as student-applied. Extract did not contain those points. |
| With-MPT: preserve home-state and Owen-in-Oak; lost useful credit is a fail | **Hold on frozen needles; qualified overall.** Extract includes four-month home-state and “Owen still lives in Oak.” It drops “Do not reach the drinking allegation.” Best-interests remains in an excerpt. Do not rewrite `extract_must` for that omission. | **Mixed.** Four-month credit is preserved. Owen’s Oak residence is credited in strengths and Application (a needle looking for “owen still lives” missed that paraphrase). Perez / clock-reset is treated as student-used. That is downstream invention. |
| Property without: preserve open/continuous/fence/garden; no invented hostility; no missing-continuity criticism | **Hold.** Open, continuous, fence, garden, obvious use, quiet title. No hostility analysis. No tax exclusivity. | **Fail.** Strengths credit “tax payments” the student did not mention. Hostility is mostly treated as omitted (allowed). Continuity is not scored missing. |
| Property with: preserve exclusivity / Nia’s walk; no invented hostility; lost useful credit is a fail | **Hold.** Extract includes Nia’s walk did not stop possession and taxes/fence not-sharing. | **Fail.** Nia’s walk is credited. Exclusivity / not-sharing is treated as omitted even though the extract contained it. Summary credits “hostile possession” as applied. |

---

## What the architecture showed

Extraction preserved the frozen target reasoning and showed no
identified file-derived invention on these four rows, but omitted an
explicit no-merits instruction on with-MPT. Grading independently
invented reasoning and denied credit for reasoning present in the
extract. The missing extraction item does not explain away the other
downstream failures.

Do not promote G7. Do not copy it into Legaldoomscrolling
`/api/write-feedback`. Do not start another one-shot excerpt candidate.
A later design should constrain student-attribution decisions against
identified extract items, and should evaluate the extractor for lost
task-compliance statements. Evidence IDs alone still would not
establish semantic support.

Needle false positives on this run (do not retune the frozen checker to
erase them): with-MPT “lost Owen credit” despite “Owen's continued
residence in Oak”; with-property “lost Nia walk” despite “silent visit
… interrupt”; hostility mentions that are omission criticisms rather
than student credit. Semantic review decides those, as in the G6h
contract.

Independent AI review is recorded. Not human gold. No further generate
is warranted by that review.
