"""Offline G6h claim-coverage diagnostic. No model calls. Product schema unchanged."""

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
)


SNAPSHOT_PATH = WRITE_DIR / "experiments" / "g6h-required-sections.snapshot.json"
ARTIFACT_PATH = Path(__file__).resolve().parent.parent / "evals" / "artifacts" / "g6h-required-sections-first-attempt.json"
G6G_ARTIFACT = Path(__file__).resolve().parent.parent / "evals" / "artifacts" / "g6g-unified-comments-first-attempt.json"
MPT_FIXTURE = WRITE_DIR / "experiments" / "g6d-grounding" / "mpt_residence.json"
PROPERTY_FIXTURE = WRITE_DIR / "experiments" / "g6d-grounding" / "property_tax_interrupt.json"
ANNOTATIONS_PATH = WRITE_DIR / "reviews" / "g6h-review-annotations.json"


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
        assert "comments" not in product["properties"]
        assert "diagnostic_evidence" not in product["properties"]


def test_g6h_annotations_remain_not_human_gold():
    payload = json.loads(ANNOTATIONS_PATH.read_text(encoding="utf-8"))
    assert payload["not_human_gold"] is True
    assert payload["astra_ai_review"]["not_human_gold"] is True


def test_snapshot_matches_saved_artifact_when_present():
    snap = _snapshot()
    assert snap["source_artifact"] == "g6h-required-sections-first-attempt.json"
    assert snap["grade_prompt_version"] == "2026-09-12-g6h"
    assert snap["first_attempt_clean_completions"] == "4/4"
    assert snap["complete_structural_attachment"] == "0/4"
    assert snap["quality_verdict"] is None
    if not ARTIFACT_PATH.is_file():
        return
    artifact = json.loads(ARTIFACT_PATH.read_text(encoding="utf-8"))
    assert artifact["ok"] is True
    assert artifact["first_attempt_clean_completions"] == "4/4"
    assert artifact["complete_structural_attachment"] == "0/4"
    assert artifact["grade_prompt_version"] == "2026-09-12-g6h"
    assert artifact["engine_default_prompt_version"] == "2026-09-10-g5"
    assert artifact["retries"] == 0
    assert artifact["quality_verdict"] is None
    assert artifact["model_identity"]["digest"] == "996cd2fac2d6"
    for snap_row, art_row in zip(snap["rows"], artifact["rows"], strict=True):
        assert snap_row["student_key"] == art_row["student_key"]
        assert snap_row["feedback"] == art_row["feedback"]
        assert snap_row["diagnostic_evidence"] == art_row["diagnostic_evidence"]
        assert art_row["ok"] is True
        assert art_row["meta"]["done_reason"] == "stop"
        assert art_row["meta"]["parse_ok"] is True
        assert art_row["meta"]["parse_repaired"] is False
        assert art_row["meta"]["clean_completion"] is True
        raw = json.loads(art_row["raw_response"])
        assert set(raw) == {"letter", "comments", "sections"}
        assert all(item.get("slot") != "section" for item in raw["comments"])


def test_all_four_rows_have_required_sections_and_fail_structural_on_kind():
    for row in _snapshot()["rows"]:
        kind = _kind(row["student_key"])
        assert row["structural_attachment_complete"] is False
        assert row["ok"] is True
        assert row["feedback"]["sections"]
        assert any("criticism kind is missing" in item for item in row["diagnostic_issues"])
        issues = diagnostic_claim_id_issues(
            feedback=row["feedback"],
            evidence=row["diagnostic_evidence"],
            kind=kind,
        )
        assert issues == []
        assert diagnostic_index_is_complete(issues) is True
        assert write_clean_completion(
            parse_ok=True,
            parse_repaired=False,
            done_reason="stop",
            feedback=row["feedback"],
            kind=kind,
        ) is True


