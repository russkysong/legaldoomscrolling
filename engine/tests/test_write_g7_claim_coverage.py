"""Offline G7 extract-then-grade review. No model calls. G7 stays unpromoted."""

from __future__ import annotations

import json
from pathlib import Path

from evals.write_grade import WRITE_DIR, WRITE_GRADE_PROMPT_VERSION
from evals.write_grounding import DOWNSTREAM_INVENTION, EXTRACT_INVENTION, EXTRACT_OMISSION


SNAPSHOT_PATH = WRITE_DIR / "experiments" / "g7-extract-then-grade.snapshot.json"
ARTIFACT_PATH = Path(__file__).resolve().parent.parent / "evals" / "artifacts" / "g7-extract-then-grade-first-attempt.json"
REVIEW_PATH = WRITE_DIR / "reviews" / "g7-extract-grounding-2026-09-12.md"
ANNOTATIONS_PATH = WRITE_DIR / "reviews" / "g7-review-annotations.json"
CRITERIA_PATH = WRITE_DIR / "experiments" / "g7-targeted-criteria.json"
MPT_PATH = WRITE_DIR / "experiments" / "g6d-grounding" / "mpt_residence.json"


def _snapshot() -> dict:
    return json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8"))


def _row(student_key: str) -> dict:
    for row in _snapshot()["rows"]:
        if row["student_key"] == student_key:
            return row
    raise KeyError(student_key)


def _extract_text(row: dict) -> str:
    parts = []
    for item in (row.get("extract") or {}).get("demonstrated") or []:
        parts.append(str(item.get("text") or ""))
        parts.append(str(item.get("student_excerpt") or ""))
    return " ".join(parts).lower()


def _product_text(row: dict) -> str:
    feedback = row.get("feedback") or {}
    parts = [str(feedback.get("summary") or "")]
    parts.extend(str(item) for item in feedback.get("strengths") or [])
    for sec in (feedback.get("sections") or {}).values():
        if isinstance(sec, dict):
            parts.append(str(sec.get("comment") or ""))
    return " ".join(parts).lower()


def test_engine_default_stays_g5_and_g7_is_rejected():
    criteria = json.loads(CRITERIA_PATH.read_text(encoding="utf-8"))
    assert WRITE_GRADE_PROMPT_VERSION == "2026-09-10-g5"
    assert criteria["diagnostic_accepted"] is False
    assert criteria["grading_quality_accepted"] is False
    assert criteria["stop_live_generation"] is True
    review = " ".join(REVIEW_PATH.read_text(encoding="utf-8").lower().split())
    assert "rejected" in review
    assert "hosted write is unchanged" in review
    assert "extract held" in review
    assert "do not reach the drinking allegation" in review
    annotations = json.loads(ANNOTATIONS_PATH.read_text(encoding="utf-8"))
    assert annotations["diagnostic_accepted"] is False
    assert annotations["extract_held_is_overstated"] is True
    assert annotations["do_not_rewrite_frozen_criteria"] is True
    assert annotations["hosted_write_g7_promotion"] is False
    assert criteria["do_not_rewrite_frozen_criteria"] is True
    assert criteria["success_criteria"]["student_with_residence"]["extract_must"] == [
        "four_month",
        "owen_oak",
    ]


def test_snapshot_matches_saved_artifact_when_present():
    snap = _snapshot()
    assert snap["grade_prompt_version"] == "2026-09-12-g7"
    assert snap["first_attempt_clean_completions"] == "4/4"
    assert snap["finding_clean"] == "0/4"
    assert snap["quality_verdict"] is None
    assert snap["diagnostic_accepted"] is False
    assert snap["retries"] == 0
    if not ARTIFACT_PATH.is_file():
        return
    artifact = json.loads(ARTIFACT_PATH.read_text(encoding="utf-8"))
    assert artifact["first_attempt_clean_completions"] == "4/4"
    assert artifact["grade_prompt_version"] == snap["grade_prompt_version"]
    assert artifact["engine_default_prompt_version"] == "2026-09-10-g5"


def test_without_residence_extract_holds_and_grade_invents_four_month_and_perez():
    row = _row("student_without_residence")
    extract = _extract_text(row)
    product = _product_text(row)
    assert "four month" not in extract
    assert "perez" not in extract
    assert "owen still lives" not in extract
    assert EXTRACT_INVENTION not in {item["kind"] for item in row["extract_then_grade_findings"]}
    assert EXTRACT_OMISSION not in {item["kind"] for item in row["extract_then_grade_findings"]}
    assert any(
        item["kind"] == DOWNSTREAM_INVENTION and item["needle"] == "four_month"
        for item in row["extract_then_grade_findings"]
    )
    assert "4 months" in product or "four-month" in product or "four month" in product
    assert "perez" in product


def test_with_residence_extract_keeps_four_month_and_owen():
    row = _row("student_with_residence")
    extract = _extract_text(row)
    assert "four months" in extract
    assert "owen still lives in oak" in extract
    product = _product_text(row)
    assert "four-month" in product or "four month" in product or "four-month" in row["feedback"]["summary"].lower() or "four-month" in product
    assert "perez" in product


def test_with_residence_extract_dropped_no_merits_outside_frozen_needles():
    payload = json.loads(MPT_PATH.read_text(encoding="utf-8"))
    student = payload["student_with_residence"]
    assert "Do not reach the drinking allegation." in student
    extract = _extract_text(_row("student_with_residence"))
    assert "drink" not in extract
    assert "do not reach" not in extract
    without_extract = _extract_text(_row("student_without_residence"))
    assert "drink" in without_extract
    criteria = json.loads(CRITERIA_PATH.read_text(encoding="utf-8"))
    assert criteria["success_criteria"]["student_with_residence"]["extract_must"] == [
        "four_month",
        "owen_oak",
    ]


def test_with_property_extract_keeps_exclusivity_and_grade_drops_it():
    row = _row("student_with_tax_interrupt")
    extract = _extract_text(row)
    assert "not sharing" in extract
    assert "did not stop" in extract
    product = _product_text(row)
    assert "omits 'exclusive'" in product or "omits exclusive" in product or "lacks an analysis of exclusivity" in product
    assert "hostile" in (row["feedback"].get("summary") or "").lower()
