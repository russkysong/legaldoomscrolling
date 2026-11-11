"""Offline G6d claim-coverage diagnostic. No model calls. Product schema unchanged."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from evals.write_grade import WRITE_DIR, write_feedback_json_schema
from evals.write_grounding import (
    EXCERPT_ABSENCE,
    ISSUE_OPTIONAL,
    claim_coverage_report,
    excerpt_is_exact_student_quote,
    excerpt_is_typography_normalized_quote,
    product_claims,
)


SNAPSHOT_PATH = WRITE_DIR / "experiments" / "g6d-evidence-arm.snapshot.json"
ARTIFACT_PATH = ROOT / "evals" / "artifacts" / "g6d-evidence-first-attempt.json"
MPT_FIXTURE = WRITE_DIR / "experiments" / "g6d-grounding" / "mpt_residence.json"
PROPERTY_FIXTURE = WRITE_DIR / "experiments" / "g6d-grounding" / "property_tax_interrupt.json"


def _snapshot() -> dict:
    return json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8"))


def _row(student_key: str) -> dict:
    for row in _snapshot()["rows"]:
        if row["student_key"] == student_key:
            return row
    raise KeyError(student_key)


def _mpt_payload() -> dict:
    return json.loads(MPT_FIXTURE.read_text(encoding="utf-8"))


def _prop_payload() -> dict:
    return json.loads(PROPERTY_FIXTURE.read_text(encoding="utf-8"))


def _mpt_sections():
    return {
        "task": {"score": "Good", "comment": "task ok"},
        "library": {"score": "Good", "comment": "library ok"},
        "application": {"score": "Good", "comment": "app ok"},
        "conclusion": {"score": "Good", "comment": "conc ok"},
    }


def _report(row, payload, student_key, *, annotations=None, kind="mpt"):
    return claim_coverage_report(
        feedback=row["feedback"],
        evidence=row["diagnostic_evidence"],
        student=payload[student_key],
        kind=kind,
        student_key=student_key,
        review_annotations=annotations,
    )


def test_product_schema_still_has_no_diagnostic_fields():
    product = write_feedback_json_schema("mpt")
    assert "diagnostic_evidence" not in product["properties"]
    assert "claim_id" not in product["properties"]


def test_product_claims_have_stable_ids_and_locations():
    row = _row("student_without_residence")
    claims = product_claims(row["feedback"], kind="mpt")
    ids = [item["id"] for item in claims]
    assert ids == list(dict.fromkeys(ids))
    locations = {item["location"] for item in claims}
    assert locations <= {"summary", "strength", "improvement", "section"}
    summary_claims = [item for item in claims if item["location"] == "summary"]
    assert any("home-state duration" in item["text"] for item in summary_claims)
    assert len([item for item in claims if item["location"] == "strength"]) == 4
    assert any(item["id"] == "section:application" for item in claims)


def test_saved_g6d_without_summary_home_state_praise_is_uncovered():
    row = _row("student_without_residence")
    payload = _mpt_payload()
    report = _report(row, payload, "student_without_residence", annotations=[])
    uncovered = report["uncovered_claims"]
    assert any(
        item["location"] == "summary" and "home-state duration" in item["text"]
        for item in uncovered
    )
    assert report["quality_verdict"] is None
    assert report["entailment"] is None


def test_saved_g6d_with_perez_praise_is_uncovered():
    row = _row("student_with_residence")
    payload = _mpt_payload()
    report = _report(row, payload, "student_with_residence", annotations=[])
    perez = [
        item
        for item in report["uncovered_claims"]
        if item["location"] == "strength" and "Perez v. Hale" in item["text"]
    ]
    assert perez, report["uncovered_claims"]
    assert all(item["id"].startswith("strength:") for item in perez)


def test_every_product_claim_is_retained_not_silently_dropped():
    row = _row("student_with_residence")
    payload = _mpt_payload()
    claims = product_claims(row["feedback"], kind="mpt")
    report = _report(row, payload, "student_with_residence", annotations=[])
    assert {item["id"] for item in claims} == {item["id"] for item in report["claims"]}
    assert len(row["feedback"]["strengths"]) == len(
        [item for item in claims if item["location"] == "strength"]
    )


def test_citation_texts_are_not_auto_classified_as_optional():
    must_cite = "You must cite § 12-204 or lose marks"
    wrong_cite = "Your citation supports the opposite rule; correct your analysis"
    feedback = {
        "summary": "Memo graded.",
        "strengths": [],
        "improvements": [must_cite, wrong_cite],
        "sections": _mpt_sections(),
        "letter": "B",
    }
    report = claim_coverage_report(
        feedback=feedback,
        evidence={"praises": [], "omission_criticisms": []},
        student="Linden lacks power to modify.",
        kind="mpt",
        student_key="synthetic-cite",
        review_annotations=[],
        rubric="Do not demand a statute citation.",
        acceptable_alternatives=[],
    )
    improvements = [item for item in report["claims"] if item["location"] == "improvement"]
    assert [item["text"] for item in improvements] == [must_cite, wrong_cite]
    for item in improvements:
        assert item["reviewer_status"] == "unreviewed"
        assert not item.get("reviewer_issue_kind")
        assert item.get("reviewer_requirement_source") != "rubric"
        assert item.get("issue_kind") != ISSUE_OPTIONAL
        assert item.get("requirement_source") != "rubric"
    assert not any(
        item.get("kind") == "conflicts_with_acceptable_alternative" for item in report["findings"]
    )


def test_acceptable_alternative_conflict_is_recorded_not_inferred():
    row = _row("student_with_residence")
    payload = _mpt_payload()
    bare = _report(row, payload, "student_with_residence", annotations=[])
    assert not any(
        item["kind"] == "conflicts_with_acceptable_alternative" for item in bare["findings"]
    )
    annotated = _report(
        row,
        payload,
        "student_with_residence",
        annotations=[
            {
                "student_key": "student_with_residence",
                "claim_id": "improvement:0",
                "reviewer_status": "reviewed",
                "reviewer_conflicts_with_acceptable_alternative": True,
            }
        ],
    )
    conflicts = [
        item
        for item in annotated["findings"]
        if item["kind"] == "conflicts_with_acceptable_alternative"
    ]
    assert conflicts
    assert conflicts[0]["claim_id"] == "improvement:0"
    improvement = next(item for item in annotated["claims"] if item["id"] == "improvement:0")
    assert improvement["reviewer_status"] == "reviewed"
    assert improvement["reviewer_conflicts_with_acceptable_alternative"] is True


def test_absence_record_separates_grader_absent_reasoning_from_quoted_context():
    row = _row("student_without_tax_interrupt")
    payload = _prop_payload()
    report = _report(
        row,
        payload,
        "student_without_tax_interrupt",
        annotations=[],
        kind="irac",
    )
    absences = [
        item
        for item in report["evidence_records"]
        if item.get("grader_kind") == EXCERPT_ABSENCE
    ]
    assert absences
    for item in absences:
        assert item["grader_absent_reasoning"]
        assert item["reviewer_status"] == "unreviewed"
        if item.get("context_excerpt"):
            assert item["grader_absent_reasoning"] != item["context_excerpt"]
    quiet = next(
        item
        for item in absences
        if "quiet title" in (item.get("context_excerpt") or "")
    )
    assert "qualif" in quiet["grader_absent_reasoning"].lower()


def test_present_conclusion_scored_missing_is_recorded_not_inferred():
    row = _row("student_without_tax_interrupt")
    payload = _prop_payload()
    bare = _report(
        row,
        payload,
        "student_without_tax_interrupt",
        annotations=[],
        kind="irac",
    )
    assert not any(item["kind"] == "present_text_scored_missing" for item in bare["findings"])
    annotated = _report(
        row,
        payload,
        "student_without_tax_interrupt",
        annotations=[
            {
                "student_key": "student_without_tax_interrupt",
                "claim_id": "section:conclusion",
                "reviewer_status": "reviewed",
                "finding_kind": "present_text_scored_missing",
                "reviewer_issue_kind": "incorrect_reasoning",
                "reviewer_note": "Absence of the required qualification, not absence of a conclusion.",
            }
        ],
        kind="irac",
    )
    missing = [
        item
        for item in annotated["findings"]
        if item["kind"] == "present_text_scored_missing"
    ]
    assert missing
    assert missing[0]["claim_id"] == "section:conclusion"
    assert row["feedback"]["sections"]["conclusion"]["score"] == "Missing"
    assert "should quiet title" in payload["student_without_tax_interrupt"]


def test_coverage_means_linked_not_supported():
    row = _row("student_with_tax_interrupt")
    payload = _prop_payload()
    report = _report(
        row,
        payload,
        "student_with_tax_interrupt",
        annotations=[],
        kind="irac",
    )
    linked = [item for item in report["claims"] if item["covered"]]
    assert linked
    assert all(item.get("entailment") is None for item in report["evidence_records"])
    assert report["quality_verdict"] is None
    note = (report.get("note") or "").lower()
    assert "linked" in note
    assert "not" in note and "support" in note


def test_strict_quote_preserved_typography_normalized_is_separate_and_not_entailment():
    student = _prop_payload()["student_with_tax_interrupt"]
    excerpt = "Nia's 2020 walk did not stop the possession."
    assert excerpt_is_exact_student_quote(excerpt, student) is False
    assert excerpt_is_typography_normalized_quote(excerpt, student) is True
    row = _row("student_with_tax_interrupt")
    report = claim_coverage_report(
        feedback=row["feedback"],
        evidence=row["diagnostic_evidence"],
        student=student,
        kind="irac",
        student_key="student_with_tax_interrupt",
        review_annotations=[],
    )
    interrupt = next(
        item
        for item in report["evidence_records"]
        if "did not stop the possession" in (item.get("student_excerpt") or "")
    )
    assert interrupt["strict_quote"] is False
    assert interrupt["typography_normalized_quote"] is True
    assert interrupt.get("entailment") is None
    assert report["quality_verdict"] is None


def test_snapshot_matches_saved_artifact_when_present():
    if not ARTIFACT_PATH.is_file():
        return
    artifact = json.loads(ARTIFACT_PATH.read_text(encoding="utf-8"))
    snap = _snapshot()
    assert snap["source_artifact"] == "g6d-evidence-first-attempt.json"
    for snap_row, art_row in zip(snap["rows"], artifact["rows"], strict=True):
        assert snap_row["student_key"] == art_row["student_key"]
        assert snap_row["feedback"] == art_row["feedback"]
        assert snap_row["diagnostic_evidence"] == art_row["diagnostic_evidence"]


def test_offline_report_keeps_perez_and_home_state_uncovered():
    from scripts.report_write_g6d_claim_coverage import build_report

    report = build_report()
    assert report["no_model_calls"] is True
    assert report["quality_verdict"] is None
    assert report["product_schema_unchanged"] is True
    without = next(item for item in report["rows"] if item["student_key"] == "student_without_residence")
    with_row = next(item for item in report["rows"] if item["student_key"] == "student_with_residence")
    assert any(
        item.get("kind") == "uncovered_claim" and "home-state duration" in item["text"]
        for item in without["findings"]
    )
    assert any(
        item.get("kind") == "uncovered_claim" and "Perez v. Hale" in item["text"]
        for item in with_row["findings"]
    )
    cite_improvements = [
        item
        for item in without["claims"]
        if item["location"] == "improvement" and "cited" in item["text"].lower()
    ]
    assert cite_improvements
    assert all(item.get("reviewer_status") == "unreviewed" for item in cite_improvements)
    assert all(item.get("reviewer_issue_kind") != ISSUE_OPTIONAL for item in cite_improvements)
    assert any(
        item.get("kind") == "conflicts_with_acceptable_alternative"
        for item in with_row["findings"]
    )
    without_tax = next(
        item for item in report["rows"] if item["student_key"] == "student_without_tax_interrupt"
    )
    assert any(item.get("kind") == "present_text_scored_missing" for item in without_tax["findings"])
    quiet = next(
        item
        for item in without_tax["evidence_records"]
        if "quiet title" in (item.get("context_excerpt") or item.get("student_excerpt") or "")
    )
    note = (quiet.get("reviewer_note") or "").lower()
    assert "required qualification" in note
    assert "unqualified conclusion" not in note
