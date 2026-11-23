#!/usr/bin/env bash
# Reproduce the 2026-10-18 truncation repair: base-branch subjects -> repaired subjects + bundle sources.
#   TRUNC_WORK=/tmp/lds-trunc bash scripts/devtools/truncation-repair/run-all.sh
set -euo pipefail
cd "$(dirname "$0")/../.."
export TRUNC_WORK="${TRUNC_WORK:-/tmp/lds-truncation-work}" TRUNC_BASE="${TRUNC_BASE:-origin/main}"
D=scripts/devtools/truncation-repair
mkdir -p "$TRUNC_WORK"
[ -s "$TRUNC_WORK/corpus.txt" ] || python3 $D/build_corpus.py
git checkout "$TRUNC_BASE" -- subjects/
scan() { node scripts/check/check-truncated-text.mjs --json > "$TRUNC_WORK/scan.json" || true; }
scan; cp "$TRUNC_WORK/scan.json" "$TRUNC_WORK/scan-original.json"
python3 $D/repair.py --apply;          cp "$TRUNC_WORK/plan.json" "$TRUNC_WORK/plan-pass1.json"; scan
python3 $D/repair.py --pass2 --apply;  cp "$TRUNC_WORK/plan.json" "$TRUNC_WORK/plan-pass2.json"; scan
python3 $D/repair.py --pass2 --apply;  cp "$TRUNC_WORK/plan.json" "$TRUNC_WORK/plan-pass3.json"; scan
python3 $D/pass4.py --apply; scan
(cd $D && python3 we_heads.py --apply | tail -1 && python3 stopword_pad.py --apply | tail -1); scan
python3 $D/sync_bundles.py
node scripts/check/check-truncated-text.mjs | tail -1 || true
# Round 2 (QA HR19): corpus over every ref, then round2 -> tail -> history pass, then re-sync bundles.
W2="${TRUNC_WORK_ALL:-$TRUNC_WORK-all}"; mkdir -p "$W2"
[ -s "$W2/corpus.txt" ] || (cd $D && TRUNC_WORK="$W2" TRUNC_BASE=--all python3 build_corpus.py)
(cd $D && TRUNC_WORK="$W2" python3 round2.py && TRUNC_WORK="$W2" python3 round2_tail.py && TRUNC_WORK="$W2" python3 round2_hist.py && python3 round3_theory.py && python3 round4_hist.py && python3 round5_hist.py && python3 round6_hist.py && python3 round7_hist.py)
python3 $D/sync_bundles.py
node scripts/check/check-truncated-text.mjs | tail -1 || true
