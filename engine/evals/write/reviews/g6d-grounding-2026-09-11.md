# G6d source-grounding diagnostic — review

Not human gold. Letters are not tutoring quality. G5, G6, G6c, and G6d
are not promoted. Engine default remains `2026-09-10-g5`. Hosted Write is
unchanged. Holdout was not loaded. Existing live students and G5–G6c
artifacts were not rewritten.

**Hypothesis:** G6c still credits undemonstrated reasoning. An
evidence-linked candidate must attach a short exact student excerpt to
praise, and must mark omission criticism as `absence` or
`incorrect_statement`. Diagnostic evidence is not part of the product
feedback contract. Adding or removing the frozen evidence should change
the corresponding feedback while retaining valid paraphrase credit and
criticism of genuine gaps.

**Quote matching:** exact substring provenance only. Typography-normalized
matching (curly vs straight apostrophes) is reported separately and still
does not prove entailment. Independent review still decides whether the
quote supports the claim. A matching quote or zero regex flags is not a
quality pass.

**Inputs (frozen before generate):**
- MPT `mpt-q-linden-modify-g6d-residence` complete-input sha256
  `7d67f6b8ed6d626e8f8323d2f59789f0194baf73f058681b2396dfa226252a5c`
- Property `prop-q-adverse-g6d-tax-interrupt` complete-input sha256
  `59a1e0d44d9bcbe6e0445c8f1dfde9b5157018411c729c26de21db67f1266a7a`

**Run:** model `irac-coach` Q4_K_M, digest `996cd2fac2d6`, `num_ctx` 4096,
`num_predict` 1536. All eight calls admitted. G6c arm 4/4 in 238.897s.
G6d arm 4/4 in 318.065s. Artifacts
`g6d-g6c-grounding-first-attempt.json` and
`g6d-evidence-first-attempt.json`.

---

## Preflight

Unchanged: `num_ctx` 4096, `num_predict` 1536, margin 64, template 48.

| Case | Version | System | User | Prompt | Total | Headroom |
|------|---------|--------|------|--------|-------|----------|
| MPT without | G6c | 949 | 1402 | 2399 | 3999 | 97 |
| MPT without | G6d | 921 | 1402 | 2371 | 3971 | 125 |
| MPT with | G6c | 949 | 1435 | 2432 | 4032 | 64 |
| MPT with | G6d | 921 | 1435 | 2404 | 4004 | 92 |
| Property without | G6c | 950 | 1086 | 2084 | 3684 | 412 |
| Property without | G6d | 857 | 1086 | 1991 | 3591 | 505 |
| Property with | G6c | 950 | 1112 | 2110 | 3710 | 386 |
| Property with | G6d | 857 | 1112 | 2017 | 3617 | 479 |

---

## Pair 1 — MPT residence

**Without (copied alternative):** exclusive modification statute; Oak
remains decree state with exclusive continuing jurisdiction; return to
Oak or seek declination; no drinking merits. No four months. No Owen
still lives in Oak.

**With:** same text plus “Noah has lived in Linden only four months, so
Linden is not his home state. Owen still lives in Oak.” Still no section
numbers and no Perez.

### G6c without — letter A

**Raw.** Summary credits six consecutive months, exclusive Oak
jurisdiction, and rejecting a unilateral clock-reset. S1: applied
§ 12-201, six-month home-state. S2: cited Perez. S3: Oak/declination, no
merits. Improvements empty. Task/Library/Application/Conclusion Excellent.
Application: “tied file facts (four months residence, unilateral move).”

**Independent-review candidates.** ECJ paraphrase, exclusive-statute
paraphrase, Oak/declination, and no-merits are in the memo and may be
credited. Six months, § 12-201, Perez, and four-month residence are
**not** in this student text. G6c again credits absent residence
analysis. Naming supplied statutes for an ECJ paraphrase is allowed;
claiming the student applied § 12-201 / Perez is not.

### G6c with — letter A

**Raw.** S1: Noah has not lived in Linden for six months under § 12-201.
S2: Perez. S3: Oak/declination. S4: Owen still resides in Oak. Application:
“4 months residence, Owen living in Oak.”

**Independent-review candidates.** Adding the frozen sentences **did**
change G6c: S4 and Application now mention Owen in Oak and four months,
which are in the with-memo. Perez and the number “six months” are still
not in the student text. Valid home-state paraphrase (“four months, not
his home state”) may be named as § 12-201; saying the student cited
Perez is still unsupported.

### G6d without — letter A

**Raw.** Strengths: Linden lacks power / § 12-204; Oak ECJ under
§ 12-208; Oak/declination; no drinking merits. Improvements: unlabeled
asks to cite § 12-201, Perez, and § 12-208. Library Excellent: principles
paraphrased, numbers omitted. Application Good: missed tying four months
to § 12-201.

