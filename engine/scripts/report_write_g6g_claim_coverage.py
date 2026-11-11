#!/usr/bin/env python3
"""Offline claim-coverage report for saved G6g unified-comment output.

Does not call Ollama. Does not overwrite first-attempt artifacts. Does not
change Write's public schema. Coverage means linked, not supported.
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
from evals.write_grounding import (
    claim_coverage_report,
    diagnostic_claim_id_issues,
    diagnostic_index_is_complete,
)
from scripts.report_write_g6d_claim_coverage import (
    FIXTURE_BY_STUDENT,
    _compact_claim,
    _compact_evidence,
    _md_list,
)

SNAPSHOT_PATH = WRITE_DIR / "experiments" / "g6g-unified-comments.snapshot.json"
ARTIFACT_PATH = ROOT / "evals" / "artifacts" / "g6g-unified-comments-first-attempt.json"
PROTECTED_ARTIFACTS = (
    ARTIFACT_PATH,
    ROOT / "evals" / "artifacts" / "g6f-claim-ids-first-attempt.json",
    ROOT / "evals" / "artifacts" / "g6e-claim-ids-first-attempt.json",
    ROOT / "evals" / "artifacts" / "g6d-evidence-first-attempt.json",
    ROOT / "evals" / "artifacts" / "g6d-g6c-grounding-first-attempt.json",
    ROOT / "evals" / "artifacts" / "g6c-dev-first-attempt.json",
    ROOT / "evals" / "artifacts" / "g6-dev-first-attempt.json",
    ROOT / "evals" / "artifacts" / "g5-v3-baseline-first-attempt.json",
)
JSON_OUT = WRITE_DIR / "reviews" / "g6g-claim-coverage-2026-09-11.json"
MARKDOWN_OUT = WRITE_DIR / "reviews" / "g6g-claim-coverage-2026-09-11.md"
ANNOTATIONS_PATH = WRITE_DIR / "reviews" / "g6g-review-annotations.json"


def _load_rows() -> tuple[list[dict], str]:
    if SNAPSHOT_PATH.is_file():
        snap = json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8"))
        rows = snap["rows"]
        source = snap.get("source_artifact") or "g6g-unified-comments.snapshot.json"
        if ARTIFACT_PATH.is_file():
            artifact = json.loads(ARTIFACT_PATH.read_text(encoding="utf-8"))
            for snap_row, art_row in zip(rows, artifact["rows"], strict=True):
                if snap_row["student_key"] != art_row["student_key"]:
                    raise SystemExit("snapshot student_key does not match artifact")
                if snap_row["feedback"] != art_row["feedback"]:
                    raise SystemExit("snapshot feedback drifted from artifact")
                if snap_row["diagnostic_evidence"] != art_row["diagnostic_evidence"]:
                    raise SystemExit("snapshot diagnostic_evidence drifted from artifact")
        return rows, source
    if not ARTIFACT_PATH.is_file():
        raise SystemExit("missing G6g artifact and snapshot")
    artifact = json.loads(ARTIFACT_PATH.read_text(encoding="utf-8"))
    return artifact["rows"], "g6g-unified-comments-first-attempt.json"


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
        unaccounted = [
            item
            for item in coverage["findings"]
            if item.get("kind") == "unaccounted_product_claim"
        ]
        id_issues = diagnostic_claim_id_issues(
            feedback=row["feedback"],
            evidence=row.get("diagnostic_evidence") or {},
            kind=kind,
        )
        attached = row.get("structural_attachment_complete")
        if attached is None:
            attached = not (row.get("diagnostic_issues") or [])
        out_rows.append(
            {
                "student_key": student_key,
                "kind": kind,
                "letter": row.get("letter") or row["feedback"].get("letter"),
                "product_clean": bool(row.get("ok")),
                "structural_attachment_complete": bool(attached),
                "diagnostic_issues": list(row.get("diagnostic_issues") or []),
                "claim_count": len(coverage["claims"]),
                "uncovered_count": len(coverage["uncovered_claims"]),
                "unattached_evidence_count": len(coverage["unattached_evidence"]),
                "unaccounted_count": len(unaccounted),
                "claim_id_issue_count": len(id_issues),
                "claim_id_issues": id_issues,
                "complete_diagnostic_index": diagnostic_index_is_complete(id_issues),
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
    product_n = sum(1 for item in out_rows if item["product_clean"])
    attached_n = sum(1 for item in out_rows if item["structural_attachment_complete"])
    index_n = sum(1 for item in out_rows if item["complete_diagnostic_index"])
    product_clean = ""
    structural = ""
    if ARTIFACT_PATH.is_file():
        artifact = json.loads(ARTIFACT_PATH.read_text(encoding="utf-8"))
        product_clean = artifact.get("first_attempt_clean_completions") or ""
        structural = artifact.get("complete_structural_attachment") or ""
    if not product_clean:
        product_clean = f"{product_n}/{len(out_rows)}"
    if not structural:
        structural = f"{attached_n}/{len(out_rows)}"
    return {
        "experiment": "g6g-claim-coverage",
        "reported_at": datetime.now(timezone.utc).isoformat(),
        "source_snapshot": str(SNAPSHOT_PATH.relative_to(ROOT)) if SNAPSHOT_PATH.is_file() else "",
        "source_artifact": source,
        "grade_prompt_version": "2026-09-11-g6g",
        "engine_default_unchanged": "2026-09-10-g5",
        "product_schema_unchanged": True,
        "no_model_calls": True,
        "product_clean_completions": product_clean,
        "complete_structural_attachment": structural,
        "complete_diagnostic_index": f"{index_n}/{len(out_rows)}",
        "correct_evidence_pairing": "index_product_drift_absent_by_construction",
        "tutoring_quality": None,
        "diagnostic_accepted": False,
        "quality_verdict": None,
        "entailment": None,
        "note": (
            "Diagnostic only. Coverage means linked, not supported. Product-clean "
            "completion measures the product contract only. A complete claims index "
            "versus a thin projected product is not complete structural attachment. "
            "Product-clean 0/4 is missing required sections, not four parse crashes. "
            "Reviewer assessment is recorded or unreviewed."
        ),
        "rows": out_rows,
    }


def render_markdown(report: dict) -> str:
    lines = [
        "# G6g claim-coverage report",
        "",
        "Offline diagnostic on saved G6g unified-comment output. No further model",
        "calls in this report. G6g stays unpromoted. Write's public schema is",
        "unchanged. Coverage means linked, not supported. Reviewer assessment is",
        "recorded or unreviewed. Keeping G5 as the engine default is continuity,",
        "not a quality endorsement.",
        "",
        f"Source: `{report['source_artifact']}`. Prompt `2026-09-11-g6g`.",
        "Engine default remains `2026-09-10-g5`.",
        "",
        "| Measure | G6g |",
        "|---|---|",
        f"| Product-clean completion | {report.get('product_clean_completions') or ''} |",
        f"| Complete structural attachment | {report.get('complete_structural_attachment') or ''} |",
        f"| Complete diagnostic index vs projected product | {report.get('complete_diagnostic_index')} |",
        "| Correct evidence pairing | Index-product drift absent by construction |",
        "| Tutoring quality | Unresolved, with documented errors |",
        "",
        "Product-clean completion is independent of diagnostic acceptance.",
        "Missing required sections fail the product contract and the structural",
        "gate. They do not mean the unified JSON failed to parse. A complete",
        "index of a thin product is not four successful grades.",
        "",
    ]
    for row in report["rows"]:
        lines.append(f"## `{row['student_key']}` — letter {row['letter']}")
        lines.append("")
        lines.append(
            f"Product-clean: {row['product_clean']}. "
            f"Structural attachment: {row['structural_attachment_complete']}. "
            f"{row['uncovered_count']} uncovered of {row['claim_count']} product claims. "
            f"{row['unattached_evidence_count']} evidence records unattached. "
            f"{row['unaccounted_count']} product comments unaccounted. "
            f"{row['claim_id_issue_count']} inventory issues. "
            f"Complete diagnostic index: {row['complete_diagnostic_index']}. "
            f"Praise strict quotes {row['strict_quote_true']}; "
            f"typography-normalized {row['typography_normalized_quote_true']}."
        )
        if row.get("diagnostic_issues"):
            lines.append("")
            lines.append("Structural issues:")
            for item in row["diagnostic_issues"]:
                lines.append(f"- {item}")
        lines.append("")
        lines.append("Uncovered claims:")
        lines.extend(_md_list(row["uncovered_claims"]))
        lines.append("")
        lines.append("Findings:")
        lines.extend(_md_list(row["findings"]))
        lines.append("")
        evidence = row["evidence_records"]
        if evidence:
            lines.append("Evidence records:")
            for item in evidence:
                linked = ",".join(item.get("claim_ids") or []) or "unattached"
                extra = ""
                if item.get("finding_kind"):
                    extra = f" finding={item['finding_kind']}"
                if item["record_type"] == "praise":
                    lines.append(
                        f"- praise → `{linked}` strict={item.get('strict_quote')} "
                        f"typography={item.get('typography_normalized_quote')} "
                        f"entailment={item.get('entailment')}{extra}"
                    )
                else:
                    lines.append(
                        f"- criticism → `{linked}` grader={item.get('grader_kind') or item.get('kind')} "
                        f"absent={(item.get('grader_absent_reasoning') or item.get('absent_reasoning'))!r} "
                        f"reviewer={item.get('reviewer_status')} "
                        f"strict={item.get('strict_quote')} "
                        f"typography={item.get('typography_normalized_quote')}{extra}"
                    )
            lines.append("")
    lines.extend(
        [
            "Remaining semantic judgments are unreviewed unless annotated.",
            "Unsupported comments remain in the evaluation record.",
            "This report is not a quality pass. Diagnostic accepted: "
            f"{report.get('diagnostic_accepted')}.",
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
            f"{row['student_key']}: product_clean={row['product_clean']} "
            f"structural={row['structural_attachment_complete']} "
            f"index={row['complete_diagnostic_index']} "
            f"claim_id_issues={row['claim_id_issue_count']}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
