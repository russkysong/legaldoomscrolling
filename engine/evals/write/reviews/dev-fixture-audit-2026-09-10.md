# Development fixture audit (2026-09-10)

All cases remain `ai_authored_awaiting_human`. This is not human gold.
G5 student answers and live artifacts were not rewritten.

## Adverse possession (`property_adverse.json`)

**Defect in the G5 inputs:** facts say the problem supplies no limitations
period. The G5 reference still required possession “for the limitations
period” and treated 2018–2026 as satisfying that element. The paraphrase
control omitted any years qualification, so the positive control and the
reference disagreed.

**Rejected correction (`fixture_version` `2026-09-10-g5-v2`, archived):**
deleted the duration requirement instead of keeping it and noting that the
governing period is not supplied. Not requiring a numerical period or statute
citation is different from ignoring whether the required period elapsed.
Historical copy: `evals/write/archive/property_adverse.g5-v2.json`.

**Live `fixture_version` `2026-09-10-g5-v3`:** keep the facts and frozen
student answers. The reference keeps the statutory-period requirement and
states that the facts supply neither the governing period nor enough
information to determine that title vested. The rubric forbids inventing a
number or citation, distinguishes continuity from duration, and does not
treat an unconditional title conclusion as established by the supplied
dates. The paraphrase student is a paraphrase-recognition test, not a
complete-answer gold. Historical G5 live inputs remain in
`evals/write/archive/property_adverse.g5.json`.

**Needs human review:**
- Which jurisdiction’s period governs, and whether 2018 through a 2026 suit
  could satisfy it. The fixture names none. California, for example, requires
  five continuous years plus specified tax payments
  ([CCP 325](https://leginfo.legislature.ca.gov/faces/codes_displaySection.xhtml?lawCode=CCP&sectionNum=325.)).
- Whether “without the owner’s permission” / “not sharing” is an adequate
  hostility / exclusivity paraphrase.
- Whether the missing-element and wrong-year planted defects are the only
  intended gaps.

## Other development fixtures

| File | Finding | Human review |
|------|---------|--------------|
| `contracts_mailbox.json` | Prompt/facts timing already versioned (`v2`; archive `v1`). | Whether Tuesday-morning dispatch / Tuesday-afternoon revocation is the intended hypo. |
| `mpt_linden.json` | Rubric: outside authority is a miss. It does not require explicit section numbers for a paraphrase. | Confirm closed-universe ≠ mandatory cites. |
| `family_layers.json` | Two-call prompt; course essay is not law. Alternative uses public-policy exception. | Whether FFCC must appear in a strong answer. |
| `torts_battery_long.json` | No statute supplied; Restatement not required. | Joke / no-injury treatment. |
| `crim_larceny.json` | No statute supplied; weak answer is a true gap. | Dumpster-as-intent teaching. |
| `holdout/contracts_consideration.json` | Not loaded. Empty `student_alternative`. | Do not use in prompt tuning. |

## Classification reminder

Separate unsupported praise, false attribution, invented required
corrections, labeled optional-word matches, and candidate findings.
Regex hits do not establish rubric support. Do not treat every
suggestion beyond a planted defect as an error.
