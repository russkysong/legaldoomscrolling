"""Canonical user-data directory for IRAC Coach.

Product data lives at ~/.iraccoach/. If the older ~/.iracmaker/ directory is
still present and the new path is not, it is renamed once on first import.
"""

from __future__ import annotations

from pathlib import Path

DATA_ROOT = Path.home() / ".iraccoach"
LEGACY_DATA_ROOT = Path.home() / ".iracmaker"


def resolve_data_root() -> Path:
    if DATA_ROOT.exists():
        return DATA_ROOT
    if LEGACY_DATA_ROOT.exists():
        LEGACY_DATA_ROOT.rename(DATA_ROOT)
        return DATA_ROOT
    return DATA_ROOT
