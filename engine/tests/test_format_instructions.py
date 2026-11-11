"""Phase 0b: Issue-first vs CRAC/CREAC order lives in the user format instruction."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import irac_engine as engine


def test_irreac_instruction_forbids_early_conclusion():
    text = engine.FORMAT_INSTRUCTIONS["IRREAC"].lower()
    assert "do not state the conclusion before" in text or "before the application" in text


def test_irac_instruction_forbids_early_conclusion():
    text = engine.FORMAT_INSTRUCTIONS["IRAC"].lower()
    assert "do not state the conclusion before" in text or "before the application" in text


def test_crac_instruction_requires_early_conclusion():
    text = engine.FORMAT_INSTRUCTIONS["CRAC"].lower()
    assert "bottom-line" in text or "bottom line" in text or "conclusion first" in text
    assert "never" not in text
    assert "do not state the conclusion before" not in text


def test_creac_instruction_requires_early_conclusion():
    text = engine.FORMAT_INSTRUCTIONS["CREAC"].lower()
    assert "conclusion first" in text or "bottom-line" in text or "bottom line" in text
    assert "do not state the conclusion before" not in text


@mock.patch("irac_engine.llm_client.chat")
def test_crac_user_prompt_does_not_forbid_early_conclusion(mock_chat):
    mock_chat.return_value = {"message": {"content": json.dumps({"issue": "I"})}}
    engine.generate_irreac("facts", "Contracts", outline_source="none", format_mode="CRAC")
    user = str(mock_chat.call_args.kwargs.get("messages"))
    assert "never state the conclusion before" not in user.lower()
    assert "bottom-line" in user.lower() or "bottom line" in user.lower()
