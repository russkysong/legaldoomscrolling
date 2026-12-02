#!/usr/bin/env bash
# Deploy Legaldoomscrolling Pages: only the allowlisted public files in dist/
# (built by scripts/build/build-public.mjs). Pages Functions come from ./functions.
# The private question bank is overlaid first (scripts/build/pull-content.sh), so the
# live site never ships the public sample subjects.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"
bash scripts/build/pull-content.sh
if [[ ! -f .lds-content-present ]]; then
  echo "deploy-pages: content overlay missing; refusing to deploy the public sample" >&2
  exit 1
fi
# Never ship cut-off feed/quiz text: the gate only sees the public sample, so check the real bank here.
node scripts/check/check-truncated-text.mjs --dir .lds-content
node scripts/build/build-public.mjs
npx wrangler pages deploy dist --project-name legaldoomscrolling --branch main
