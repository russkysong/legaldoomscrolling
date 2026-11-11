"""Private outlines: topic slicing, precedence over bundled text, MCP isolation."""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import core  # noqa: E402
import irac_engine as engine  # noqa: E402
import private_outlines as po  # noqa: E402

OUTLINE = """# Source: sample.pdf

## Hearsay Definition
An out-of-court statement offered to prove the truth of the matter asserted.

## Excited Utterance
A statement relating to a startling event made while under the stress of excitement.

## Attorney-Client Privilege
Confidential communication between lawyer and client for legal advice.
"""


def test_select_sections_prefers_matching_headings():
    picked = po.select_sections(OUTLINE, "The witness blurted out a statement right after the startling crash.")
    assert "Excited Utterance" in picked
    assert "Attorney-Client Privilege" not in picked


def test_select_sections_respects_budget_and_keeps_document_order():
    picked = po.select_sections(OUTLINE, "hearsay statement excitement privilege", budget=170)
    assert len(picked) <= 170
    if "Hearsay Definition" in picked and "Excited Utterance" in picked:
        assert picked.index("Hearsay Definition") < picked.index("Excited Utterance")


def test_select_sections_falls_back_to_opening_when_nothing_matches():
    picked = po.select_sections(OUTLINE, "zzzz qqqq")
    assert picked.startswith("# Source: sample.pdf")


def test_private_outline_beats_bundled_outline_in_prompt():
    with tempfile.TemporaryDirectory() as tmp:
        with mock.patch.object(po, "PRIVATE_DIR", Path(tmp)):
            po.save("Evidence", OUTLINE)
            prompt = engine._build_generate_prompt(
                "A bystander screamed about the crash.", "Evidence", outline_source="default"
            )
    assert "RULE-REFERENCE EXCERPTS" in prompt
    assert "Excited Utterance" in prompt


def test_none_source_never_reads_private_outline():
    with tempfile.TemporaryDirectory() as tmp:
        with mock.patch.object(po, "PRIVATE_DIR", Path(tmp)):
            po.save("Evidence", OUTLINE)
            prompt = engine._build_generate_prompt(
                "A bystander screamed about the crash.", "Evidence", outline_source="none"
            )
    assert "Excited Utterance" not in prompt


def test_core_defaults_keep_mcp_private():
    """core.generate/grade must still default to outline_source='none'."""
    import inspect

    assert inspect.signature(core.generate).parameters["outline_source"].default == "none"
    assert inspect.signature(core.grade).parameters["outline_source"].default == "none"


def test_save_locks_down_permissions():
    with tempfile.TemporaryDirectory() as tmp:
        private_dir = Path(tmp) / "private_outlines"
        with mock.patch.object(po, "PRIVATE_DIR", private_dir):
            path = po.save("Torts", "## Battery\nIntentional harmful contact.")
        assert path.stat().st_mode & 0o777 == 0o600
        assert private_dir.stat().st_mode & 0o777 == 0o700
