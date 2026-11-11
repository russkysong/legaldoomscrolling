"""Tests for core.py: reusable, privacy-first engine wrappers.

These tests do NOT require Ollama. They mock irac_engine.llm_client.chat so
only parsing/formatting is exercised.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from unittest import mock

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import core
from models import IRRACOutput, IRACFeedback, IssueSpottingResult, MBEQuestion


def _model_response() -> dict:
    return {
        "issue": "Whether contract formed?",
        "rule_statement": "Offer + acceptance + consideration.",
        "rule_exploration": "Restatement (Second) of Contracts § 24.",
        "application": "No acceptance.",
        "conclusion": "No contract.",
        "tips": ["Check mailbox rule."],
    }


def _feedback_response() -> dict:
    return {
        "issue": {"score": "Good", "strengths": "ok", "gaps": "more"},
        "rule": {"score": "Good", "strengths": "ok", "gaps": "more"},
        "application": {"score": "Needs Work", "strengths": "ok", "gaps": "more facts"},
        "conclusion": {"score": "Good", "strengths": "ok", "gaps": "more"},
        "overall_grade": "B+",
        "key_insight": "Apply facts more.",
        "overall_feedback": "Solid start.",
    }


def _issue_spot_response() -> dict:
    return {
        "student_caught": [{"name": "Offer", "rationale": "Facts show offer."}],
        "student_missed": [{"name": "Mailbox rule", "rationale": "Mailing acceptance."}],
        "student_extra": ["Tort"],
        "coverage_score": "1/2",
        "overall_feedback": "Good coverage.",
    }


def _mbe_response() -> dict:
    return {
        "facts": "Alice offered to sell Bob her car for $5,000.",
        "call_of_question": "Is there a contract?",
        "choices": [
            {"letter": "A", "text": "Yes, because offer and acceptance exist."},
            {"letter": "B", "text": "No, because the offer was revoked."},
            {"letter": "C", "text": "Yes, because Bob paid."},
            {"letter": "D", "text": "No, because the price was not certain."},
        ],
        "correct_letter": "A",
        "explanations": {"A": "Correct.", "B": "Wrong.", "C": "Wrong.", "D": "Wrong."},
        "area": "Contracts",
    }


def _mock_chat(side_effect=None):
    def chat(*args, **kwargs):
        messages = kwargs.get("messages", [])
        user = next((m["content"] for m in messages if m.get("role") == "user"), "")

        # Order matters: specific grader prompts before generic JSON fallback.
        if "Grade the coverage" in user or "Student's spotted issues" in user:
            return {"message": {"content": json.dumps(_issue_spot_response())}}
        if "Grade the student's IRAC" in user or "Grade the essay" in user:
            return {"message": {"content": json.dumps(_feedback_response())}}
        if "MBE-style question" in user or "one MBE-style" in user:
            return {"message": {"content": json.dumps(_mbe_response())}}
        if "Analyze this American law school hypo using the requested legal-writing format" in user:
            return {"message": {"content": json.dumps(_model_response())}}
        # hypo / default outline fallback
        return {"message": {"content": "Fact pattern text."}}

    return chat


@mock.patch("irac_engine.llm_client.chat")
def test_generate_returns_irreac(mock_chat):
    mock_chat.side_effect = _mock_chat()
    result = core.generate("Alice offered Bob $100.", "Contracts")
    assert isinstance(result, IRRACOutput)
    assert result.issue
    assert result.conclusion


@mock.patch("irac_engine.llm_client.chat")
def test_generate_does_not_inject_outline_excerpts(mock_chat):
    mock_chat.side_effect = _mock_chat()
    core.generate("Alice offered Bob $100.", "Contracts")

    calls = [c.kwargs for c in mock_chat.call_args_list]
    user_msgs = " ".join(
        str(c.get("messages", [])) for c in calls
    )
    assert "RULE-REFERENCE EXCERPTS" not in user_msgs
    assert "STUDENT'S OUTLINE EXCERPTS" not in user_msgs


@mock.patch("irac_engine.llm_client.chat")
def test_grade_generates_model_then_compares(mock_chat):
    mock_chat.side_effect = _mock_chat()
    result = core.grade("Alice offered Bob $100.", "Contracts", "No contract.")
    assert isinstance(result, IRACFeedback)
    assert result.overall_grade == "B+"
    assert mock_chat.call_count == 2


def _complete_write_grade(*, kind: str = "mpt") -> dict:
    if kind == "mpt":
        sections = {
            "task": {"score": "Needs Work", "comment": "Wrong product"},
            "library": {"score": "Missing", "comment": "Troxel is outside the packet."},
            "application": {"score": "Needs Work", "comment": "Did not apply § 12-204."},
            "conclusion": {"score": "Needs Work", "comment": "Advised an immediate modify."},
        }
    else:
        sections = {
            "issue": {"score": "Good", "comment": "Named recognition."},
            "rule": {"score": "Needs Work", "comment": "Missed place of celebration."},
            "application": {"score": "Needs Work", "comment": "Skipped the Forum statute."},
            "conclusion": {"score": "Needs Work", "comment": "Too short."},
        }
    return {
        "summary": "Cited outside the library." if kind == "mpt" else "Skipped property.",
        "strengths": ["Clear heading"] if kind == "mpt" else ["Named Nevada."],
        "improvements": ["Use only the supplied library."] if kind == "mpt" else ["Separate property."],
        "sections": sections,
        "letter": "C",
    }


def _write_grade_kwargs(**overrides):
    data = {
        "facts": "Oak State issued the decree. Maya moved to Linden four months ago.",
        "area": "MPT",
        "prompt": "May Linden modify?",
        "reference": "Linden may not modify under § 12-204.",
        "student_answer": "Apply Troxel and modify immediately.",
        "library": "§ 12-204. A Linden court may not modify another state's order.",
        "kind": "mpt",
    }
    data.update(overrides)
    return data


@mock.patch("irac_engine.llm_client.chat")
def test_grade_against_reference_does_not_generate_a_model_answer(mock_chat):
    mock_chat.return_value = {
        "message": {"content": json.dumps(_complete_write_grade())},
        "done_reason": "stop",
    }
    result = core.grade_against_reference(**_write_grade_kwargs())
    assert mock_chat.call_count == 1
    format_arg = mock_chat.call_args.kwargs.get("format")
    assert isinstance(format_arg, dict)
    assert "letter" in format_arg.get("properties", {})
    blob = " ".join(
        m.get("content", "") for m in mock_chat.call_args.kwargs["messages"]
    ).lower()
    assert "do not write a new model answer" in blob or "do not rewrite" in blob
    assert "analyze this american law school hypo" not in blob
    assert result["letter"] == "C"
    assert result["sections"]["library"]["score"] == "Missing"
    _, meta = core.grade_against_reference_recorded(**_write_grade_kwargs())
    from evals.write_grade import WRITE_GRADE_PROMPT_VERSION, WRITE_GRADE_PROMPT_VERSION_G6

    assert meta.get("grade_prompt_version") == WRITE_GRADE_PROMPT_VERSION
    _, meta_g6 = core.grade_against_reference_recorded(
        **_write_grade_kwargs(),
        grade_prompt_version=WRITE_GRADE_PROMPT_VERSION_G6,
    )
    assert meta_g6.get("grade_prompt_version") == WRITE_GRADE_PROMPT_VERSION_G6
    g6_system = mock_chat.call_args.kwargs["messages"][0]["content"]
    assert "Score consequence follows" in g6_system
    assert WRITE_GRADE_PROMPT_VERSION == "2026-09-10-g5"


@mock.patch("irac_engine.llm_client.chat")
def test_grade_against_reference_passes_alternatives_and_rubric(mock_chat):
    mock_chat.return_value = {
        "message": {"content": json.dumps(_complete_write_grade(kind="irac"))},
        "done_reason": "stop",
    }
    core.grade_against_reference(
        facts="Dana and Priya married in Nevada.",
        student_answer="Forum State may refuse recognition on public policy.",
        reference="Recognize unless public policy; property follows Forum statute.",
        area="Family Law",
        prompt="Which law decides validity?",
        kind="irac",
        acceptable_alternatives=[
            "A public-policy exception can refuse recognition of the Nevada marriage."
        ],
        rubric="Weight application twice; do not penalize a public-policy exception.",
    )
    blob = " ".join(
        m.get("content", "") for m in mock_chat.call_args.kwargs["messages"]
    )
    assert "public-policy exception can refuse recognition" in blob
    assert "Weight application twice" in blob


@mock.patch("irac_engine.llm_client.chat")
def test_grade_against_reference_rejects_empty_object(mock_chat):
    from evals.write_grade import GradeCompletionError

    mock_chat.return_value = {
        "message": {"content": "{}"},
        "done_reason": "stop",
        "total_duration": 1_000_000,
    }
    with pytest.raises(GradeCompletionError):
        core.grade_against_reference(**_write_grade_kwargs())
    feedback, meta = core.grade_against_reference_recorded(**_write_grade_kwargs())
    assert meta["clean_completion"] is False
    assert meta["raw_response"] == "{}"
    assert meta["done_reason"] == "stop"
    assert meta.get("total_duration_ns") == 1_000_000
    assert feedback.get("letter") != "A" or not feedback.get("sections")


@mock.patch("irac_engine.llm_client.chat")
def test_grade_against_reference_rejects_length_stop_with_letter_a(mock_chat):
    from evals.write_grade import GradeCompletionError

    mock_chat.return_value = {
        "message": {"content": json.dumps({"letter": "A"})},
        "done_reason": "length",
        "eval_count": 1536,
    }
    with pytest.raises(GradeCompletionError):
        core.grade_against_reference(**_write_grade_kwargs())
    feedback, meta = core.grade_against_reference_recorded(**_write_grade_kwargs())
    assert meta["done_reason"] == "length"
    assert meta["clean_completion"] is False
    assert meta["eval_count"] == 1536
    assert feedback.get("letter") == "A"
    assert not feedback.get("sections")


@mock.patch("irac_engine.llm_client.chat")
def test_issue_spot_returns_result(mock_chat):
    mock_chat.side_effect = _mock_chat()
    result = core.issue_spot("Alice mailed acceptance.", "Contracts", "Offer")
    assert isinstance(result, IssueSpottingResult)
    assert result.coverage_score == "1/2"


@mock.patch("irac_engine.llm_client.chat")
def test_hypo_returns_string(mock_chat):
    mock_chat.return_value = {"message": {"content": "Alice agreed to sell Bob her bicycle."}}
    result = core.hypo("Contracts", "Single issue", "Offer & Acceptance")
    assert isinstance(result, str)
    assert result.strip()


@mock.patch("irac_engine.llm_client.chat")
def test_mbe_returns_mbequestion(mock_chat):
    mock_chat.side_effect = _mock_chat()
    result = core.mbe("Contracts", "Medium")
    assert isinstance(result, MBEQuestion)
    assert result.correct_letter == "A"


def test_launcher_grade_does_not_call_workers_ai():
    import inspect

    import launch
    from evals.write_grade import refuse_silent_cloud_fallback

    src = inspect.getsource(launch._dispatch_api)
    assert "write-feedback" not in src
    assert "workers_ai" not in src.lower()
    refuse_silent_cloud_fallback(offline=True, destination="ollama")


@mock.patch("default_outlines.load")
def test_outline_summary_returns_dict(mock_load):
    mock_load.return_value = "# Contracts Outline\n\n> AI-generated...\n\n## Offer\n..."
    result = core.outline_summary("Contracts")
    assert result["area"] == "Contracts"
    assert result["ai_generated_disclosure"] is True
    assert result["word_count"] > 0
    assert "Offer" in result["topics"]
