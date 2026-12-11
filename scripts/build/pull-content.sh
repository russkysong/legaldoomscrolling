#!/usr/bin/env bash
# Overlay the private Legaldoomscrolling question bank onto this checkout.
# The public repo ships made-up sample subjects on the same paths; the hosted
# build replaces them with the real files listed in OVERLAY.manifest. Site files
# (subjects, avatars, about) are written under public/.
# Reads CODEBERG_TOKEN from the environment (or `bash -lc`), then falls back to the
# Codeberg token saved in git's credential helper; never prints it.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"

token="${CODEBERG_TOKEN:-}"
if [[ -z "$token" ]]; then
  token="$(bash -lc 'printf %s "${CODEBERG_TOKEN:-}"')"
fi
if [[ -z "$token" ]]; then
  token="$(printf 'protocol=https\nhost=codeberg.org\n\n' \
    | GIT_TERMINAL_PROMPT=0 git credential fill 2>/dev/null \
    | sed -n 's/^password=//p')" || token=""
fi
if [[ -z "$token" ]]; then
  echo "pull-content: no Codeberg token (set CODEBERG_TOKEN or save one in git's credential helper)" >&2
  exit 1
fi

CACHE="$ROOT/.lds-content"
REPO_HTTPS="https://codeberg.org/russkysong/legaldoomscrolling-content.git"
AUTH_HEADER="Authorization: token ${token}"
# Do not keep the token in a remote URL or in this process's printed commands.
git_auth() {
  git -c "http.extraHeader=${AUTH_HEADER}" "$@"
}

if [[ ! -d "$CACHE/.git" ]]; then
  rm -rf "$CACHE"
  git_auth clone --quiet --depth 1 "$REPO_HTTPS" "$CACHE"
else
  git_auth -C "$CACHE" fetch --quiet --depth 1 origin
  git -C "$CACHE" reset --quiet --hard origin/main
fi

MANIFEST="$CACHE/OVERLAY.manifest"
if [[ ! -f "$MANIFEST" ]]; then
  echo "pull-content: OVERLAY.manifest missing in legaldoomscrolling-content" >&2
  exit 1
fi

copied=0
while IFS= read -r rel || [[ -n "$rel" ]]; do
  [[ -z "$rel" || "$rel" == \#* ]] && continue
  src="$CACHE/$rel"
  if [[ ! -f "$src" ]]; then
    echo "pull-content: missing overlay file: $rel" >&2
    exit 1
  fi
  # The manifest predates the public/ folder: site files land there, everything else keeps its path.
  case "$rel" in
    subjects.json|learn-filled-rules.json|subjects/*|avatars/*|about/*) dest="public/$rel" ;;
    *) dest="$rel" ;;
  esac
  mkdir -p "$(dirname "$ROOT/$dest")"
  cp -a "$src" "$ROOT/$dest"
  copied=$((copied + 1))
done < "$MANIFEST"

# Marker so the deploy step can refuse a stub-only build. Gitignored.
printf 'ok\n' > "$ROOT/.lds-content-present"
echo "pull-content: overlaid $copied files from legaldoomscrolling-content@$(git -C "$CACHE" rev-parse --short HEAD)"
