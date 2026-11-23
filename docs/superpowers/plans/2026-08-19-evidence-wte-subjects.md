# Evidence + Wills/Trusts/Estates Subjects

> **For agentic workers:** Generate original teaching copy. Do not paste textbook prose. Do not commit unless the user asks.

**Goal:** Ship two new Legaldoomscrolling subjects at Civ Pro / PR depth: Evidence (MBE) and Wills, Trusts & Estates (UBE / course).

**Architecture:** Compact unit bundles in `scripts/data/{evidence,wte}/uNN.mjs` compile into `subjects/{evidence,wte}.json` via `scripts/build/build-new-subjects.mjs`. App loads them from `subjects.json`.

**Tech Stack:** Vanilla JS, subject JSON, Node validator (`tests/validate-subjects.mjs`).

## Global Constraints

- Every rule has exactly 10 quiz questions: 3 variant, 5 transfer, 2 synthesis (modes assigned by compiler).
- Quiz stems ≥ 300 characters, end with `?`, no `Rule \d`, `MR \d`, `§`, or `U.S.C.` (compiler sanitizes; still do not write those in stems).
- Four options; compiler places the correct answer on indices `[0,0,1,1,1,2,2,2,3,3]`. In bundle source, put the **correct option first**.
- Options of similar length (correct must not be strictly longest in >40% of a subject).
- No letter references like "option (A)" in explanation/distractorNote.
- No banned mail-merge phrases from `tests/validate-subjects.mjs`.
- Comment bodies unique (no comment text more than twice in a subject).
- ≥ 8 personas; every persona appears in some post or comment.
- One thread post per rule: 3 cards, 3 comments, `media.format = "steps"` with 3 steps.
- Original hypos. Accurate FRE / UPC / UTC blackletter. No copyrighted book text.
- Evidence units 1–10 follow Best E&E chapters. WTE units 1–12 follow the Dukeminier 8e TOC (Ch 1–2 from the page proofs; later units from standard UPC/UTC doctrine).
- Do not modify `subjects/civpro.json` or `subjects/pr.json`.
- Do not commit PDFs in `new /`.

## Files

- Modify: `subjects.json`, `app.js` (`unitLabel`), `tests/validate-subjects.mjs`, `.gitignore`
- Create: `scripts/lib/subject-bundle.mjs`, `scripts/build/build-new-subjects.mjs`
- Create: `scripts/data/evidence/*`, `scripts/data/wte/*`
- Create: `subjects/evidence.json`, `subjects/wte.json` (generated)
