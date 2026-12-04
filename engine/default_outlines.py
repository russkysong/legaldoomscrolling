"""Built-in (AI-generated, lazy-cached) rule-reference outlines.

One file per area-of-law under default_outlines/*.txt in the repo, with a
user-writable cache under ~/.legaldoomscrolling/default_outlines/. The bundled files
are read-only fallbacks; user cache shadows them. Outlines are loaded by the
local engine and the optional MCP connector with outline_source="default";
MCP mode defaults to outline_source="none" so commercial user outlines are
never injected by default.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import List, Optional

from data_paths import resolve_data_root

# User-writable cache. Generated / regenerated outlines land here.
OUTLINE_DIR = resolve_data_root() / "default_outlines"

# Bundled outlines shipped inside the repo. Read-only fallback.
BUNDLED_OUTLINE_DIR = Path(__file__).parent / "default_outlines"

# Prevent accidentally injecting massive files into the LLM prompt context
_MAX_CHARS = 20_000

def _is_valid_text(raw: bytes) -> bool:
    """Reject files that are obviously binary (PDF, DOCX, images renamed to .txt)."""
    sample = raw[:2048]
    if not sample:
        return True
    printable = sum(1 for b in sample if 32 <= b <= 126 or b in (9, 10, 13))
    return printable / len(sample) >= 0.85

# ── Filesystem helpers ─────────────────────────────────────────────────────────

def _ensure_dir() -> None:
    OUTLINE_DIR.mkdir(parents=True, exist_ok=True)


def _slug(area: str) -> str:
    """Filesystem-safe filename from an area-of-law string."""
    return area.replace(" ", "_").replace("/", "_")


def _user_path(area: str) -> Path:
    return OUTLINE_DIR / f"{_slug(area)}.txt"


def _bundled_path(area: str) -> Path:
    return BUNDLED_OUTLINE_DIR / f"{_slug(area)}.txt"


def _path(area: str) -> Path:
    """Preferred path for reads: user cache first, then bundled fallback."""
    user = _user_path(area)
    if user.exists():
        return user
    bundled = _bundled_path(area)
    if bundled.exists():
        return bundled
    return user


# ── Public API ────────────────────────────────────────────────────────────────

def exists(area: str) -> bool:
    return _user_path(area).exists() or _bundled_path(area).exists()


def load(area: str) -> str:
    p = _path(area)
    if not p.exists():
        return ""
    try:
        raw = p.read_bytes()
        if not _is_valid_text(raw):
            return ""
        content = raw.decode("utf-8")
        if len(content) > _MAX_CHARS:
            content = content[:_MAX_CHARS] + "\n[…truncated…]"
        return content
    except (OSError, UnicodeDecodeError):
        return ""


def load_bundled(area: str) -> str:
    """Load only the repo-shipped outline; ignore ~/.legaldoomscrolling caches.

    Used by corpus-isolated evals so personal regenerations cannot contaminate
    measurements of the shipped outline pack.
    """
    p = _bundled_path(area)
    if not p.exists():
        return ""
    try:
        raw = p.read_bytes()
        if not _is_valid_text(raw):
            return ""
        content = raw.decode("utf-8")
        if len(content) > _MAX_CHARS:
            content = content[:_MAX_CHARS] + "\n[…truncated…]"
        return content
    except (OSError, UnicodeDecodeError):
        return ""


def save(area: str, text: str) -> None:
    _ensure_dir()
    _user_path(area).write_text(text)


# Alias used by scripts/regenerate_outline.py
_save_to_cache = save


def delete(area: str) -> None:
    """Delete the user-cached outline, reverting to the bundled one if any."""
    p = _user_path(area)
    if p.exists():
        try:
            p.unlink()
        except OSError:
            pass


def get_or_generate(area: str) -> str:
    """Return the cached/bundled outline for `area`, generating + caching it on
    first use when neither exists.

    Importing `irac_engine` lazily so this module stays unit-testable without
    Ollama installed.
    """
    text = load(area)
    if text.strip():
        return text
    try:
        from irac_engine import generate_default_outline
        text = generate_default_outline(area)
        if text.strip():
            save(area, text)
        return text
    except Exception:
        # If generation fails, return empty — caller falls back to no-context.
        return ""


def regenerate(area: str) -> str:
    """Force a fresh generation, overwriting the user-cached file.

    If outline generation is unavailable, fall back to re-copying the bundled
    outline so the button never silently breaks.
    """
    delete(area)
    try:
        from irac_engine import generate_default_outline
        text = generate_default_outline(area)
        if text.strip():
            save(area, text)
            return text
    except Exception:
        pass
    # Fallback: if a bundled outline exists, surface it again.
    bundled = _bundled_path(area)
    if bundled.exists():
        text = bundled.read_text()
        save(area, text)
        return text
    return ""


def status(area: str) -> dict:
    """Metadata snapshot for the Settings UI list."""
    p = _path(area)
    if not p.exists():
        return {
            "area": area,
            "exists": False,
            "char_count": 0,
            "generated_at": None,
        }
    try:
        s = p.stat()
        return {
            "area": area,
            "exists": True,
            "char_count": s.st_size,
            "generated_at": datetime.fromtimestamp(s.st_mtime).isoformat(timespec="seconds"),
        }
    except OSError:
        return {
            "area": area,
            "exists": False,
            "char_count": 0,
            "generated_at": None,
        }


def status_all(areas: List[str]) -> List[dict]:
    return [status(a) for a in areas]


def available_areas() -> List[str]:
    """Return areas that have a bundled or user-cached outline file."""
    areas: List[str] = []
    if BUNDLED_OUTLINE_DIR.exists():
        for p in BUNDLED_OUTLINE_DIR.glob("*.txt"):
            if p.name != ".gitkeep":
                areas.append(p.stem.replace("_", " "))
    if OUTLINE_DIR.exists():
        for p in OUTLINE_DIR.glob("*.txt"):
            name = p.stem.replace("_", " ")
            if name not in areas:
                areas.append(name)
    return sorted(areas)


def find_path(area: str) -> Optional[Path]:
    """Return the on-disk path for the area's outline if it exists, else None."""
    p = _path(area)
    return p if p.exists() else None
