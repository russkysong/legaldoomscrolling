"""Phase 0b: Modelfile must stay short and format-agnostic."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def test_modelfile_has_no_few_shots():
    text = (ROOT / "Modelfile").read_text(encoding="utf-8")
    assert "FEW-SHOT" not in text
    assert "Alice posted online" not in text
    assert "Dana runs a coffee shop" not in text
    assert "State of Franklin" not in text


def test_modelfile_does_not_force_issue_first():
    text = (ROOT / "Modelfile").read_text(encoding="utf-8")
    assert "IRON LAW" not in text
    assert "NEVER state the conclusion before" not in text
    assert "Issue first. Conclusion last." not in text


def test_modelfile_defers_format_order_to_user_message():
    text = (ROOT / "Modelfile").read_text(encoding="utf-8")
    lower = text.lower()
    assert "format instruction" in lower or "user message" in lower
    assert "crac" in lower or "creac" in lower


def test_modelfile_keeps_4096_context():
    text = (ROOT / "Modelfile").read_text(encoding="utf-8")
    assert "num_ctx 4096" in text


def test_modelfile_asks_for_compact_json():
    text = (ROOT / "Modelfile").read_text(encoding="utf-8").lower()
    assert "compact" in text
    assert "closing" in text or "close the json" in text
