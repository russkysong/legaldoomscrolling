"""Tests for default_outlines.py loading, fallback, and privacy rules."""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import default_outlines as do
from irac_engine import AREAS_OF_LAW


def test_all_areas_have_bundled_outlines():
    """Every area in AREAS_OF_LAW must ship a bundled .txt outline."""
    missing = [a for a in AREAS_OF_LAW if not do._bundled_path(a).exists()]
    assert not missing, f"missing bundled outlines for: {missing}"


def test_user_cache_shadows_bundled_outline():
    """A file in ~/.legaldoomscrolling/default_outlines must override the bundled one."""
    area = "Property"
    with tempfile.TemporaryDirectory() as tmp:
        user_dir = Path(tmp) / "default_outlines"
        user_dir.mkdir(parents=True)
        (user_dir / f"{do._slug(area)}.txt").write_text("USER OVERRIDE")

        with mock.patch.object(do, "OUTLINE_DIR", user_dir):
            assert do.exists(area)
            assert do.load(area) == "USER OVERRIDE"


def test_oversized_outline_is_truncated():
    """A huge outline must be truncated to _MAX_CHARS with an ellipsis marker."""
    area = "Property"
    with tempfile.TemporaryDirectory() as tmp:
        user_dir = Path(tmp) / "default_outlines"
        user_dir.mkdir(parents=True)
        (user_dir / f"{do._slug(area)}.txt").write_text("x" * (do._MAX_CHARS + 1000))

        with mock.patch.object(do, "OUTLINE_DIR", user_dir):
            text = do.load(area)
            assert text.endswith("\n[…truncated…]")
            assert len(text) <= do._MAX_CHARS + len("\n[…truncated…]")


def test_binary_outline_is_skipped_without_crashing():
    """A non-text file named .txt must not be injected into prompts."""
    area = "Property"
    with tempfile.TemporaryDirectory() as tmp:
        user_dir = Path(tmp) / "default_outlines"
        user_dir.mkdir(parents=True)
        (user_dir / f"{do._slug(area)}.txt").write_bytes(bytes(range(256)))

        with mock.patch.object(do, "OUTLINE_DIR", user_dir):
            # Should return empty because the file is binary, not crash.
            assert do.load(area) == ""


def test_invalid_utf8_outline_is_skipped():
    """Invalid UTF-8 bytes must not crash the loader."""
    area = "Property"
    with tempfile.TemporaryDirectory() as tmp:
        user_dir = Path(tmp) / "default_outlines"
        user_dir.mkdir(parents=True)
        (user_dir / f"{do._slug(area)}.txt").write_bytes(b"\xff\xfe valid-looking start but bad bytes")

        with mock.patch.object(do, "OUTLINE_DIR", user_dir):
            assert do.load(area) == ""


def test_regenerate_does_not_delete_bundled_project_files():
    """regenerate() must delete the user cache only, never bundled repo files."""
    area = "Property"
    bundled = do._bundled_path(area)
    assert bundled.exists(), "bundled Property outline must exist"

    original_mtime = bundled.stat().st_mtime

    with tempfile.TemporaryDirectory() as tmp:
        user_dir = Path(tmp) / "default_outlines"
        user_dir.mkdir(parents=True)
        user_path = user_dir / f"{do._slug(area)}.txt"
        user_path.write_text("OLD CACHE")

        with mock.patch.object(do, "OUTLINE_DIR", user_dir):
            # Force generation unavailable path so it falls back to bundled copy.
            with mock.patch("irac_engine.generate_default_outline", side_effect=RuntimeError):
                result = do.regenerate(area)

        # Fallback re-copies bundled outline into user cache; bundled file untouched.
        assert user_path.exists()
        assert "# Property Outline" in result or "Property" in result
        assert bundled.stat().st_mtime == original_mtime
