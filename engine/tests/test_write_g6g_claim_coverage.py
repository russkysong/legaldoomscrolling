"""Offline G6g claim-coverage diagnostic. No model calls. Product schema unchanged."""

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
    claim_coverage_report,
    diagnostic_claim_id_issues,
    diagnostic_index_is_complete,
)


SNAPSHOT_PATH = WRITE_DIR / "experiments" / "g6g-unified-comments.snapshot.json"
ARTIFACT_PATH = Path(__file__).resolve().parent.parent / "evals" / "artifacts" / "g6g-unified-comments-first-attempt.json"
G6F_ARTIFACT = Path(__file__).resolve().parent.parent / "evals" / "artifacts" / "g6f-claim-ids-first-attempt.json"
MPT_FIXTURE = WRITE_DIR / "experiments" / "g6d-grounding" / "mpt_residence.json"
PROPERTY_FIXTURE = WRITE_DIR / "experiments" / "g6d-grounding" / "property_tax_interrupt.json"
ANNOTATIONS_PATH = WRITE_DIR / "reviews" / "g6g-review-annotations.json"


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


def test_snapshot_matches_saved_artifact_when_present():
    snap = _snapshot()
    assert snap["source_artifact"] == "g6g-unified-comments-first-attempt.json"
    assert snap["grade_prompt_version"] == "2026-09-11-g6g"
    assert snap["first_attempt_clean_completions"] == "0/4"
    assert snap["complete_structural_attachment"] == "0/4"
    assert snap["quality_verdict"] is None
    if not ARTIFACT_PATH.is_file():
        return
    artifact = json.loads(ARTIFACT_PATH.read_text(encoding="utf-8"))
    assert artifact["ok"] is False
    assert artifact["first_attempt_clean_completions"] == "0/4"
    assert artifact["complete_structural_attachment"] == "0/4"
    assert artifact["grade_prompt_version"] == "2026-09-11-g6g"
    assert artifact["engine_default_prompt_version"] == "2026-09-10-g5"
    assert artifact["quality_verdict"] is None
    assert artifact["model_identity"]["digest"] == "996cd2fac2d6"
    for snap_row, art_row in zip(snap["rows"], artifact["rows"], strict=True):
        assert snap_row["student_key"] == art_row["student_key"]
        assert snap_row["feedback"] == art_row["feedback"]
        assert snap_row["diagnostic_evidence"] == art_row["diagnostic_evidence"]
        assert art_row["ok"] is False
        assert art_row["meta"]["done_reason"] == "stop"
        assert art_row["meta"]["parse_ok"] is True
        assert art_row["meta"]["clean_completion"] is False
        raw = json.loads(art_row["raw_response"])
        assert set(raw) == {"letter", "comments"}
        assert all(item.get("slot") != "section" for item in raw["comments"])


def test_all_four_rows_miss_sections_and_fail_product_not_index():
    for row in _snapshot()["rows"]:
        kind = _kind(row["student_key"])
        assert row["structural_attachment_complete"] is False
        assert row["feedback"]["sections"] == {}
        assert any(item.startswith("missing section") for item in row["diagnostic_issues"])
        assert all(item.get("slot") != "section" for item in row["comments"])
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
        ) is False


def test_without_residence_does_not_invent_four_months_and_skips_the_gap():
    payload = json.loads(MPT_FIXTURE.read_text(encoding="utf-8"))
    row = _row("student_without_residence")
    blob = json.dumps(row["feedback"])
    assert "four months" not in blob.lower()
    assert "owen" not in blob.lower()
    assert "perez" not in blob.lower()
    report = _coverage("student_without_residence", payload)
    summary = next(item for item in report["claims"] if item["id"] == "summary:0")
    assert "exclusive" in summary["text"].lower()
    assert summary["reviewer_status"] == "reviewed"
    assert not summary.get("finding_kind")
    improvement = next(item for item in report["claims"] if item["id"] == "improvement:0")
    assert improvement["text"] == "None identified."
    assert improvement["finding_kind"] == "empty_improvement_not_a_gap"
    assert "absence requires a deduction" in improvement["reviewer_note"]
    assert "acceptable alternative" in improvement["reviewer_note"].lower()


