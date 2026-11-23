# Truncation repair (feed, cards, replies, quiz)

One-off, reproducible repair of text that generators cut mid-sentence. Every fix comes from repo content:
earlier revisions of the same entry, string literals in committed scripts, or the same question's own option.
Nothing is written from scratch; entries that cannot be recovered are listed as UNRECOVERABLE in
`scripts/check/truncation-exceptions.json` for an author to rewrite.

Run from the repo root (rebuilds `subjects/` from the base branch, then repairs and re-checks):

    TRUNC_WORK=/tmp/lds-trunc bash scripts/devtools/truncation-repair/run-all.sh

Steps (see `run-all.sh`): `build_corpus.py` (history corpus) → `repair.py` (same-key history, pad strip,
corpus completion) → `pass4.py` (same-question history for options) → `we_heads.py` (wrong-answer
explanations that echo a cut option) → `stopword_pad.py` (function-word pad tails) → `sync_bundles.py`
(mirror into `scripts/data/**` sources) → `scripts/check/check-truncated-text.mjs`.

Do not run `npm run build:subjects` to regenerate afterwards: it does not reproduce main's JSON.

The gate is `tests/run-truncation-test.mjs` (in `npm test` and `.forgejo/workflows/truncation-check.yml`).
