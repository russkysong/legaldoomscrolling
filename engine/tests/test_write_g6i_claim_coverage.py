"""Offline G6i claim-coverage diagnostic. No model calls. Product schema unchanged."""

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
    diagnostic_claim_id_issues,
    diagnostic_index_is_complete,
    quote_authenticity_findings,
)


SNAPSHOT_PATH = WRITE_DIR / "experiments" / "g6i-source-separation.snapshot.json"
ARTIFACT_PATH = Path(__file__).resolve().parent.parent / "evals" / "artifacts" / "g6i-source-separation-first-attempt.json"
G6H_ARTIFACT = Path(__file__).resolve().parent.parent / "evals" / "artifacts" / "g6h-required-sections-first-attempt.json"
MPT_FIXTURE = WRITE_DIR / "experiments" / "g6d-grounding" / "mpt_residence.json"
PROPERTY_FIXTURE = WRITE_DIR / "experiments" / "g6d-grounding" / "property_tax_interrupt.json"
ANNOTATIONS_PATH = WRITE_DIR / "reviews" / "g6i-review-annotations.json"


def _snapshot() -> dict:
    return json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8"))


def _row(student_key: str) -> dict:
    for row in _snapshot()["rows"]:
        if row["student_key"] == student_key:
            return row
    raise KeyError(student_key)


def _kind(student_key: str) -> str:
    return "mpt" if "residence" in student_key else "irac"


def test_engine_default_stays_g5_and_product_schema_has_no_claim_id():
    assert WRITE_GRADE_PROMPT_VERSION == "2026-09-10-g5"
    for kind in ("irac", "mpt"):
        product = write_feedback_json_schema(kind)
        assert "claim_id" not in product["properties"]
        assert "comments" not in product["properties"]
        assert "diagnostic_evidence" not in product["properties"]


def test_g6i_annotations_remain_not_human_gold():
    payload = json.loads(ANNOTATIONS_PATH.read_text(encoding="utf-8"))
    assert payload["not_human_gold"] is True
    assert payload["diagnostic_accepted"] is False
    assert payload["quote_authenticity_is_not_entailment"] is True
    assert payload["quote_authenticity_covers_labeled_praise_only"] is True


def test_snapshot_matches_saved_artifact_when_present():
    snap = _snapshot()
    assert snap["source_artifact"] == "g6i-source-separation-first-attempt.json"
    assert snap["grade_prompt_version"] == "2026-09-12-g6i"
    assert snap["first_attempt_clean_completions"] == "4/4"
    assert snap["complete_structural_attachment"] == "0/4"
    assert snap["quote_authenticity_clean"] == "2/4"
    assert snap["quality_verdict"] is None
    assert snap["diagnostic_accepted"] is False
    if not ARTIFACT_PATH.is_file():
        return
    artifact = json.loads(ARTIFACT_PATH.read_text(encoding="utf-8"))
    assert artifact["ok"] is True
    assert artifact["first_attempt_clean_completions"] == "4/4"
    assert artifact["complete_structural_attachment"] == "0/4"
    assert artifact["quote_authenticity_clean"] == "2/4"
    assert artifact["grade_prompt_version"] == "2026-09-12-g6i"
    assert artifact["engine_default_prompt_version"] == "2026-09-10-g5"
    assert artifact["retries"] == 0
    assert artifact["quality_verdict"] is None
    assert artifact["diagnostic_accepted"] is False
    assert artifact["model_identity"]["digest"] == "996cd2fac2d6"
    for snap_row, art_row in zip(snap["rows"], artifact["rows"], strict=True):
        assert snap_row["student_key"] == art_row["student_key"]
        assert snap_row["feedback"] == art_row["feedback"]
        assert snap_row["diagnostic_evidence"] == art_row["diagnostic_evidence"]
        assert snap_row["quote_authenticity_findings"] == art_row["quote_authenticity_findings"]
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


def test_quote_authenticity_is_separate_from_structural_and_semantics():
    without = _row("student_without_residence")
    with_mpt = _row("student_with_residence")
    without_prop = _row("student_without_tax_interrupt")
    with_prop = _row("student_with_tax_interrupt")
    assert without["quote_authenticity_findings"]
    assert with_mpt["quote_authenticity_findings"]
    assert without_prop["quote_authenticity_findings"] == []
    assert with_prop["quote_authenticity_findings"] == []
    for row in (without, with_mpt, without_prop, with_prop):
        assert row["structural_attachment_complete"] is False
    payload = json.loads(MPT_FIXTURE.read_text(encoding="utf-8"))
    student = payload["student_without_residence"]
    recomputed = quote_authenticity_findings(
        evidence=without["diagnostic_evidence"],
        student=student,
    )
    assert recomputed == without["quote_authenticity_findings"]
    application = next(
        item
        for item in without["diagnostic_evidence"]["praises"]
        if item["claim_id"] == "section:application"
    )
    excerpt = application["student_excerpt"]
    assert excerpt in student
    assert "4 months" in without["feedback"]["sections"]["application"]["comment"]
    assert "four months" not in student.lower()
    assert "Owen still lives in Oak" not in student