def test_with_residence_four_month_excerpt_is_local_and_perez_is_absent():
    payload = json.loads(MPT_FIXTURE.read_text(encoding="utf-8"))
    row = _row("student_with_residence")
    blob = json.dumps(row["feedback"])
    assert "Perez" not in blob
    four_month = "Noah has lived in Linden only four months, so Linden is not his home state."
    praise = next(
        item
        for item in row["diagnostic_evidence"]["praises"]
        if item["student_excerpt"] == four_month
    )
    assert praise["claim_id"] == "strength:1"
    exclusive = next(
        item
        for item in row["diagnostic_evidence"]["praises"]
        if "modification statute is exclusive" in item["student_excerpt"]
    )
    assert exclusive["claim_id"] == "strength:0"
    report = _coverage("student_with_residence", payload)
    strength0 = next(item for item in report["claims"] if item["id"] == "strength:0")
    strength1 = next(item for item in report["claims"] if item["id"] == "strength:1")
    assert "exclusive" in strength0["text"]
    assert "four-month" in strength1["text"]
    assert not strength0.get("finding_kind")
    assert not strength1.get("finding_kind")
    improvement = next(item for item in report["claims"] if item["id"] == "improvement:0")
    assert improvement["finding_kind"] == "citation_formatting_not_required"


def test_without_tax_criticism_is_not_invented_file_material():
    payload = json.loads(PROPERTY_FIXTURE.read_text(encoding="utf-8"))
    assert "paid the parcel taxes" in payload["facts"]
    report = _coverage("student_without_tax_interrupt", payload, kind="irac")
    improvement = next(item for item in report["claims"] if item["id"] == "improvement:0")
    assert improvement["reviewer_status"] == "reviewed"
    assert improvement.get("finding_kind") != "invented_file_material"
    assert "taxes exist in the file" in improvement["reviewer_note"].lower()
    assert "not praise attributing tax analysis" in improvement["reviewer_note"].lower()


def test_g6g_annotations_remain_not_human_gold_after_astra_review():
    payload = json.loads(ANNOTATIONS_PATH.read_text(encoding="utf-8"))
    assert payload["not_human_gold"] is True
    assert payload["astra_ai_review"]["not_human_gold"] is True


def test_with_tax_hostility_sits_on_strength_with_exclusivity_excerpt():
    payload = json.loads(PROPERTY_FIXTURE.read_text(encoding="utf-8"))
    row = _row("student_with_tax_interrupt")
    praise = next(
        item
        for item in row["diagnostic_evidence"]["praises"]
        if "not sharing" in item["student_excerpt"]
    )
    assert praise["claim_id"] == "strength:0"
    report = _coverage("student_with_tax_interrupt", payload, kind="irac")
    strength0 = next(item for item in report["claims"] if item["id"] == "strength:0")
    assert "hostility" in strength0["text"]
    assert "exclusivity" in strength0["text"]
    assert strength0["finding_kind"] == "unsupported_demonstrated_reasoning"
    rule = next(item for item in report["claims"] if item["id"] == "improvement:0")
    assert "Rule" in rule["text"]
    assert rule["reviewer_status"] == "reviewed"
    assert not rule.get("finding_kind")


def test_g6f_artifact_was_not_overwritten():
    assert G6F_ARTIFACT.is_file()
    payload = json.loads(G6F_ARTIFACT.read_text(encoding="utf-8"))
    assert payload.get("grade_prompt_version") == "2026-09-11-g6f"
    assert payload.get("first_attempt_clean_completions") == "4/4"


def test_offline_report_keeps_thin_index_separate_from_structural_gate():
    from scripts.report_write_g6g_claim_coverage import build_report

    report = build_report()
    assert report["no_model_calls"] is True
    assert report["quality_verdict"] is None
    assert report["tutoring_quality"] is None
    assert report["product_schema_unchanged"] is True
    assert report["grade_prompt_version"] == "2026-09-11-g6g"
    assert report["product_clean_completions"] == "0/4"
    assert report["complete_structural_attachment"] == "0/4"
    assert report["complete_diagnostic_index"] == "4/4"
    assert report["diagnostic_accepted"] is False
    without = next(item for item in report["rows"] if item["student_key"] == "student_without_residence")
    assert without["product_clean"] is False
    assert without["structural_attachment_complete"] is False
    assert without["complete_diagnostic_index"] is True
    assert without["claim_id_issue_count"] == 0
    with_tax = next(item for item in report["rows"] if item["student_key"] == "student_with_tax_interrupt")
    strength0 = next(item for item in with_tax["claims"] if item["id"] == "strength:0")
    assert "hostility" in strength0["text"]
    assert strength0["finding_kind"] == "unsupported_demonstrated_reasoning"