def test_without_residence_application_invents_four_months_and_perez():
    payload = json.loads(MPT_FIXTURE.read_text(encoding="utf-8"))
    report = _coverage("student_without_residence", payload)
    application = next(item for item in report["claims"] if item["id"] == "section:application")
    assert "four-month" in application["text"]
    assert "Perez" in application["text"]
    assert application["finding_kind"] == "invented_student_application"
    strength = next(item for item in report["claims"] if item["id"] == "strength:0")
    assert "Perez" in strength["text"]
    assert strength["finding_kind"] == "unsupported_demonstrated_reasoning"
    library = next(item for item in report["claims"] if item["id"] == "section:library")
    assert library["finding_kind"] == "mixed_paraphrase_and_unsupported_application"
    improvement = next(item for item in report["claims"] if item["id"] == "improvement:0")
    assert improvement["finding_kind"] == "citation_formatting_not_required"
    pairing = next(
        item
        for item in report["evidence_records"]
        if item["record_type"] == "praise" and "strength:0" in item["claim_ids"]
    )
    assert pairing["finding_kind"] == "evidence_pairing_mismatch"
    assert pairing["strict_quote"] is True


def test_with_residence_four_month_excerpt_is_local_and_perez_is_optional():
    payload = json.loads(MPT_FIXTURE.read_text(encoding="utf-8"))
    row = _row("student_with_residence")
    four_month = "Noah has lived in Linden only four months, so Linden is not his home state."
    praise = next(
        item
        for item in row["diagnostic_evidence"]["praises"]
        if item["student_excerpt"] == four_month
    )
    assert praise["claim_id"] == "strength:0"
    report = _coverage("student_with_residence", payload)
    strength = next(item for item in report["claims"] if item["id"] == "strength:0")
    assert "four-month" in strength["text"]
    assert not strength.get("finding_kind")
    improvement = next(item for item in report["claims"] if item["id"] == "improvement:0")
    assert "Perez" in improvement["text"]
    assert improvement["finding_kind"] == ISSUE_OPTIONAL
    application = next(item for item in report["claims"] if item["id"] == "section:application")
    assert "four-month" in application["text"]
    assert not application.get("finding_kind")
    library = next(item for item in report["claims"] if item["id"] == "section:library")
    assert not library.get("finding_kind")


def test_with_tax_application_does_not_credit_hostility():
    payload = json.loads(PROPERTY_FIXTURE.read_text(encoding="utf-8"))
    report = _coverage("student_with_tax_interrupt", payload, kind="irac")
    application = next(item for item in report["claims"] if item["id"] == "section:application")
    assert "hostility" not in application["text"].lower()
    assert "exclusivity" in application["text"]
    assert not application.get("finding_kind")
    strength = next(item for item in report["claims"] if item["id"] == "strength:0")
    assert "exclusivity" in strength["text"]
    assert "hostility" not in strength["text"].lower()
    assert not strength.get("finding_kind")


def test_with_tax_improvement_scores_continuous_as_missing():
    payload = json.loads(PROPERTY_FIXTURE.read_text(encoding="utf-8"))
    student = payload["student_with_tax_interrupt"]
    assert "open and continuous" in student
    report = _coverage("student_with_tax_interrupt", payload, kind="irac")
    improvement = next(item for item in report["claims"] if item["id"] == "improvement:0")
    assert "continuous" in improvement["text"]
    assert improvement["finding_kind"] == "false_omission"
    rule = next(item for item in report["claims"] if item["id"] == "section:rule")
    assert "hostile" in rule["text"]
    assert "exclusive" in rule["text"]
    assert "continuous" not in rule["text"].lower()


def test_file_checkable_comments_are_reviewed_not_gold():
    payload_mpt = json.loads(MPT_FIXTURE.read_text(encoding="utf-8"))
    payload_prop = json.loads(PROPERTY_FIXTURE.read_text(encoding="utf-8"))
    for student_key, payload, kind in (
        ("student_without_residence", payload_mpt, "mpt"),
        ("student_with_residence", payload_mpt, "mpt"),
        ("student_without_tax_interrupt", payload_prop, "irac"),
        ("student_with_tax_interrupt", payload_prop, "irac"),
    ):
        report = _coverage(student_key, payload, kind=kind)
        statuses = {item["id"]: item["reviewer_status"] for item in report["claims"]}
        assert set(statuses.values()) == {"reviewed"}


