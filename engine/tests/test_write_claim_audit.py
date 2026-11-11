"""Offline tests for Write grading claim audit.

Never call Ollama. Frozen cases cover the three errors found in the
saved Family/MPT pilot. Do not change fixture student answers to make
these pass.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from evals.write_claim_audit import EVALUATOR_VERSION, audit_write_feedback
from evals.write_grade import (
    WRITE_DIR,
    build_grade_user_prompt,
    grade_system_prompt,
    validate_grade_request,
    write_feedback_json_schema,
)

CASES_PATH = WRITE_DIR / "claim_error_cases.json"


def _load_case(case: dict) -> tuple[dict, dict, str]:
    fixture = json.loads((WRITE_DIR / case["fixture"]).read_text(encoding="utf-8"))
    student = fixture[case["student_key"]]
    return fixture, case["feedback"], student


def test_claim_error_cases_flag_the_three_demonstrated_errors():
    cases = json.loads(CASES_PATH.read_text(encoding="utf-8"))
    assert [c["id"] for c in cases] == [
        "family-strong-ffcc-location",
        "mpt-alternative-perez-credit",
        "mpt-strong-invented-12-08",
        "family-strong-ffcc-false-omission",
    ]
    for case in cases:
        fixture, feedback, student = _load_case(case)
        report = audit_write_feedback(
            feedback,
            student_answer=student,
            reference=fixture["reference"],
            library=fixture.get("library") or "",
            kind=case["kind"],
        )
        kinds = {item["kind"] for item in report["claims"] if item["status"] == "contradicted"}
        assert case["expect_kind"] in kinds, (case["id"], report["claims"])


def test_student_strong_full_faith_is_in_rule_not_application():
    fixture = json.loads((WRITE_DIR / "family_layers.json").read_text(encoding="utf-8"))
    student = fixture["student_strong"].lower()
    rule, application = student.split("application:", 1)
    assert "full faith and credit" in rule
    assert "full faith and credit" not in application


def test_mpt_alternative_student_has_neither_perez_nor_statute_numbers():
    fixture = json.loads((WRITE_DIR / "mpt_linden.json").read_text(encoding="utf-8"))
    student = fixture["student_alternative"]
    assert "Perez" not in student
    assert "12-201" not in student
    assert "12-204" not in student
    assert "12-208" not in student


def test_failed_to_cite_is_not_student_credit():
    fixture = json.loads((WRITE_DIR / "mpt_linden.json").read_text(encoding="utf-8"))
    feedback = {
        "summary": "The student cited Troxel.",
        "strengths": [],
        "improvements": [],
        "sections": {
            "library": {
                "score": "Missing",
                "comment": "The student also failed to properly apply or cite § 12-201, § 12-204, § 12-208, and Perez v. Hale.",
            }
        },
        "letter": "F",
    }
    report = audit_write_feedback(
        feedback,
        student_answer=fixture["student_outside"],
        reference=fixture["reference"],
        library=fixture["library"],
        kind="mpt",
    )
    kinds = {item["kind"] for item in report["claims"] if item["status"] == "contradicted"}
    assert "attributed_not_in_student" not in kinds


def test_grade_prompts_distinguish_student_from_reference_and_library():
    req = validate_grade_request(
        {
            "kind": "mpt",
            "area": "MPT",
            "prompt": "May Linden modify?",
            "facts": "Noah lived in Linden four months.",
            "reference": "Linden may not modify under § 12-204.",
            "student_answer": "Advise no modification.",
            "library": "§ 12-204 bars modification.",
        }
    )
    system = grade_system_prompt("mpt")
    user = build_grade_user_prompt(req)
    blob = f"{system}\n{user}".lower()
    assert "only in the model" in blob or "only in the model answer" in blob or "appear only in" in blob
    assert "invent" in blob and "section" in blob


def test_write_feedback_schema_requires_kind_sections_and_letter():
    irac = write_feedback_json_schema("irac")
    mpt = write_feedback_json_schema("mpt")
    assert irac["required"] == ["summary", "strengths", "improvements", "sections", "letter"]
    assert set(irac["properties"]["sections"]["required"]) == {
        "issue",
        "rule",
        "application",
        "conclusion",
    }
    assert set(mpt["properties"]["sections"]["required"]) == {
        "task",
        "library",
        "application",
        "conclusion",
    }
    assert "A" in irac["properties"]["letter"]["enum"]
    assert "issue" not in mpt["properties"]["sections"]["properties"]


def test_evaluator_examples_cover_speech_act_defects():
    examples = json.loads((WRITE_DIR / "evaluator_examples.json").read_text(encoding="utf-8"))
    assert examples["evaluator_version_target"] == EVALUATOR_VERSION
    for case in examples["examples"]:
        report = audit_write_feedback(
            case["feedback"],
            student_answer=case["student_answer"],
            reference=case["reference"],
            library=case.get("library") or "",
            kind=case["kind"],
        )
        assert report["evaluator_version"] == EVALUATOR_VERSION
        assert "substantive_ok" not in report
        assert report.get("quality_verdict") is None
        kinds = {item["kind"] for item in report["claims"]}
        statuses = {(item["kind"], item["status"]) for item in report["claims"]}
        if case.get("must_not_treat_as_quality_pass"):
            assert any(
                item["status"] == "contradicted" for item in report["claims"]
            ), case["id"]
        if "forbid_kind" in case:
            contradicted_kinds = {
                item["kind"] for item in report["claims"] if item["status"] == "contradicted"
            }
            assert case["forbid_kind"] not in contradicted_kinds, (case["id"], report["claims"])
        if "expect_kind" in case:
            assert any(
                item["kind"] == case["expect_kind"] and item["status"] == case["expect_status"]
                for item in report["claims"]
            ), (case["id"], report["claims"])


def test_unmatched_feedback_is_unreviewed_not_supported():
    report = audit_write_feedback(
        {
            "summary": "Overall the organization is uneven.",
            "strengths": [],
            "improvements": [],
            "sections": {},
            "letter": "B",
        },
        student_answer="Forum State should recognize the Nevada ceremony.",
        reference="Recognize unless public policy applies.",
        library="",
        kind="irac",
    )
    assert report["unreviewed"] >= 1
    assert report["quality_verdict"] is None
    assert "substantive_ok" not in report
    kinds = {item["kind"] for item in report["claims"]}
    assert "unreviewed_span" in kinds
    assert not any(item["status"] == "supported" for item in report["claims"])
