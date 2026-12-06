# Legaldoomscrolling regression gate

node scripts/check/regression-gate.mjs

Runs test suite plus bundle lint, matching `npm run regression`.

`npm run gate` additionally scans the private question bank for cut-off text when it is checked out. Use it before publishing source or asset changes. None of these commands calls live Workers AI.

Feed, For You, Review, Dense Daily, Drill-10, FSRS, and guest/PIN are
shipped product surfaces. Failures here are UX/regression bugs. They are
not Write diagnostic acceptance, and Write extract-then-grade findings
do not pass or fail this gate.

Recall checks cover hidden answer keys, blank-answer handling, marks kept separate
from quiz progress, and confirmation before discarding Recall-only guest progress.
The browser test checks every eligible post in all seven feeds for pagination loss
and full-text expansion without visual clipping. Offline feed-preparation scripts
must preserve authored bodies, authors, formats, and complete card sets.

Bundle lint and generated-bank checks reject known placeholder scenarios,
stock distractor padding, and chopped generated explanations. These checks catch
editorial regressions.

Incomplete or unparseable Write grades must not update progress. That
integrity check is deployed (`4daee4c`). It is not G7 promotion.

