# Outline Generation Rules

These rules govern how Legaldoomscrolling Write synthesizes built-in outlines from public sources. No commercial outlines are used.

## Core principles

1. **Synthetic only**: paraphrase, compress, and reorganize. Never copy a source sentence verbatim beyond a short statutory phrase.
2. **Source-attributed**: each outline includes a metadata block listing relevant source ids from `research/sources.json`.
3. **Concise and exam-focused**: 2,000–4,000 words max per subject. Target the tested topics, not a hornbook.
4. **Stable public citations**: cite statutes (e.g., UCC § 2-207), Restatement sections, landmark cases, and public legal explainers. Do not invent cases or citations.
5. **Majority rule first**: state the majority/MBE-tested rule, then note minority/common exceptions where exam-relevant.
6. **Mark uncertainty**: if a point is doctrinally unsettled, say so explicitly.

## Required outline sections

For each major topic:
- **Black-letter rule** in 1–2 sentences.
- **Elements** as a list.
- **Common exceptions / defenses**.
- **Exam triggers** — fact patterns that usually raise the issue.
- **Common student mistakes** — traps the grader watches for.
- **Citation anchors** — public statute sections, Restatement sections, or well-known cases.

## Forbidden content

- Long quotations from commercial outlines or treatises.
- Invented case names or citations.
- Copyrighted bar-prep explanations.
- Legal advice language ("you should," "the court must rule that").
- Treatise-length historical background.

## Generation workflow

1. Identify the tested sub-topics for the area (see `irac_engine.py` `AREA_TOPICS`).
2. For each sub-topic, recall/verify the public black-letter rule and elements.
3. Paraphrase the rule and note one or two public authorities.
4. Add exceptions/defenses and exam triggers from public bar-exam patterns.
5. Add common student mistakes from open writing-center guidance.
6. Keep total length within the cap.
7. Add AI-generated disclosure and source metadata block at the top.

## Citation style

- Statutes: `UCC § 2-207`, `FRE 801(a)`, `28 U.S.C. § 1332(a)`, `5 U.S.C. § 706`.
- Restatements: `Restatement (Second) of Contracts § 24`.
- Cases: `Marbury v. Madison, 5 U.S. (1 Cranch) 137 (1803)` for landmark cases; omit full citations for well-known cases if space-constrained, but never invent them.
- Public explainers: cite source id in metadata, not inline unless necessary.
