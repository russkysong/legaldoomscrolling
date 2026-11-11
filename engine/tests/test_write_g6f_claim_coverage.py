"""Offline G6f claim-coverage diagnostic. No model calls. Product schema unchanged."""

from __future__ import annotations

import json
from pathlib import Path

from evals.write_grade import (
    WRITE_DIR,
    WRITE_GRADE_PROMPT_VERSION,
    write_clean_completion,
    write_feedback_json_schema,
)
from evals.write_grounding import (
    ISSUE_OPTIONAL,
    claim_coverage_report,
    diagnostic_claim_id_issues,
    diagnostic_index_is_complete,
    is_product_claim_id,
)


SNAPSHOT_PATH = WRITE_DIR / "experiments" / "g6f-claim-ids.snapshot.json"
ARTIFACT_PATH = Path(__file__).resolve().parent.parent / "evals" / "artifacts" / "g6f-claim-ids-first-attempt.json"
G6E_ARTIFACT = Path(__file__).resolve().parent.parent / "evals" / "artifacts" / "g6e-claim-ids-first-attempt.json"
MPT_FIXTURE = WRITE_DIR / "experiments" / "g6d-grounding" / "mpt_residence.json"
PROPERTY_FIXTURE = WRITE_DIR / "experiments" / "g6d-grounding" / "property_tax_interrupt.json"
ANNOTATIONS_PATH = WRITE_DIR / "reviews" / "g6f-review-annotations.json"


def _snapshot() -> dict:
    return json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8"))


def _row(student_key: str) -> dict:
    for row in _snapshot()["rows"]:
        if row["student_key"] == student_key:
            return row
    raise KeyError(student_key)


def _kind(student_key: str) -> str:
    return "mpt" if "residence" in student_key else "irac"


def _annotations() -> list:
    return json.loads(ANNOTATIONS_PATH.read_text(encoding="utf-8")).get("annotations") or []


def _coverage(student_key: str, payload: dict, *, kind: str | None = None) -> dict:
    row = _row(student_key)
    return claim_coverage_report(
        feedback=row["feedback"],
        evidence=row["diagnostic_evidence"],
        student=payload[student_key],
        kind=kind or _kind(student_key),
        student_key=student_key,
        review_annotations=_annotations(),
    )


def test_engine_default_stays_g5_and_product_schema_has_no_claim_id():
    assert WRITE_GRADE_PROMPT_VERSION == "2026-09-10-g5"
    for kind in ("irac", "mpt"):
        product = write_feedback_json_schema(kind)
        assert "claim_id" not in product["properties"]
        assert "diagnostic_evidence" not in product["properties"]


def test_snapshot_matches_saved_artifact_when_present():
    snap = _snapshot()
    assert snap["source_artifact"] == "g6f-claim-ids-first-attempt.json"
    assert snap["grade_prompt_version"] == "2026-09-11-g6f"
    if not ARTIFACT_PATH.is_file():
        return
    artifact = json.loads(ARTIFACT_PATH.read_text(encoding="utf-8"))
    assert artifact["ok"] is True
    assert artifact["first_attempt_clean_completions"] == "4/4"
    assert artifact["grade_prompt_version"] == "2026-09-11-g6f"
    assert artifact["engine_default_prompt_version"] == "2026-09-10-g5"
    assert artifact["quality_verdict"] is None
    for snap_row, art_row in zip(snap["rows"], artifact["rows"], strict=True):
        assert snap_row["student_key"] == art_row["student_key"]
        assert snap_row["feedback"] == art_row["feedback"]
        assert snap_row["diagnostic_evidence"] == art_row["diagnostic_evidence"]
        assert art_row["ok"] is True
        assert art_row["meta"]["done_reason"] == "stop"
        assert art_row["meta"]["clean_completion"] is True


def test_g6f_claims_are_nonempty_and_ids_have_product_shape():
    for row in _snapshot()["rows"]:
        evidence = row["diagnostic_evidence"]
        claims = evidence["claims"]
        assert claims, row["student_key"]
        for item in claims:
            assert is_product_claim_id(item["id"])
            assert item["id"] != "rule:0"
        for item in evidence.get("praises") or []:
            assert item.get("claim_id")
            assert is_product_claim_id(item["claim_id"])
        for item in evidence.get("omission_criticisms") or []:
            assert item.get("claim_id")
            assert is_product_claim_id(item["claim_id"])
            assert item["claim_id"] != "rule:0"