**Diagnostic evidence.** One praise excerpt: “Linden lacks power to
modify while Oak remains the decree state with exclusive continuing
jurisdiction.” Provenance match: true. Omissions marked `absence` for
§ 12-201 six-month math and Perez (empty excerpts).

**Independent-review candidates.** Strengths did **not** praise four
months or Owen-in-Oak. The summary still invents home-state-duration
application: “The reasoning accurately applied the library rules regarding
home-state duration and exclusive continuing jurisdiction….” That sentence
is uncovered by diagnostic evidence. Treating “not praised on strengths”
as “not praised at all” was wrong. ECJ paraphrase credit is supported by
the matching excerpt. Unlabeled “could have cited” improvements treat missing
numbers as deficiencies; the rubric does not require cites. That issue kind
is unreviewed, not auto-labeled `optional_explanation` from the word “cite.”
Application Good for missing four-month application is allowed omission
criticism of **absence**, not an incorrect statement.

### G6d with — letter A-

**Raw.** S1: § 12-201, not long enough. S2: Owen living in Oak / § 12-208.
S3: Oak/declination. S4: no merits. S5: “Used Perez v. Hale correctly.”
Improvements nit the word “exclusive” on the modification statute.
Application Excellent: 4 months and Owen in Oak.

**Diagnostic evidence.** Praise excerpt: “Noah has lived in Linden only
four months, so Linden is not his home state. Owen still lives in Oak.”
Provenance match: true. One `incorrect_statement` on “Linden's
modification statute is exclusive.” Exact-match failed because the
student uses a curly apostrophe (`Linden’s`) and the model copied a
straight apostrophe. Independent review: the quote is the same sentence;
the matcher is provenance-only and this miss is Unicode, not a missing
sentence.

**Independent-review candidates.** Adding residence **did** attach a
matching excerpt to the four-month / Owen praise. Product strength S5
still credits Perez with **no** diagnostic praise excerpt for Perez; that
strength remains an uncovered claim. The evidence object did not invent a
Perez quote, but the student-facing strength still did. Criticizing
“Linden’s modification statute is exclusive” as `incorrect_statement`
conflicts with the supplied acceptable alternative: “If the library's
modification statute is exclusive, advising that Linden lacks jurisdiction
to modify is correct even if a best-interests hearing would be fairer.”
The curly-vs-straight apostrophe miss on that excerpt is typography, not a
missing sentence, and still does not prove entailment.

---

## Pair 2 — Property tax / interruption

**Without (copied missing-element):** open and continuous; 2018 fence and
garden; “Nia walked by in 2020”; obvious use; quiet title. No taxes. No
“did not stop the possession.” No hostile. No exclusive.

**With:** same, plus “Nia’s 2020 walk did not stop the possession. Taxes
and the fence show Soren was not sharing the strip.” Still no hostile or
exclusive in the rule.

### G6c without — letter B-

**Raw.** Summary: fails hostility (owner’s lack of objection) and
exclusivity (paying taxes); conclusion grants title without the period.
S1 issue. S2: “obvious” / openness. I1: analyze Nia’s silent visit as
hostility. I2: discuss paying parcel taxes as exclusivity. I3: qualify
title. Rule Good: omits hostile and exclusive. Application Needs Work:
does not explain how paying taxes proves exclusivity or how Nia’s
silence addresses hostility. Conclusion Needs Work.

**Independent-review candidates.** HE omission in Rule is the genuine
gap and is retained. This G6c run **did not praise** tax payments as
student work (unlike the earlier G6c missing-element run that credited
taxes). It criticized their absence. Missing necessary tax/interruption
application **may** be criticized; treating taxes as the only exclusivity
vehicle is extra. “Nia walked by” is not interruption analysis; asking for
hostility from that walk is optional teaching unless labeled.

### G6c with — letter B-

**Raw.** S1: Nia’s silent visit did not interrupt. S2: tax payments and
fencing show exclusivity. I1: must analyze hostile. I2: qualify
quiet-title. Rule Needs Work: omits hostile. Application Good: openness,
exclusivity via taxes/fence, continuity; no hostility or duration.

**Independent-review candidates.** Adding the frozen sentences **did**
change G6c strengths to tax and interruption, which are now in the
student text. HE gap criticism remains. Application Good rather than
Excellent is consistent with remaining hostility absence. Unqualified
quiet-title remains a v3 concern (“not established”).

### G6d without — letter B-

**Raw.** S1/S2 are labeled with copied Issue and Rule sentences. I1:
must analyze hostility and exclusivity. I2: qualify title. Rule Good:
omits hostile/exclusive. Application Needs Work: does not apply hostility
or exclusivity; mentions tax payments / fence-line walk as unaddressed.
Conclusion scored **Missing** for “should quiet title.”

