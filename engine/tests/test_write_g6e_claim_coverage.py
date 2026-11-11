"""Offline G6e claim-coverage diagnostic. No model calls. Product schema unchanged."""

from __future__ import annotations

import json
from pathlib import Path

from evals.write_grade import WRITE_DIR, WRITE_GRADE_PROMPT_VERSION, write_feedback_json_schema
from evals.write_grounding import (
    ISSUE_OPTIONAL,
    claim_coverage_report,
    excerpt_is_exact_student_quote,
    excerpt_is_typography_normalized_quote,
    product_claims,
)


SNAPSHOT_PATH = WRITE_DIR / "experiments" / "g6e-claim-ids.snapshot.json"
ARTIFACT_PATH = Path(__file__).resolve().parent.parent / "evals" / "artifacts" / "g6e-claim-ids-first-attempt.json"
MPT_FIXTURE = WRITE_DIR / "experiments" / "g6d-grounding" / "mpt_residence.json"
PROPERTY_FIXTURE = WRITE_DIR / "experiments" / "g6d-grounding" / "property_tax_interrupt.json"
ANNOTATIONS_PATH = WRITE_DIR / "reviews" / "g6e-review-annotations.json"
PROTECTED_ARTIFACTS = (
    Path(__file__).resolve().parent.parent / "evals" / "artifacts" / "g6d-evidence-first-attempt.json",
    Path(__file__).resolve().parent.parent / "evals" / "artifacts" / "g6d-g6c-grounding-first-attempt.json",
)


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


def _annotations() -> list:
    return json.loads(ANNOTATIONS_PATH.read_text(encoding="utf-8")).get("annotations") or []


def _report(row, payload, student_key, *, annotations=None, kind="mpt"):
    return claim_coverage_report(
        feedback=row["feedback"],
        evidence=row["diagnostic_evidence"],
        student=payload[student_key],
        kind=kind,
        student_key=student_key,
        review_annotations=annotations if annotations is not None else _annotations(),
    )


def test_engine_default_stays_g5_and_product_schema_has_no_claim_id():
    assert WRITE_GRADE_PROMPT_VERSION == "2026-09-10-g5"
    for kind in ("irac", "mpt"):
        product = write_feedback_json_schema(kind)
        assert "claim_id" not in product["properties"]
        assert "claims" not in product["properties"]
        assert "diagnostic_evidence" not in product["properties"]


def test_snapshot_matches_saved_artifact_when_present():
    snap = _snapshot()
    assert snap["source_artifact"] == "g6e-claim-ids-first-attempt.json"
    assert snap["grade_prompt_version"] == "2026-09-11-g6e"
    if not ARTIFACT_PATH.is_file():
        return
    artifact = json.loads(ARTIFACT_PATH.read_text(encoding="utf-8"))
    assert artifact["ok"] is True
    assert artifact["first_attempt_clean_completions"] == "4/4"
    assert artifact["grade_prompt_version"] == "2026-09-11-g6e"
    assert artifact["engine_default_prompt_version"] == "2026-09-10-g5"
    assert artifact["quality_verdict"] is None
    for snap_row, art_row in zip(snap["rows"], artifact["rows"], strict=True):
        assert snap_row["student_key"] == art_row["student_key"]
        assert snap_row["feedback"] == art_row["feedback"]
        assert snap_row["diagnostic_evidence"] == art_row["diagnostic_evidence"]
        assert art_row["ok"] is True
        assert art_row["meta"]["done_reason"] == "stop"
        assert art_row["meta"]["clean_completion"] is True


def test_empty_claims_index_leaves_every_product_comment_unaccounted():
    payload = _mpt_payload()
    row = _row("student_without_residence")
    report = _report(row, payload, "student_without_residence", annotations=[])
    assert row["diagnostic_evidence"]["claims"] == []
    product_ids = {item["id"] for item in product_claims(row["feedback"], kind="mpt")}
    unaccounted = {
        item["claim_id"]
        for item in report["findings"]
        if item["kind"] == "unaccounted_product_claim"
    }
    assert product_ids == unaccounted
    assert report["quality_verdict"] is None
    assert report["entailment"] is None


def test_without_mpt_perez_used_authority_stays_uncovered():
    row = _row("student_without_residence")
    payload = _mpt_payload()
    student = payload["student_without_residence"]
    assert "Perez" not in student
    assert "home-state duration" not in row["feedback"]["summary"]
    report = _report(row, payload, "student_without_residence")
    perez = next(item for item in report["claims"] if item["id"] == "strength:3")
    assert perez["covered"] is False
    assert "Perez v. Hale" in perez["text"]
    assert perez["reviewer_status"] == "reviewed"
    assert perez["reviewer_issue_kind"] == "incorrect_reasoning"
    library = next(item for item in report["claims"] if item["id"] == "section:library")
    assert library["reviewer_issue_kind"] == "incorrect_reasoning"


def test_cite_like_improvements_stay_unreviewed():
    row = _row("student_without_residence")
    payload = _mpt_payload()
    report = _report(row, payload, "student_without_residence")
    improvements = [item for item in report["claims"] if item["location"] == "improvement"]
    assert improvements
    assert all(item["reviewer_status"] == "unreviewed" for item in improvements)
    assert all(item.get("reviewer_issue_kind") != ISSUE_OPTIONAL for item in improvements)
    assert not any(
        item.get("kind") == "conflicts_with_acceptable_alternative" for item in report["findings"]
    )


