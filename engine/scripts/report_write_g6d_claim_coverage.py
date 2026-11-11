#!/usr/bin/env python3
"""Offline claim-coverage report for saved G6d evidence-arm output.

Does not call Ollama. Does not overwrite first-attempt artifacts. Does not
change Write's public schema. Quote matches are provenance only.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from evals.write_grade import WRITE_DIR
from evals.write_grounding import claim_coverage_report

SNAPSHOT_PATH = WRITE_DIR / "experiments" / "g6d-evidence-arm.snapshot.json"
ARTIFACT_PATH = ROOT / "evals" / "artifacts" / "g6d-evidence-first-attempt.json"
PROTECTED_ARTIFACTS = (
    ARTIFACT_PATH,
    ROOT / "evals" / "artifacts" / "g6d-g6c-grounding-first-attempt.json",
    ROOT / "evals" / "artifacts" / "g6c-dev-first-attempt.json",
    ROOT / "evals" / "artifacts" / "g6-dev-first-attempt.json",
    ROOT / "evals" / "artifacts" / "g5-v3-baseline-first-attempt.json",
)
MPT_FIXTURE = WRITE_DIR / "experiments" / "g6d-grounding" / "mpt_residence.json"
PROPERTY_FIXTURE = WRITE_DIR / "experiments" / "g6d-grounding" / "property_tax_interrupt.json"
JSON_OUT = WRITE_DIR / "reviews" / "g6d-claim-coverage-2026-09-11.json"
MARKDOWN_OUT = WRITE_DIR / "reviews" / "g6d-claim-coverage-2026-09-11.md"
ANNOTATIONS_PATH = WRITE_DIR / "reviews" / "g6d-review-annotations.json"

FIXTURE_BY_STUDENT = {
    "student_without_residence": (MPT_FIXTURE, "mpt"),
    "student_with_residence": (MPT_FIXTURE, "mpt"),
    "student_without_tax_interrupt": (PROPERTY_FIXTURE, "irac"),
    "student_with_tax_interrupt": (PROPERTY_FIXTURE, "irac"),
}


def _load_rows() -> tuple[list[dict], str]:
    snap = json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8"))
    if ARTIFACT_PATH.is_file():
        artifact = json.loads(ARTIFACT_PATH.read_text(encoding="utf-8"))
        for snap_row, art_row in zip(snap["rows"], artifact["rows"], strict=True):
            if snap_row["student_key"] != art_row["student_key"]:
                raise SystemExit("snapshot student_key does not match artifact")
            if snap_row["feedback"] != art_row["feedback"]:
                raise SystemExit("snapshot feedback drifted from artifact")
            if snap_row["diagnostic_evidence"] != art_row["diagnostic_evidence"]:
                raise SystemExit("snapshot diagnostic_evidence drifted from artifact")
    return snap["rows"], snap.get("source_artifact") or "g6d-evidence-arm.snapshot.json"


def _compact_claim(item: dict) -> dict:
    out = {
        "id": item["id"],
        "location": item["location"],
        "covered": item["covered"],
        "text": item["text"],
        "reviewer_status": item.get("reviewer_status") or "unreviewed",
    }
    if item.get("section_key"):
        out["section_key"] = item["section_key"]
    if item.get("score"):
        out["score"] = item["score"]
    if item.get("reviewer_issue_kind"):
        out["reviewer_issue_kind"] = item["reviewer_issue_kind"]
    if item.get("reviewer_requirement_source"):
        out["reviewer_requirement_source"] = item["reviewer_requirement_source"]
    if item.get("reviewer_conflicts_with_acceptable_alternative") is not None:
        out["reviewer_conflicts_with_acceptable_alternative"] = item[
            "reviewer_conflicts_with_acceptable_alternative"
        ]
    if item.get("reviewer_note"):
        out["reviewer_note"] = item["reviewer_note"]
    if item.get("finding_kind"):
        out["finding_kind"] = item["finding_kind"]
    return out


def _compact_evidence(item: dict) -> dict:
    keep_falsey = {
        "record_type",
        "claim_ids",
        "strict_quote",
        "typography_normalized_quote",
        "entailment",
        "reviewer_status",
    }
    keys = (
        "record_type",
        "claim_ids",
        "claim",
        "required_reasoning",
        "kind",
        "grader_kind",
        "grader_requirement_source",
        "grader_absent_reasoning",
        "absent_reasoning",
        "context_excerpt",
        "student_excerpt",
        "strict_quote",
        "typography_normalized_quote",
        "entailment",
        "reviewer_status",
        "reviewer_issue_kind",
        "reviewer_requirement_source",
        "reviewer_conflicts_with_acceptable_alternative",
        "reviewer_note",
        "finding_kind",
    )
    out = {}
    for key in keys:
        if key not in item:
            continue
        if key in keep_falsey or item[key] not in ("", [], None, False):
            out[key] = item[key]
    return out


def build_report() -> dict:
    rows, source = _load_rows()
    payload_cache: dict[Path, dict] = {}
    annotations = []
    if ANNOTATIONS_PATH.is_file():
        annotations = json.loads(ANNOTATIONS_PATH.read_text(encoding="utf-8")).get(
            "annotations"
        ) or []
    out_rows = []
    for row in rows:
        student_key = row["student_key"]
        fixture_path, kind = FIXTURE_BY_STUDENT[student_key]
        payload = payload_cache.setdefault(
            fixture_path, json.loads(fixture_path.read_text(encoding="utf-8"))
        )
        coverage = claim_coverage_report(
            feedback=row["feedback"],
            evidence=row.get("diagnostic_evidence") or {},
            student=payload[student_key],
            kind=kind,
            student_key=student_key,
            review_annotations=annotations,
        )
        praises = [item for item in coverage["evidence_records"] if item["record_type"] == "praise"]
        out_rows.append(
            {
                "student_key": student_key,
                "kind": kind,
                "letter": row.get("letter") or row["feedback"].get("letter"),
                "claim_count": len(coverage["claims"]),
                "uncovered_count": len(coverage["uncovered_claims"]),
                "unattached_evidence_count": len(coverage["unattached_evidence"]),
                "strict_quote_true": sum(1 for item in praises if item.get("strict_quote")),
                "typography_normalized_quote_true": sum(
                    1 for item in praises if item.get("typography_normalized_quote")
                ),
                "claims": [_compact_claim(item) for item in coverage["claims"]],
                "evidence_records": [_compact_evidence(item) for item in coverage["evidence_records"]],
                "uncovered_claims": [_compact_claim(item) for item in coverage["uncovered_claims"]],
                "findings": coverage["findings"],
                "quality_verdict": coverage["quality_verdict"],
                "entailment": coverage["entailment"],
            }
        )
    return {
        "experiment": "g6d-claim-coverage",
        "reported_at": datetime.now(timezone.utc).isoformat(),
        "source_snapshot": str(SNAPSHOT_PATH.relative_to(ROOT)),
        "source_artifact": source,
        "grade_prompt_version": "2026-09-10-g6d",
        "engine_default_unchanged": "2026-09-10-g5",
        "product_schema_unchanged": True,
        "no_model_calls": True,
        "quality_verdict": None,
        "entailment": None,
        "note": (
            "Diagnostic only. Coverage means linked, not supported. Linking is "
            "explicit claim_id or exact product text. Grader-alleged kind is "
            "copied from the model. Reviewer assessment is recorded explicitly "
            "or left unreviewed. Strict quote matching is unchanged; "
            "typography-normalized matching is reported separately and does not "
            "prove entailment."
        ),
        "rows": out_rows,
    }


def _md_list(items: list[dict], *, empty: str = "None.") -> list[str]:
    if not items:
        return [f"- {empty}"]
    lines = []
    for item in items:
        label = item.get("claim_id") or item.get("id") or ""
        location = item.get("location") or ""
        text = item.get("text") or ""
        extra = (
            item.get("kind")
            or item.get("finding_kind")
            or item.get("reviewer_status")
            or ""
        )
        prefix = f"`{label}` ({location})"
        if extra:
            prefix = f"{prefix} [{extra}]"
        lines.append(f"- {prefix}: {text}")
    return lines


def render_markdown(report: dict) -> str:
    lines = [
        "# G6d claim-coverage report",
        "",
        "Offline diagnostic on saved G6d evidence-arm output. No model calls.",
        "G6d stays unpromoted. Write's public schema is unchanged. Coverage means",
        "linked, not supported. Reviewer assessment is recorded or unreviewed.",
        "",
        f"Source: `{report['source_artifact']}`. Prompt `2026-09-10-g6d`.",
        "Engine default remains `2026-09-10-g5`.",
        "",
    ]
    for row in report["rows"]:
        lines.append(f"## `{row['student_key']}` — letter {row['letter']}")
        lines.append("")
        lines.append(
            f"{row['uncovered_count']} uncovered of {row['claim_count']} product claims. "
            f"{row['unattached_evidence_count']} evidence records unattached. "
            f"Praise strict quotes {row['strict_quote_true']}; "
            f"typography-normalized {row['typography_normalized_quote_true']}."
        )
        lines.append("")
        lines.append("Uncovered claims:")
        lines.extend(_md_list(row["uncovered_claims"]))
        lines.append("")
        lines.append("Findings:")
        lines.extend(_md_list(row["findings"]))
        lines.append("")
        criticisms = [
            item
            for item in row["claims"]
            if item["location"] == "improvement"
        ]
        if criticisms:
            lines.append("Improvements (reviewer assessment):")
            for item in criticisms:
                lines.append(
                    f"- `{item['id']}` {item.get('reviewer_status') or 'unreviewed'}"
                    f"{' ' + item['reviewer_issue_kind'] if item.get('reviewer_issue_kind') else ''}"
                    f"{' conflict' if item.get('reviewer_conflicts_with_acceptable_alternative') else ''}:"
                    f" {item['text']}"
                )
            lines.append("")
        evidence = row["evidence_records"]
        if evidence:
            lines.append("Evidence records:")
            for item in evidence:
                linked = ",".join(item.get("claim_ids") or []) or "unattached"
                if item["record_type"] == "praise":
                    lines.append(
                        f"- praise → `{linked}` strict={item.get('strict_quote')} "
                        f"typography={item.get('typography_normalized_quote')} "
                        f"entailment={item.get('entailment')}"
                    )
                else:
                    lines.append(
                        f"- criticism → `{linked}` grader={item.get('grader_kind') or item.get('kind')} "
                        f"absent={(item.get('grader_absent_reasoning') or item.get('absent_reasoning'))!r} "
                        f"context={(item.get('context_excerpt') or item.get('student_excerpt'))!r} "
                        f"reviewer={item.get('reviewer_status')} "
                        f"note={item.get('reviewer_note')!r} "
                        f"strict={item.get('strict_quote')} "
                        f"typography={item.get('typography_normalized_quote')}"
                    )
            lines.append("")
    lines.extend(
        [
            "Remaining semantic judgments (whether a true quote supports the claim,",
            "whether optional teaching should appear, letter quality) are left for",
            "review. This report is not a quality pass.",
            "",
        ]
    )
    return "\n".join(lines) + "\n"


def main() -> int:
    for path in PROTECTED_ARTIFACTS:
        if path.is_file() and path.resolve() in {JSON_OUT.resolve(), MARKDOWN_OUT.resolve()}:
            raise SystemExit(f"refusing to overwrite protected artifact {path}")
    report = build_report()
    JSON_OUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    MARKDOWN_OUT.write_text(render_markdown(report), encoding="utf-8")
    print(f"wrote {JSON_OUT.relative_to(ROOT)}")
    print(f"wrote {MARKDOWN_OUT.relative_to(ROOT)}")
    for row in report["rows"]:
        print(
            f"{row['student_key']}: uncovered={row['uncovered_count']} "
            f"findings={len(row['findings'])} quality_verdict={row['quality_verdict']}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
