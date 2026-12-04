# Case Brief Standard (Legaldoomscrolling Write)

How case reading connects to IRAC/CRAC/CREAC/IRREAC practice in this engine.

Legaldoomscrolling Write is the hosted counterpart; keep the same Rule ≠ Holding bridge. Do not merge the repos.

## Non-negotiables

1. **FIRAC / IRAC bones.** Facts → Issue → Rule → Analysis/Reasoning → Conclusion/Holding.
2. **Rule ≠ Holding.** Rule = portable blackletter for any hypo (no party names / dollar figures). Holding = yes/no answer to *this* Issue on *these* facts. Mixing them is the #1 briefing failure — and it shows up as “rule dump that is really a holding” in essays.
3. **Outcome-determinative facts only** in Application. Color that does not move the result is noise.
4. **Reasoning / Application is the exam muscle.** Cold call needs Story + Holding. Graded essays need Rule + element-by-element Application.
5. **Two briefing products (when the user is briefing).** (a) **Cold-call card** — 5 lines. (b) **Study brief** — full headings for lead cases. This engine grades **essays**, not pack briefs — but feedback should still police Rule ≠ Holding.

## Cold-call card

1. **Story** — parties + trigger facts  
2. **Issue** — yes/no legal question  
3. **Rule** — portable blackletter  
4. **Holding** — Yes/No + applied answer  
5. **Why** — one sentence of key reason  

## Essay mapping

| Brief heading | Essay field |
|---|---|
| Issue | `issue` |
| Rule | `rule_statement` (+ `rule_exploration` in IRREAC/CREAC) |
| Reasoning / Why | `application` |
| Holding | `conclusion` (and CRAC/CREAC early conclusion) |

When grading: flag a “rule” that is only a case-specific holding; demand portable elements in Rule and fact mapping in Application. Application still carries the most weight (`irac_engine.py` FEEDBACK_SYSTEM / Write-shaped graders).

## Non-case materials

Policy essays, forms, scripture, and course framing are **not** cases. Do not invent a Holding. Thesis / key points / course use only.