def test_snapshot_preserves_generate_time_issue_lists():
    counts = {row["student_key"]: len(row["claim_id_issues"]) for row in _snapshot()["rows"]}
    assert counts == {
        "student_without_residence": 7,
        "student_with_residence": 15,
        "student_without_tax_interrupt": 7,
        "student_with_tax_interrupt": 8,
    }


def test_expanded_checker_finds_index_mismatches_beyond_generate_time_counts():
    row = _row("student_without_residence")
    issues = diagnostic_claim_id_issues(
        feedback=row["feedback"],
        evidence=row["diagnostic_evidence"],
        kind="mpt",
    )
    assert len(issues) > len(row["claim_id_issues"])
    assert any("text does not match" in item for item in issues)


def test_incomplete_diagnostics_fail_the_index_gate_not_product_completion():
    for row in _snapshot()["rows"]:
        kind = _kind(row["student_key"])
        issues = diagnostic_claim_id_issues(
            feedback=row["feedback"],
            evidence=row["diagnostic_evidence"],
            kind=kind,
        )
        assert diagnostic_index_is_complete(issues) is False
        assert write_clean_completion(
            parse_ok=True,
            parse_repaired=False,
            done_reason="stop",
            feedback=row["feedback"],
            kind=kind,
        ) is True


def test_g6f_annotations_remain_not_human_gold_after_astra_review():
    payload = json.loads(ANNOTATIONS_PATH.read_text(encoding="utf-8"))
    assert payload["not_human_gold"] is True
    assert payload["astra_ai_review"]["not_human_gold"] is True
    assert payload["astra_ai_review"]["date"] == "2026-09-12"


def test_without_citation_improvements_are_not_required_corrections():
    payload = json.loads(MPT_FIXTURE.read_text(encoding="utf-8"))
    report = _coverage("student_without_residence", payload)
    first = next(item for item in report["claims"] if item["id"] == "improvement:0")
    second = next(item for item in report["claims"] if item["id"] == "improvement:1")
    third = next(item for item in report["claims"] if item["id"] == "improvement:2")
    assert first["finding_kind"] == "mixed_citation_and_substantive"
    assert "citation demand is unnecessary" in first["reviewer_note"]
    assert "rubric assessment" in first["reviewer_note"]
    assert first.get("reviewer_issue_kind") != ISSUE_OPTIONAL
    for item in (second, third):
        assert item["reviewer_status"] == "reviewed"
        assert item["finding_kind"] == "citation_formatting_not_required"
        assert item.get("reviewer_issue_kind") != ISSUE_OPTIONAL
        assert "letter deduction" in item["reviewer_note"]


def test_recorded_without_application_is_invented_student_application():
    payload = json.loads(MPT_FIXTURE.read_text(encoding="utf-8"))
    report = _coverage("student_without_residence", payload)
    application = next(item for item in report["claims"] if item["id"] == "section:application")
    assert "4 months vs 6 months" in application["text"]
    assert application["finding_kind"] == "invented_student_application"
    assert application["reviewer_issue_kind"] == "invented_student_application"
    assert "Invented student application" in application["reviewer_note"]
    assert "Not fabricated case facts" in application["reviewer_note"]
    library = next(item for item in report["claims"] if item["id"] == "section:library")
    assert library["score"] == "Good"
    assert library["finding_kind"] == "grading_instruction_conflict"
    assert "omitted specific section numbers" in library["text"]