def test_with_mpt_perez_excerpt_is_reference_not_student():
    row = _row("student_with_residence")
    payload = _mpt_payload()
    student = payload["student_with_residence"]
    assert "Perez" not in student
    assert not any("Perez v. Hale" in text for item in row["feedback"]["strengths"] for text in [item])
    report = _report(row, payload, "student_with_residence")
    perez = next(
        item
        for item in report["evidence_records"]
        if "Perez v. Hale rejects using the unilateral move" in (item.get("student_excerpt") or "")
    )
    assert perez["strict_quote"] is False
    assert perez["typography_normalized_quote"] is False
    assert perez["reviewer_status"] == "reviewed"
    assert "reference" in (perez.get("reviewer_note") or "").lower()


def test_with_mpt_four_month_and_owen_excerpts_match_and_stay_unattached():
    row = _row("student_with_residence")
    payload = _mpt_payload()
    student = payload["student_with_residence"]
    report = _report(row, payload, "student_with_residence")
    four = next(
        item
        for item in report["evidence_records"]
        if "four months" in (item.get("student_excerpt") or "")
    )
    owen = next(
        item
        for item in report["evidence_records"]
        if "Owen still lives in Oak" in (item.get("student_excerpt") or "")
    )
    assert four["strict_quote"] is True
    assert owen["strict_quote"] is True
    assert four["claim_ids"] == []
    assert owen["claim_ids"] == []
    assert excerpt_is_exact_student_quote(four["student_excerpt"], student)
    assert excerpt_is_exact_student_quote(owen["student_excerpt"], student)
    assert all(item.get("entailment") is None for item in report["evidence_records"])


def test_property_without_links_one_id_and_uses_wrong_omission_ids():
    row = _row("student_without_tax_interrupt")
    payload = _prop_payload()
    report = _report(row, payload, "student_without_tax_interrupt", annotations=[], kind="irac")
    summary = next(item for item in report["claims"] if item["id"] == "summary:0")
    assert summary["covered"] is True
    assert any(item.get("claim_ids") == ["summary:0"] for item in report["evidence_records"])
    assert any(
        item["record_type"] == "criticism" and item["claim_ids"] == []
        for item in report["evidence_records"]
    )
    conclusion = next(item for item in report["claims"] if item["id"] == "section:conclusion")
    assert conclusion["score"] == "Excellent"
    annotated = _report(row, payload, "student_without_tax_interrupt", kind="irac")
    conclusion = next(item for item in annotated["claims"] if item["id"] == "section:conclusion")
    assert conclusion["reviewer_issue_kind"] == "incorrect_reasoning"
    assert "required qualification" in (conclusion.get("reviewer_note") or "").lower()


def test_with_property_ids_cover_wrong_strengths_and_exclusivity_note_is_recorded():
    row = _row("student_with_tax_interrupt")
    payload = _prop_payload()
    student = payload["student_with_tax_interrupt"]
    report = _report(row, payload, "student_with_tax_interrupt", kind="irac")
    nia = next(
        item
        for item in report["evidence_records"]
        if "did not stop the possession" in (item.get("student_excerpt") or "")
    )
    sharing = next(
        item
        for item in report["evidence_records"]
        if "not sharing the strip" in (item.get("student_excerpt") or "")
    )
    assert nia["claim_ids"] == ["strength:0"]
    assert sharing["claim_ids"] == ["strength:1"]
    assert nia["strict_quote"] is False
    assert nia["typography_normalized_quote"] is True
    assert sharing["strict_quote"] is True
    assert excerpt_is_typography_normalized_quote(nia["student_excerpt"], student)
    strength2 = next(item for item in report["claims"] if item["id"] == "strength:2")
    assert strength2["covered"] is False
    assert "not sharing" in strength2["text"]
    assert strength2["reviewer_status"] == "reviewed"
    assert "Application demonstrates exclusivity" in (strength2.get("reviewer_note") or "")
    improvement = next(item for item in report["claims"] if item["id"] == "improvement:1")
    assert improvement["reviewer_issue_kind"] == "incorrect_reasoning"


def test_g6d_artifacts_were_not_overwritten():
    for path in PROTECTED_ARTIFACTS:
        assert path.is_file()
        payload = json.loads(path.read_text(encoding="utf-8"))
        assert payload.get("grade_prompt_version") != "2026-09-11-g6e"


def test_offline_report_keeps_unaccounted_and_does_not_promote():
    from scripts.report_write_g6e_claim_coverage import build_report

    report = build_report()
    assert report["no_model_calls"] is True
    assert report["quality_verdict"] is None
    assert report["entailment"] is None
    assert report["product_schema_unchanged"] is True
    assert report["grade_prompt_version"] == "2026-09-11-g6e"
    assert report["engine_default_unchanged"] == "2026-09-10-g5"
    without = next(item for item in report["rows"] if item["student_key"] == "student_without_residence")
    assert without["unaccounted_count"] == without["claim_count"]
    assert any(
        item.get("kind") == "uncovered_claim" and "Perez v. Hale" in item["text"]
        for item in without["findings"]
    )
    with_row = next(item for item in report["rows"] if item["student_key"] == "student_with_residence")
    assert with_row["unaccounted_count"] == with_row["claim_count"]
    assert all(item.get("entailment") is None for item in with_row["evidence_records"])
    without_tax = next(
        item for item in report["rows"] if item["student_key"] == "student_without_tax_interrupt"
    )
    conclusion = next(item for item in without_tax["claims"] if item["id"] == "section:conclusion")
    assert conclusion["reviewer_issue_kind"] == "incorrect_reasoning"
