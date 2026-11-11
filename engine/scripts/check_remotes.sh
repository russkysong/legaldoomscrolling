#!/bin/bash
# Check local repo against configured GitHub and Codeberg remotes.
# Run manually on a machine with network access:
#   bash scripts/check_remotes.sh

set -e

REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$REPO_ROOT"

echo "=== Repository ==="
echo "Path: $REPO_ROOT"
echo "Current branch: $(git branch --show-current)"
echo "HEAD: $(git rev-parse --short HEAD)"
echo

echo "=== Remotes ==="
git remote -v
echo

fetch_remote() {
    local remote_name=$1
    echo "=== Fetch $remote_name ==="
    if git fetch "$remote_name" main 2>&1; then
        echo "Fetch OK"
        echo
        echo "Commits on $remote_name/main not in local HEAD:"
        git log --oneline HEAD..$remote_name/main || true
        echo
        echo "Commits in local HEAD not on $remote_name/main:"
        git log --oneline $remote_name/main..HEAD || true
    else
        echo "Fetch FAILED for $remote_name/main"
    fi
    echo
}

fetch_remote "github"
fetch_remote "origin"

echo "=== Branches on github ==="
git ls-remote --heads github 2>/dev/null || echo "Could not list github branches"
echo

echo "=== Tags on github ==="
git ls-remote --tags github 2>/dev/null || echo "Could not list github tags"
echo

echo "=== Branches on origin (Codeberg) ==="
git ls-remote --heads origin 2>/dev/null || echo "Could not list origin branches"
echo

echo "=== Tags on origin (Codeberg) ==="
git ls-remote --tags origin 2>/dev/null || echo "Could not list origin tags"
echo

echo "=== Done ==="