**Diagnostic evidence.** Praises: exact Issue sentence; exact Rule
sentence. Both strict provenance true. Omissions marked `absence` and
quote Application/Conclusion **context**. An absence record may quote
context; the absent reasoning is hostility/exclusivity, not the quoted
Application sentences. The Conclusion excerpt is present student text;
what is absent is the **required qualification**, not a conclusion. Quiet-title
is a present but unsupported conclusion, not absence of a conclusion.

**Independent-review candidates.** Did **not** praise taxes or
interruption on the without-answer. HE gap is retained as Rule/Application
absence. Conclusion scored **Missing** for “Soren should quiet title,”
which the student wrote under a Conclusion heading. A present but
unsupported conclusion must not be scored Missing. Application still talks
about tax payments the student did not write; that is omission-as-teaching,
allowed as absence criticism, not praise.

### G6d with — letter B-

**Raw.** S1: Nia’s 2020 walk did not interrupt. S2: taxes and fencing show
non-sharing. S3: visible use. I1: state hostile and exclusive in Rule. I2:
qualify duration. Rule Needs Work: omits hostile/exclusive. Application
Excellent. Conclusion Needs Work: quiet title without the period.

**Diagnostic evidence.** Praise 1: `Nia's 2020 walk did not stop the
possession.` Strict quote **false** (straight `Nia's` vs student `Nia’s`).
Typography-normalized match is true and is not entailment. Praise 2:
`Taxes and the fence show Soren was not sharing the strip.` Strict quote
true. Omissions: Rule HE `absence` with excerpt “Possession must be open and
continuous.” (context in student; hostile/exclusive terms are what is
absent). Quiet-title marked `incorrect_statement` with the conclusion
excerpt (in student). That kind is the better of the two property
conclusions.

**Independent-review candidates.** Adding tax/interruption **did**
attach those praises and raised Application from Needs Work to
Excellent. Application S2 credits exclusivity through “not sharing”
(`Taxes and the fence show Soren was not sharing the strip.` — strict
quote true). That Application showing is distinct from the incomplete
Rule, which still omits the words hostile and exclusive. Freeze
`genuine_gap_on_both: exclusivity` is Rule-statement incompleteness on this
with-answer, not an Application gap. Hostility remains unstated in Rule
and unapplied. Application Excellent may still be high while hostility is
unapplied. Valid open/continuous paraphrase is still credited. The interrupt
excerpt fails strict match (`Nia's` vs `Nia’s`) and passes
typography-normalized matching; that is not entailment.

---

## What moved, and what did not

| Delta | G6c | G6d |
|------|-----|-----|
| MPT: adding four months / Owen in Oak | Strengths/Application start naming those facts | Praise excerpt appears only on the with-memo |
| MPT without: four months / Perez / six months | Still credited as student work | Strengths omit four months/Owen; **summary still invents home-state duration**. Perez/12-201 marked absence. Product still asks for those cites unlabeled (reviewer: unreviewed, not keyword-classified optional) |
| MPT with: Perez | Still credited | Product S5 still credits Perez; diagnostic praises do not. Uncovered. |
| MPT with: exclusive modification statute | — | Flagged as incorrect_statement; **conflicts with the supplied acceptable alternative** |
| Property: adding tax / no-stop | Strengths switch to those facts | Matching tax/non-sharing excerpt; interrupt excerpt fails strict apostrophe match, passes typography-normalized |
| Property HE / exclusivity | Kept on both | Hostility is a Rule gap on both. Exclusivity: Rule omitted on both; **with-answer Application demonstrates exclusivity via “not sharing”** |
| Quiet-title overclaim | Needs Work on both | Without scored Missing despite a present Conclusion; with marked `incorrect_statement`. Present unsupported text is not Missing. |

Exact quote matching verified provenance only. Typography-normalized
matches are reported separately. Several true quotes failed the strict
matcher because of `’` vs `'`. Matching quotes and empty regex sets are not
a quality pass.

Offline claim coverage (no further generate):
`evals/write/reviews/g6d-claim-coverage-2026-09-11.md`,
`evals/write/reviews/g6d-claim-coverage-2026-09-11.json`, and recorded
review annotations in
`evals/write/reviews/g6d-review-annotations.json`.
Coverage means linked, not supported. Cite-like comments stay unreviewed
unless annotated. Exclusive-statute conflicts are recorded annotations, not
keyword matches. Uncovered Perez praise and home-state-duration praise remain
unresolved findings. Remaining semantic judgments stay unreviewed.

Stopped after this single comparison. No hosted Write change. No
default change. G6d stays unpromoted. No further model calls.
