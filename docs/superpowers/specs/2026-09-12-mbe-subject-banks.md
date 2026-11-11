# MBE subject banks (separate from Write)

**Date:** 2026-09-12
**Status:** Specs only. Not a Write experiment. Not a ship gate for hosted Write.
**Do not:** mix these banks into Write diagnostic acceptance, load irac-coach holdout to author MBE stems, or wait for G7 before starting a bank.

Legaldoomscrolling already ships seven subjects: PR, CivPro, Evidence, CrimPro, WTE (multiple choice); Family and MPT (written). If the product is “full bar,” these five MBE subjects are missing. Each is its own bank project with its own catalog, review file, and compiler job.

Reuse the Evidence Course vs Bar layout only when a subject has two audiences. Keep understanding modes as compiler positions 3 variant / 5 transfer / 2 synthesis, and review substance against those labels before accepting a ten-item rule bank.

## Shared bank contract

Follow [QUIZ_QUALITY.md](../../scripts/data/QUIZ_QUALITY.md). Do not append `STEM_PAD` or pad to 300 characters. A stem is complete when it has a scenario, a concrete legal call ending in `?`, and no boilerplate filler.

Each subject ships as:

- `scripts/data/<id>/catalog.mjs` — rule ids, units, topics
- `scripts/data/<id>/personas.mjs`
- `scripts/data/<id>/u*.mjs` — posts + ten-item quiz bundles
- `subjects/<id>.json` — compiled output
- `docs/quiz-reviews/<id>-<unit>-<date>.md` — authority, dates, remaining uncertainty
- an entry in `subjects.json`

IDs and quiz schema stay stable once a rule ships. `npm test` / `npm run gate` remain the product regression gate. Write extract-then-grade findings never block or pass an MBE bank.

## Contracts

- **Audience:** MBE / MEE overlay. Majority UCC Article 2 and common-law contract where the split matters.
- **First units:** formation (offer, acceptance, mailbox, consideration, promissory estoppel); defenses (SOF, mistake, misrepresentation, duress, unconscionability); terms and parol evidence; performance, conditions, and excuse; breach and remedies (expectation, specific performance, UCC 2-207 / 2-206).
- **Do not:** import irac-coach `evals/write/contracts_mailbox.json` as a live quiz until a human reviews it. That fixture is an AI-authored Write eval, not an MBE stem.

## Torts

- **Audience:** MBE. Intentional torts, negligence (duty, breach, causation, damages), defenses, strict liability, products, vicarious liability, dignitary and land torts.
- **First units:** battery/assault/IIED/false imprisonment; negligence duty and standard of care; actual and proximate cause; defenses and immunities; products and strict liability.
- **Do not:** treat `evals/write/torts_battery_long.json` as a quiz source without review.

## Property

- **Audience:** MBE. Estates, future interests, concurrent estates, landlord-tenant, recording, mortgages, easements, covenants, adverse possession.
- **First units:** present and future estates; concurrent estates and partition; recording and bona fide purchasers; mortgages and foreclosure; adverse possession (open, exclusive, hostile, continuous — do not invent a limitations number).
- **Do not:** load the frozen G6d property pair into the product bank. That pair is a Write diagnostic, not a quiz item.

## Criminal Law

- **Audience:** MBE (substantive). Actus reus, mens rea, homicide, other crimes against person and property, inchoate, parties, defenses. Constitutional criminal procedure is already `crimpro`.
- **First units:** mens rea and mistake; homicide ladder; theft/larceny/embezzlement/false pretenses/robbery; inchoate crimes; defenses (self-defense, insanity, intoxication).
- **Do not:** confuse this bank with CrimPro. Keep Fourth/Fifth/Sixth Amendment questions in `crimpro`.

## Constitutional Law

- **Audience:** MBE. Judicial review and justiciability, federalism, separation of powers, due process, equal protection, First Amendment, state action.
- **First units:** justiciability; Commerce Clause and federal power; due process (procedural and substantive); equal protection tiers; speech and religion.
- **Layout:** consider Course vs Bar later if a Con Law course track is added. Do not block the first MBE bank on that layout.

## Acceptance

A bank is shippable when:

1. Every rule has ten questions and the 3/5/2 mode positions, with editorial review that the modes match the work.
2. A quiz-review Markdown exists for the units that shipped.
3. `npm test` and `npm run gate` pass, including no `STEM_PAD` in compiled Evidence/CrimPro/WTE-style output.
4. Write grading quality is **not** used as a criterion.

Author one subject at a time. Contracts first if a single next bank is needed.