def test_with_residence_preserves_home_state_credit_despite_empty_excerpts():
    row = _row("student_with_residence")
    strength = row["feedback"]["strengths"][0]
    application = row["feedback"]["sections"]["application"]["comment"]
    assert "four-month" in strength
    assert "Owen" in strength
    assert "4 months" in application or "four-month" in application
    assert "Owen" in application
    assert "Perez" not in json.dumps(row["feedback"])
    assert all(item["status"] == "empty_excerpt" for item in row["quote_authenticity_findings"])


def test_with_tax_preserves_exclusivity_and_does_not_score_continuous_missing():
    row = _row("student_with_tax_interrupt")
    strength = row["feedback"]["strengths"][0]
    application = row["feedback"]["sections"]["application"]["comment"]
    improvement = row["feedback"]["improvements"][0]
    excerpt = next(
        item["student_excerpt"]
        for item in row["diagnostic_evidence"]["praises"]
        if item["claim_id"] == "strength:0"
    )
    assert "exclusivity" in strength
    assert "continuity" in strength
    assert "not sharing" in excerpt
    assert "did not stop" in excerpt
    assert "exclusivity" in application
    assert "hostility" not in strength.lower()
    assert "hostile" in improvement.lower()
    assert "continuous" not in improvement.lower()
    assert row["sections"]["application"]["record_type"] == "criticism"
    assert "5 or 10 years" in application
    assert "section:application" not in {
        item["claim_id"] for item in row["diagnostic_evidence"]["praises"]
    }


def test_without_tax_improvement_elevates_taxes_to_required_rule():
    row = _row("student_without_tax_interrupt")
    improvement = row["feedback"]["improvements"][0]
    assert "essential components of the rule" in improvement
    assert "taxes" in improvement.lower()
    assert row["quote_authenticity_findings"] == []
    application = row["sections"]["application"]
    assert application["record_type"] == "criticism"
    assert "openness" in application["comment"]


def test_g6h_artifact_was_not_overwritten():
    assert G6H_ARTIFACT.is_file()
    payload = json.loads(G6H_ARTIFACT.read_text(encoding="utf-8"))
    assert payload.get("grade_prompt_version") == "2026-09-12-g6h"
    assert payload.get("first_attempt_clean_completions") == "4/4"


def test_offline_report_keeps_layers_separate_and_rejects_acceptance():
    from scripts.report_write_g6i_claim_coverage import build_report

    report = build_report()
    assert report["no_model_calls"] is True
    assert report["quality_verdict"] is None
    assert report["tutoring_quality"] is None
    assert report["product_schema_unchanged"] is True
    assert report["grade_prompt_version"] == "2026-09-12-g6i"
    assert report["product_clean_completions"] == "4/4"
    assert report["complete_structural_attachment"] == "0/4"
    assert report["quote_authenticity_clean"] == "2/4"
    assert report["complete_diagnostic_index"] == "4/4"
    assert report["correct_evidence_pairing"] == "demonstrated_failures"
    assert report["diagnostic_accepted"] is False
    without = next(item for item in report["rows"] if item["student_key"] == "student_without_residence")
    assert without["product_clean"] is True
    assert without["structural_attachment_complete"] is False
    assert without["quote_authenticity_clean"] is False
    application = next(item for item in without["claims"] if item["id"] == "section:application")
    assert application["finding_kind"] == "invented_student_application"
    pairing = next(
        item
        for item in without["evidence_records"]
        if item["record_type"] == "praise" and "section:application" in item["claim_ids"]
    )
    assert pairing["finding_kind"] == "evidence_pairing_mismatch"
    assert pairing["strict_quote"] is True
    with_mpt = next(item for item in report["rows"] if item["student_key"] == "student_with_residence")
    strength = next(item for item in with_mpt["claims"] if item["id"] == "strength:0")
    assert "four-month" in strength["text"]
    assert not strength.get("finding_kind")
    with_tax = next(item for item in report["rows"] if item["student_key"] == "student_with_tax_interrupt")
    assert with_tax["quote_authenticity_clean"] is True
    application = next(item for item in with_tax["claims"] if item["id"] == "section:application")
    assert "exclusivity" in application["text"]
    assert application["finding_kind"] == "unsupported_hypothetical_period"
    assert "5 or 10 years" in application["text"]
    improvement = next(item for item in with_tax["claims"] if item["id"] == "improvement:0")
    assert improvement.get("finding_kind") != "false_omission"
    without_prop = next(
        item for item in report["rows"] if item["student_key"] == "student_without_tax_interrupt"
    )
    tax_rule = next(item for item in without_prop["claims"] if item["id"] == "improvement:0")
    assert tax_rule["finding_kind"] == "file_evidence_as_required_rule"
    assert "labeled praise" in report["note"]
