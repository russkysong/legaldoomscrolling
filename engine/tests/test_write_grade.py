"""Shared Write/IRAC grading contract — no Ollama required."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from evals.write_grade import (
    CloudFallbackError,
    GradeRequestError,
    WRITE_DIR,
    build_grade_user_prompt,
    irac_feedback_from_write,
    parse_write_feedback,
    refuse_silent_cloud_fallback,
    validate_grade_request,
    write_clean_completion,
    write_feedback_from_irac_feedback,
    write_feedback_issues,
)
from models import IRACFeedback, SectionFeedback


def _irac_payload(**overrides):
    data = {
        "kind": "irac",
        "area": "Family Law",
        "prompt": "Is the Nevada ceremony a marriage Forum State must recognize?",
        "facts": "Dana and Priya married in Nevada and now live in Forum State.",
        "reference": "Issue: recognition. Rule: place of celebration. Conclusion: recognize unless public policy.",
        "student_answer": "Forum State must recognize the Nevada marriage.",
        "library": "",
    }
    data.update(overrides)
    return data


def test_validate_requires_facts_reference_and_student_answer():
    with pytest.raises(GradeRequestError):
        validate_grade_request(_irac_payload(facts=""))
    with pytest.raises(GradeRequestError):
        validate_grade_request(_irac_payload(reference=""))
    with pytest.raises(GradeRequestError):
        validate_grade_request(_irac_payload(student_answer=""))


def test_mpt_requires_closed_universe_library():
    with pytest.raises(GradeRequestError) as exc:
        validate_grade_request(
            {
                "kind": "mpt",
                "area": "MPT",
                "prompt": "May Linden modify the order?",
                "facts": "Oak State issued custody.",
                "reference": "Linden may not modify.",
                "student_answer": "Modify now.",
                "library": "",
            }
        )
    assert "library" in str(exc.value).lower()


def test_validate_does_not_invent_a_reference():
    req = validate_grade_request(_irac_payload())
    assert req["reference"].startswith("Issue: recognition")
    assert req["kind"] == "irac"
    assert "generate" not in req


def test_write_fixtures_have_pilot_student_answers():
    family = json.loads((WRITE_DIR / "family_layers.json").read_text(encoding="utf-8"))
    mpt = json.loads((WRITE_DIR / "mpt_linden.json").read_text(encoding="utf-8"))
    for key in ("student_strong", "student_weak", "student_alternative"):
        assert family[key].strip()
        assert mpt[key].strip()
    assert "public-policy" in family["student_alternative"].lower()
    assert "Troxel" in mpt["student_outside"]
    assert family["rubric"].strip()
    assert "library" in mpt["rubric"].lower() or "closed" in mpt["rubric"].lower()


def test_write_family_fixture_validates():
    payload = json.loads((WRITE_DIR / "family_layers.json").read_text(encoding="utf-8"))
    req = validate_grade_request(
        {
            **payload,
            "student_answer": payload["student_weak"],
        }
    )
    assert req["kind"] == "irac"
    assert req["area"] == "Family Law"
    assert "Nevada" in req["facts"]
    assert req["library"] == ""


def test_write_mpt_fixture_validates_and_keeps_library():
    payload = json.loads((WRITE_DIR / "mpt_linden.json").read_text(encoding="utf-8"))
    req = validate_grade_request(
        {
            **payload,
            "student_answer": payload["student_weak"],
        }
    )
    assert req["kind"] == "mpt"
    assert "library" in req["library"].lower() or len(req["library"]) > 100
    assert "Troxel" in payload["student_weak"]


def test_offline_mode_must_not_silently_use_workers_ai():
    refuse_silent_cloud_fallback(offline=False, destination="workers_ai")
    with pytest.raises(CloudFallbackError):
        refuse_silent_cloud_fallback(offline=True, destination="workers_ai")
    with pytest.raises(CloudFallbackError):
        refuse_silent_cloud_fallback(offline=True, destination="write-feedback")


def test_write_feedback_adapter_matches_hosted_shape():
    fb = IRACFeedback(
        issue=SectionFeedback(score="Good", strengths="framed", gaps=""),
        rule=SectionFeedback(score="Needs Work", strengths="", gaps="missed UPAA"),
        application=SectionFeedback(score="Good", strengths="facts", gaps=""),
        conclusion=SectionFeedback(score="Good", strengths="clear", gaps=""),
        overall_grade="B",
        key_insight="Name the disclosure defect.",
        overall_feedback="Solid issue; rule needs the UPAA test.",
    )
    out = write_feedback_from_irac_feedback(fb)
    assert out["summary"] == "Solid issue; rule needs the UPAA test."
    assert out["letter"] == "B"
    assert out["improvements"] == ["Name the disclosure defect."]
    assert out["sections"]["issue"]["score"] == "Good"
    assert out["sections"]["rule"]["comment"] == "missed UPAA"
    round_trip = irac_feedback_from_write(out)
    assert round_trip["overall_grade"] == "B"
    assert round_trip["overall_feedback"] == out["summary"]


def _complete_irac_feedback(**overrides):
    data = {
        "summary": "The answer names recognition but skips the property split.",
        "strengths": ["Named the Nevada ceremony."],
        "improvements": ["Separate status from Forum State property law."],
        "sections": {
            "issue": {"score": "Good", "comment": "Named recognition."},
            "rule": {"score": "Needs Work", "comment": "Missed place of celebration."},
            "application": {"score": "Needs Work", "comment": "No facts on the Forum statute."},
            "conclusion": {"score": "Needs Work", "comment": "Too short."},
        },
        "letter": "C+",
    }
    data.update(overrides)
    return data


def test_validate_preserves_acceptable_alternatives_and_custom_rubric():
    req = validate_grade_request(
        _irac_payload(
            acceptable_alternatives=["public-policy exception for recognition"],
            rubric="Weight application twice; do not penalize a public-policy exception.",
        )
    )
    assert req["acceptable_alternatives"] == ["public-policy exception for recognition"]
    assert "Weight application twice" in req["rubric"]


def test_build_prompt_includes_alternatives_and_exercise_rubric():
    req = validate_grade_request(
        _irac_payload(
            acceptable_alternatives=["public-policy exception for recognition"],
            rubric="Weight application twice; do not penalize a public-policy exception.",
        )
    )
    prompt = build_grade_user_prompt(req)
    assert "public-policy exception for recognition" in prompt
    assert "Weight application twice" in prompt
    assert "ACCEPTABLE ALTERNATIVES" in prompt
    assert "EXERCISE RUBRIC" in prompt


def test_empty_object_is_incomplete_write_feedback():
    parsed = parse_write_feedback({}, "irac")
    issues = write_feedback_issues(parsed, "irac")
    assert issues
    assert write_clean_completion(
        parse_ok=True,
        parse_repaired=False,
        done_reason="stop",
        feedback=parsed,
        kind="irac",
    ) is False


def test_letter_a_without_sections_is_incomplete_write_feedback():
    parsed = parse_write_feedback({"letter": "A"}, "irac")
    issues = write_feedback_issues(parsed, "irac")
    assert any("section" in item for item in issues)
    assert parsed.get("letter") == "A"
    assert write_clean_completion(
        parse_ok=True,
        parse_repaired=False,
        done_reason="length",
        feedback=parsed,
        kind="irac",
    ) is False


def test_complete_feedback_is_clean_only_on_normal_stop():
    parsed = parse_write_feedback(_complete_irac_feedback(), "irac")
    assert write_feedback_issues(parsed, "irac") == []
    assert write_clean_completion(
        parse_ok=True,
        parse_repaired=False,
        done_reason="stop",
        feedback=parsed,
        kind="irac",
    ) is True
    assert write_clean_completion(
        parse_ok=True,
        parse_repaired=False,
        done_reason="length",
        feedback=parsed,
        kind="irac",
    ) is False


def test_invalid_score_is_incomplete_write_feedback():
    raw = _complete_irac_feedback()
    raw["sections"]["application"]["score"] = "A+"
    parsed = parse_write_feedback(raw, "irac")
    issues = write_feedback_issues(parsed, "irac")
    assert any("score" in item for item in issues)


def test_parse_write_feedback_normalizes_mpt_sections():
    raw = {
        "summary": "Cited outside the library.",
        "strengths": ["Clear heading"],
        "improvements": ["Drop Troxel"],
        "sections": {
            "task": {"score": "Needs Work", "comment": "Wrong product"},
            "library": {"score": "Missing", "comment": "Troxel not in packet"},
            "application": {"score": "Needs Work", "comment": ""},
            "conclusion": {"score": "Needs Work", "comment": ""},
        },
        "letter": "C",
    }
    out = parse_write_feedback(raw, "mpt")
    assert out["letter"] == "C"
    assert out["sections"]["library"]["comment"] == "Troxel not in packet"
    assert "issue" not in out["sections"]