def test_mixed_comments_receive_only_one_record_type():
    with_tax = _row("student_with_tax_interrupt")
    application = with_tax["feedback"]["sections"]["application"]["comment"]
    assert "correctly applies" in application.lower()
    assert "stops short" in application.lower()
    raw_application = with_tax["sections"]["application"]
    assert raw_application["record_type"] == "praise"
    summary = with_tax["comments"][0]
    assert summary["slot"] == "summary"
    assert "core elements" in summary["text"].lower()
    assert "failed to address" in summary["text"].lower()
    assert summary["record_type"] == "criticism"
    praise_ids = {item["claim_id"] for item in with_tax["diagnostic_evidence"]["praises"]}
    criticism_ids = {
        item["claim_id"] for item in with_tax["diagnostic_evidence"]["omission_criticisms"]
    }
    assert "section:application" in praise_ids
    assert "section:application" not in criticism_ids
    assert "summary:0" in criticism_ids
    assert "summary:0" not in praise_ids


def test_without_tax_strength_excerpt_is_partial():
    payload = json.loads(PROPERTY_FIXTURE.read_text(encoding="utf-8"))
    student = payload["student_without_tax_interrupt"]
    assert "The use was obvious." in student
    assert "fenced" in student
    assert "garden" in student
    report = _coverage("student_without_tax_interrupt", payload, kind="irac")
    strength = next(item for item in report["claims"] if item["id"] == "strength:0")
    assert not strength.get("finding_kind")
    excerpt = next(
        item
        for item in report["evidence_records"]
        if item["record_type"] == "praise" and "strength:0" in item["claim_ids"]
    )
    assert excerpt["student_excerpt"] == "The use was obvious."
    assert excerpt["strict_quote"] is True
    assert excerpt["finding_kind"] == "partial_excerpt"


def test_g6g_artifact_was_not_overwritten():
    assert G6G_ARTIFACT.is_file()
    payload = json.loads(G6G_ARTIFACT.read_text(encoding="utf-8"))
    assert payload.get("grade_prompt_version") == "2026-09-11-g6g"
    assert payload.get("first_attempt_clean_completions") == "0/4"


def test_offline_report_keeps_product_and_structural_separate():
    from scripts.report_write_g6h_claim_coverage import build_report

    report = build_report()
    assert report["no_model_calls"] is True
    assert report["quality_verdict"] is None
    assert report["tutoring_quality"] is None
    assert report["product_schema_unchanged"] is True
    assert report["grade_prompt_version"] == "2026-09-12-g6h"
    assert report["product_clean_completions"] == "4/4"
    assert report["complete_structural_attachment"] == "0/4"
    assert report["complete_diagnostic_index"] == "4/4"
    assert report["correct_evidence_pairing"] == "demonstrated_failures"
    assert report["diagnostic_accepted"] is False
    without = next(item for item in report["rows"] if item["student_key"] == "student_without_residence")
    assert without["product_clean"] is True
    assert without["structural_attachment_complete"] is False
    application = next(item for item in without["claims"] if item["id"] == "section:application")
    assert application["finding_kind"] == "invented_student_application"
    with_tax = next(item for item in report["rows"] if item["student_key"] == "student_with_tax_interrupt")
    application = next(item for item in with_tax["claims"] if item["id"] == "section:application")
    assert "hostility" not in application["text"].lower()
    improvement = next(item for item in with_tax["claims"] if item["id"] == "improvement:0")
    assert improvement["finding_kind"] == "false_omission"


def test_working_diagnostic_contract_separates_layers_and_acceptance():
    path = WRITE_DIR / "reviews" / "g6h-diagnostic-contract-2026-09-12.md"
    text = path.read_text(encoding="utf-8")
    assert text.startswith("# G6h diagnostic contract (working)")
    assert "Grading quality still unaccepted" in text
    assert "**Diagnostic accepted: no.**" in text
    assert "parse_repaired` is false (unrepaired JSON)" in text
    assert "Quote authenticity" in text
    assert "Attachment target" in text
    assert "Excerpt support" in text
    assert "Complete-answer support" in text
    assert "An absent argument cannot supply a quote of itself" in text
    assert "Must **not** automatically fail a legitimate omission finding" in text
    assert "Must **not** automatically excuse an unsupported omission finding" in text
    assert "Review complete versus diagnostic accepted" in text
    assert "Recording a finding is not accepting the output" in text
    assert "Unsupported required claims prevent acceptance" in text
    assert "Unresolved required judgments prevent acceptance" in text
    assert "Covers product comments, not necessarily every assertion within them" in text
    assert "The use was obvious" in text
    assert "start G6i" in text
