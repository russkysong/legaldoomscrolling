# Legal content review ledger

Reviewed corrections on October 2, 2026. Review used the ordinary Codex model with primary authority, not Astra for Law.

| Affected content | Governing authority/version | Review and verification |
|---|---|---|
| Evidence `ev-613-prior-statements` feed/cards/comments/quiz and matching blackletter | FRE 613(a), (b), amended effective December 1, 2024; [official rules, p. 28](https://www.uscourts.gov/sites/default/files/2025-02/federal-rules-of-evidence-dec-1-2024.pdf) | Correct default sequence: explanation/denial and adverse examination opportunities precede extrinsic proof unless court orders otherwise; opposing-party statements exempt. Question 2's old sequencing key corrected; related explanations reconciled. Existing semantic regression verifies reviewed source/output. |
| Family `fam-premarital`, original-UPAA support-waiver explanations and reference models | Original UPAA 6(b), 1983; [ULC act collection](https://www.uniformlaws.org/committees/community-home?CommunityKey=2e456584-938e-4008-ba0c-bb6a1a544400), corroborated by [Maine 608(2)](https://legislature.maine.gov/statutes/19-A/title19-Asec608.html) | Ordinary later hardship does not replace signing-day validity, but waiver-caused public-assistance eligibility permits narrowly necessary support. Generated bank rebuilt from family source. |

## Before expanding or publishing legal content

Edit the canonical builder/bundle, identify governing regime and version, compare the proposition and keyed result against actual primary text, rebuild the bank, and run the existing gate. Record affected IDs and review scope here. Keep model UPC/UTC text distinct from state enactments and common-law rules. A PDF/HTML derivative is an output, not independent authority.

## Scope

The October 25, 2026 Recall/feed and quiz pass is recorded in
[`quiz-reviews/2026-10-25-content-polish.md`](quiz-reviews/2026-10-25-content-polish.md).
It documents recovered text, 36 explicitly sourced Recall cards (one row each in its source table), 57 PR corrections
(the quiz IDs listed under "Additional focused PR review" in that file), and
independent reviews of changed Evidence, WTE, and Criminal Procedure questions.

- The banks hold 5560 quiz entries: 5460 multiple-choice question keys (PR 1210, Civil Procedure 1310, Evidence 1260, Criminal Procedure 660, WTE 1020) and 100 written items (Family 88, MPT 12). Count: `node scripts/check/count-question-keys.mjs`.
