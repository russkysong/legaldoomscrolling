"""Offline tests for scripts/run_write_grade_pilot.py success gates.

Never call Ollama. Reproduces empty-JSON and length-stop false passes.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import scripts.run_write_grade_pilot as pilot


def _complete_feedback() -> dict:
    return {
        "summary": "The answer names recognition but skips property.",
        "strengths": ["Named Nevada."],
        "improvements": ["Separate property."],
        "sections": {
            "issue": {"score": "Good", "comment": "Named recognition."},
            "rule": {"score": "Needs Work", "comment": "Missed place of celebration."},
            "application": {"score": "Needs Work", "comment": "Skipped the Forum statute."},
            "conclusion": {"score": "Needs Work", "comment": "Too short."},
        },
        "letter": "C",
    }


def _meta(**overrides):
    base = {
        "parse_ok": True,
        "parse_repaired": False,
        "parse_error": "",
        "feedback_issues": [],
        "clean_completion": True,
        "done_reason": "stop",
        "raw_response": "{}",
        "prompt_eval_count": 10,
        "eval_count": 20,
        "elapsed_s": 0.1,
        "total_duration_ns": 1_000_000,
    }
    base.update(overrides)
    return base


def test_row_ok_rejects_empty_and_length():
    assert pilot.row_ok(_meta(clean_completion=True)) == (True, "")
    ok, reason = pilot.row_ok(_meta(clean_completion=False, done_reason="length"))
    assert ok is False
    assert "length" in reason
    ok, reason = pilot.row_ok(
        _meta(
            clean_completion=False,
            done_reason="stop",
            feedback_issues=["summary is required", "letter grade is not permitted"],
        )
    )
    assert ok is False
    assert "summary is required" in reason


def test_pilot_rejects_empty_object(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(pilot, "ARTIFACTS_DIR", tmp_path)
    monkeypatch.setattr(
        pilot.core,
        "grade_against_reference_recorded",
        lambda **_k: (
            {"summary": "", "strengths": [], "improvements": [], "sections": {}, "letter": ""},
            _meta(clean_completion=False, raw_response="{}", feedback_issues=["summary is required"]),
        ),
    )
    code = pilot.main([])
    captured = capsys.readouterr()
    assert code != 0
    assert "PILOT OK" not in captured.out
    payload = json.loads((tmp_path / "write-grade-pilot.json").read_text())
    assert payload["ok"] is False


def test_pilot_rejects_length_stop_with_letter_a(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(pilot, "ARTIFACTS_DIR", tmp_path)
    monkeypatch.setattr(
        pilot.core,
        "grade_against_reference_recorded",
        lambda **_k: (
            {"summary": "", "strengths": [], "improvements": [], "sections": {}, "letter": "A"},
            _meta(clean_completion=False, done_reason="length", raw_response='{"letter":"A"}'),
        ),
    )
    code = pilot.main([])
    captured = capsys.readouterr()
    assert code != 0
    payload = json.loads((tmp_path / "write-grade-pilot.json").read_text())
    assert payload["ok"] is False
    assert payload["rows"][0]["letter"] == "A"
    assert payload["rows"][0]["meta"]["done_reason"] == "length"


def test_pilot_ok_requires_clean_completion(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(pilot, "ARTIFACTS_DIR", tmp_path)
    calls = []

    def fake_recorded(**kwargs):
        calls.append(kwargs)
        return _complete_feedback(), _meta(clean_completion=True, done_reason="stop")

    monkeypatch.setattr(pilot.core, "grade_against_reference_recorded", fake_recorded)
    code = pilot.main([])
    captured = capsys.readouterr()
    assert code == 0
    assert "PILOT OK" in captured.out
    assert len(calls) == len(pilot.PILOT_CASES)
    family_calls = [c for c in calls if c.get("area") == "Family Law"]
    mpt_calls = [c for c in calls if c.get("kind") == "mpt"]
    assert family_calls
    assert any(
        "public-policy" in " ".join(c.get("acceptable_alternatives") or [])
        for c in family_calls
    )
    assert any("Weight application" in (c.get("rubric") or "") for c in family_calls)
    assert any("Troxel" in (c.get("student_answer") or "") for c in mpt_calls)
