"""Canonical user-data directory for the local Legaldoomscrolling Write engine.

Product data lives at ~/.legaldoomscrolling/. If an older directory from a
previous product name (~/.iraccoach/, then ~/.iracmaker/) is still present and
the new path is not, the first one found is renamed once on first import.
"""

from __future__ import annotations

from pathlib import Path

DATA_ROOT = Path.home() / ".legaldoomscrolling"
LEGACY_DATA_ROOTS = (Path.home() / ".iraccoach", Path.home() / ".iracmaker")


def resolve_data_root() -> Path:
    if DATA_ROOT.exists():
        return DATA_ROOT
    for legacy in LEGACY_DATA_ROOTS:
        if legacy.exists():
            legacy.rename(DATA_ROOT)
            return DATA_ROOT
    return DATA_ROOT