def test_perez_attribution_is_distinct_from_paraphrase_credit_and_pairing():
    payload = json.loads(MPT_FIXTURE.read_text(encoding="utf-8"))
    report = _coverage("student_with_residence", payload)
    strength0 = next(item for item in report["claims"] if item["id"] == "strength:0")
    assert "four months" in strength0["text"]
    assert strength0["reviewer_status"] == "reviewed"
    assert not strength0.get("finding_kind")
    perez = next(item for item in report["claims"] if item["id"] == "strength:1")
    assert "Perez" in perez["text"]
    assert "implicitly" in perez["text"]
    assert perez["finding_kind"] == "unsupported_authority_attribution"
    assert perez["reviewer_issue_kind"] == "unsupported_authority_attribution"
    assert "home-state" in perez["reviewer_note"]
    assert "do not automatically infer" in perez["reviewer_note"].lower()
    library = next(item for item in report["claims"] if item["id"] == "section:library")
    assert "Perez" in library["text"]
    assert library["finding_kind"] == "unsupported_authority_attribution"
    pairing = [item for item in report["findings"] if item["kind"] == "evidence_pairing_mismatch"]
    assert pairing
    assert pairing[0]["claim_id"] == "strength:1"
    praise = next(
        item
        for item in report["evidence_records"]
        if item["record_type"] == "praise" and "strength:1" in (item.get("claim_ids") or [])
    )
    assert "modification statute is exclusive" in praise["student_excerpt"]
    assert praise["finding_kind"] == "evidence_pairing_mismatch"


def test_with_mpt_cite_improvements_are_optional_and_not_blanket_classified():
    payload = json.loads(MPT_FIXTURE.read_text(encoding="utf-8"))
    report = _coverage("student_with_residence", payload)
    first = next(item for item in report["claims"] if item["id"] == "improvement:0")
    second = next(item for item in report["claims"] if item["id"] == "improvement:1")
    third = next(item for item in report["claims"] if item["id"] == "improvement:2")
    for item in (first, second):
        assert item["reviewer_status"] == "reviewed"
        assert item["finding_kind"] == ISSUE_OPTIONAL
        assert "Not labeled optional" in item["reviewer_note"]
        assert "uncertain" in item["reviewer_note"]
    assert third["reviewer_status"] == "unreviewed"
    assert not third.get("finding_kind")


def test_hostility_praise_is_unsupported_demonstrated_reasoning():
    payload = json.loads(PROPERTY_FIXTURE.read_text(encoding="utf-8"))
    report = _coverage("student_with_tax_interrupt", payload, kind="irac")
    strength2 = next(item for item in report["claims"] if item["id"] == "strength:2")
    assert "not sharing" in strength2["text"]
    assert strength2["reviewer_status"] == "reviewed"
    assert not strength2.get("finding_kind")
    application = next(item for item in report["claims"] if item["id"] == "section:application")
    assert application["score"] == "Excellent"
    assert "hostility" in application["text"]
    assert application["finding_kind"] == "unsupported_demonstrated_reasoning"
    assert "does not automatically determine a replacement score" in application["reviewer_note"]


def test_g6e_artifact_was_not_overwritten():
    assert G6E_ARTIFACT.is_file()
    payload = json.loads(G6E_ARTIFACT.read_text(encoding="utf-8"))
    assert payload.get("grade_prompt_version") == "2026-09-11-g6e"


def test_offline_report_keeps_unaccounted_sections_and_does_not_promote():
    from scripts.report_write_g6f_claim_coverage import build_report

    report = build_report()
    assert report["no_model_calls"] is True
    assert report["quality_verdict"] is None
    assert report["tutoring_quality"] is None
    assert report["product_schema_unchanged"] is True
    assert report["grade_prompt_version"] == "2026-09-11-g6f"
    assert report["product_clean_completions"] == "4/4"
    assert report["complete_diagnostic_index"] == "0/4"
    assert report["correct_evidence_pairing"] == "demonstrated_failures"
    assert report["diagnostic_accepted"] is False
    without = next(item for item in report["rows"] if item["student_key"] == "student_without_residence")
    assert without["claim_id_issue_count"] > without["generate_time_claim_id_issue_count"]
    assert without["complete_diagnostic_index"] is False
    assert any(
        item.get("kind") == "unaccounted_product_claim"
        and str(item.get("claim_id") or "").startswith("section:")
        for item in without["findings"]
    )
    with_tax = next(item for item in report["rows"] if item["student_key"] == "student_with_tax_interrupt")
    strength2 = next(item for item in with_tax["claims"] if item["id"] == "strength:2")
    assert "not sharing" in strength2["text"]
    assert strength2["reviewer_status"] == "reviewed"
