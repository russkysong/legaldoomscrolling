"""Offline tests for scripts/smoke_generate.py success gates.

Never call Ollama. Reproduces empty-JSON and length-stop false passes.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from models import IRRACOutput
import scripts.smoke_generate as smoke


def _full_result() -> IRRACOutput:
    return IRRACOutput(
        issue="Whether a contract formed.",
        rule_statement="Offer plus acceptance forms a contract.",
        rule_exploration="Restatement elements.",
        application="Email offer and same-day accept.",
        conclusion="Yes, a contract formed.",
        tips=["Do not treat silence as acceptance."],
    )


def _meta(**overrides):
    base = {
        "parse_ok": True,
        "parse_repaired": False,
        "parse_partial": False,
        "parse_error": "",
        "clean_completion": True,
        "done_reason": "stop",
        "raw_response": "{}",
        "outline_excerpt": "",
        "prompt_eval_count": 10,
        "eval_count": 20,
    }
    base.update(overrides)
    return base


def test_smoke_rejects_empty_object(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(smoke, "ARTIFACTS_DIR", tmp_path)
    monkeypatch.setattr(
        smoke,
        "generate_irreac_recorded",
        lambda **_k: (IRRACOutput(), _meta(clean_completion=True, done_reason="")),
    )
    code = smoke.main([])
    captured = capsys.readouterr()
    assert code != 0
    assert "SMOKE OK" not in captured.out
    payload = json.loads((tmp_path / "last-smoke-generate.json").read_text())
    assert payload["ok"] is False


def test_smoke_rejects_length_stop_even_with_valid_json(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(smoke, "ARTIFACTS_DIR", tmp_path)
    monkeypatch.setattr(
        smoke,
        "generate_irreac_recorded",
        lambda **_k: (
            _full_result(),
            _meta(clean_completion=False, done_reason="length"),
        ),
    )
    code = smoke.main([])
    captured = capsys.readouterr()
    assert code != 0
    assert "SMOKE OK" not in captured.out


def test_smoke_ok_requires_clean_completion_and_sections(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(smoke, "ARTIFACTS_DIR", tmp_path)
    monkeypatch.setattr(
        smoke,
        "generate_irreac_recorded",
        lambda **_k: (_full_result(), _meta(clean_completion=True, done_reason="stop")),
    )
    code = smoke.main([])
    captured = capsys.readouterr()
    assert code == 0
    assert "SMOKE OK" in captured.out
    payload = json.loads((tmp_path / "last-smoke-generate.json").read_text())
    assert payload["ok"] is True
