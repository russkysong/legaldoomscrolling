# Quality + feed vibe pass — 2026-09-09

Scope: bank bugfixes + feed vibe layer (not a volume loop). Volume remains capped at loop 11 (`a276ea4` baseline counts).

## Bank fixes
- FRE 613: corrected timing teaching (opportunity required, need not chronologically precede extrinsic proof); hook + vibe comments.
- Family UPAA `fam-q-prenup-1`: disclosure model now uses the statutory AND triad (no fair disclosure, no written waiver, and no adequate knowledge) with unconscionability.
- WTE: stripped stock/garbled distractor fragments (`nearby contests…`, `neighboring path`, `skip the elements` mashups); rebalanced option lengths.
- CrimPro: rewrote fake meta synthesis (fruit/Miranda, Strieff, Salinas, Payton/Steagald, Gant) into real multi-rule fact patterns.
- Added optional `wrongExplanations[]` on high-traffic Evidence/WTE/CrimPro MC; renderer shows per-distractor failure reasons.

## Feed vibe
- Why-this-card chips, calibration strip, session daily-goal frame, hooks, comment kinds (strategy/empathy/calibration/drill), persona energy, dense-drill CTA, Review one-liner, Progress top-5 weak scorecard.
- FSRS applied on every scored answer; quiz→feed priority bumps writeFail + topic weakness.

## Checks
`npm test` + `npm run lint:bundles` passed. Write/Workers AI untouched.
