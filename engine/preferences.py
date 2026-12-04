"""Tiny disk-persistent user preferences.

Stores `current_area` and `outline_source` — the only keys we persist across
app restarts. Lives at ~/.legaldoomscrolling/preferences.json (same root as outlines/,
so a single rm -rf wipes everything). A leftover ~/.iracmaker/ folder is
renamed on first import.

Failures are silent: if the file can't be read or written, the app keeps
working on session-state defaults. Prefs are an enhancement, not critical.
"""

from __future__ import annotations

import json
from typing import Any, Dict

from data_paths import resolve_data_root

PREFS_FILE = resolve_data_root() / "preferences.json"

_ALLOWED_KEYS = {"current_area", "outline_source"}

# Valid outline sources. "mine" was removed when the upload-outline feature was
# removed; silently migrate any persisted "mine" value to "default" so users do
# not lose outline context after upgrading.
_VALID_OUTLINE_SOURCES = {"default", "none"}


def load() -> Dict[str, Any]:
    if not PREFS_FILE.exists():
        return {}
    try:
        data = json.loads(PREFS_FILE.read_text())
        parsed = dict(data) if isinstance(data, dict) else {}
    except (json.JSONDecodeError, OSError):
        parsed = {}
    # Drop anything outside the whitelist (legacy BYOK keys, etc.)
    result = {k: v for k, v in parsed.items() if k in _ALLOWED_KEYS}
    # Migrate removed outline source values.
    if result.get("outline_source") not in _VALID_OUTLINE_SOURCES:
        result["outline_source"] = "default"
    return result


def save(prefs: Dict[str, Any]) -> None:
    filtered = {k: v for k, v in prefs.items() if k in _ALLOWED_KEYS}
    # Never persist a source that the UI cannot produce.
    if filtered.get("outline_source") not in _VALID_OUTLINE_SOURCES:
        filtered["outline_source"] = "default"
    try:
        root = PREFS_FILE.parent
        root.mkdir(parents=True, exist_ok=True)
        try:
            root.chmod(0o700)
        except OSError:
            pass
        history = root / "history"
        if history.is_dir():
            try:
                history.chmod(0o700)
            except OSError:
                pass
        PREFS_FILE.write_text(json.dumps(filtered, indent=2))
        try:
            PREFS_FILE.chmod(0o600)
        except OSError:
            pass
    except OSError:
        pass
