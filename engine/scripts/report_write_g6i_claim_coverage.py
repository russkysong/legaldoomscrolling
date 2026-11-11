#!/usr/bin/env python3
"""Offline claim-coverage report for saved G6i source-separation output.

Does not call Ollama. Does not overwrite first-attempt artifacts. Does not
change Write's public schema. Coverage means linked, not supported. Quote
authenticity is not entailment and is not diagnostic acceptance.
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
    quote_authenticity_findings,
)
from scripts.report_write_g6d_claim_coverage import (
    FIXTURE_BY_STUDENT,
    _compact_claim,
    _compact_evidence,
    _md_list,
)

SNAPSHOT_PATH = WRITE_DIR / "experiments" / "g6i-source-separation.snapshot.json"
ARTIFACT_PATH = ROOT / "evals" / "artifacts" / "g6i-source-separation-first-attempt.json"
PROTECTED_ARTIFACTS = (
    ARTIFACT_PATH,
    ROOT / "evals" / "artifacts" / "g6h-required-sections-first-attempt.json",
    ROOT / "evals" / "artifacts" / "g6g-unified-comments-first-attempt.json",
    ROOT / "evals" / "artifacts" / "g6f-claim-ids-first-attempt.json",
    ROOT / "evals" / "artifacts" / "g6e-claim-ids-first-attempt.json",
    ROOT / "evals" / "artifacts" / "g6d-evidence-first-attempt.json",
    ROOT / "evals" / "artifacts" / "g6d-g6c-grounding-first-attempt.json",
    ROOT / "evals" / "artifacts" / "g6c-dev-first-attempt.json",
    ROOT / "evals" / "artifacts" / "g6-dev-first-attempt.json",
    ROOT / "evals" / "artifacts" / "g5-v3-baseline-first-attempt.json",
)
JSON_OUT = WRITE_DIR / "reviews" / "g6i-claim-coverage-2026-09-12.json"
MARKDOWN_OUT = WRITE_DIR / "reviews" / "g6i-claim-coverage-2026-09-12.md"
ANNOTATIONS_PATH = WRITE_DIR / "reviews" / "g6i-review-annotations.json"


def _pairing_label(value: str | None) -> str:
    if value == "demonstrated_failures":
        return "Demonstrated failures"
    if value == "unreviewed":
        return "Unreviewed"
    return value or "Unreviewed"


def _load_rows() -> tuple[list[dict], str]:
    if SNAPSHOT_PATH.is_file():
        snap = json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8"))
        rows = snap["rows"]
        source = snap.get("source_artifact") or "g6i-source-separation.snapshot.json"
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
        raise SystemExit("missing G6i artifact and snapshot")
    artifact = json.loads(ARTIFACT_PATH.read_text(encoding="utf-8"))
    return artifact["rows"], "g6i-source-separation-first-attempt.json"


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
        student = payload[student_key]
        coverage = claim_coverage_report(
            feedback=row["feedback"],
            evidence=row.get("diagnostic_evidence") or {},
            student=student,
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
        auth_findings = row.get("quote_authenticity_findings")
        if auth_findings is None:
            auth_findings = quote_authenticity_findings(
                evidence=row.get("diagnostic_evidence") or {},
                student=student,
            )
        out_rows.append(
            {
                "student_key": student_key,
                "kind": kind,
                "letter": row.get("letter") or row["feedback"].get("letter"),
                "product_clean": bool(row.get("ok")),
                "structural_attachment_complete": bool(attached),
                "quote_authenticity_findings": auth_findings,
                "quote_authenticity_clean": not auth_findings,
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
    auth_n = sum(1 for item in out_rows if item["quote_authenticity_clean"])
    pairing_failed = any(
        item.get("kind") == "evidence_pairing_mismatch"
        for row in out_rows
        for item in row.get("findings") or []
    )
    product_clean = ""
    structural = ""
    authenticity = ""
    if ARTIFACT_PATH.is_file():
        artifact = json.loads(ARTIFACT_PATH.read_text(encoding="utf-8"))
        product_clean = artifact.get("first_attempt_clean_completions") or ""
        structural = artifact.get("complete_structural_attachment") or ""
        authenticity = artifact.get("quote_authenticity_clean") or ""
    if not product_clean:
        product_clean = f"{product_n}/{len(out_rows)}"
    if not structural:
        structural = f"{attached_n}/{len(out_rows)}"
    if not authenticity:
        authenticity = f"{auth_n}/{len(out_rows)}"
    return {
        "experiment": "g6i-claim-coverage",
        "reported_at": datetime.now(timezone.utc).isoformat(),
        "source_snapshot": str(SNAPSHOT_PATH.relative_to(ROOT)) if SNAPSHOT_PATH.is_file() else "",
        "source_artifact": source,
        "grade_prompt_version": "2026-09-12-g6i",
        "engine_default_unchanged": "2026-09-10-g5",
        "product_schema_unchanged": True,
        "no_model_calls": True,
        "product_clean_completions": product_clean,
        "complete_structural_attachment": structural,
        "quote_authenticity_clean": authenticity,
        "complete_diagnostic_index": f"{index_n}/{len(out_rows)}",
        "correct_evidence_pairing": (
            "demonstrated_failures" if pairing_failed else "unreviewed"
        ),
        "tutoring_quality": None,
        "diagnostic_accepted": False,
        "quality_verdict": None,
        "entailment": None,
        "note": (
            "Diagnostic only. Coverage means linked, not supported. Product-clean "
            "completion measures the product contract only. Structural attachment "
            "is the frozen G6h metric and is independent of quote authenticity. "
            "Quote authenticity 2/4 covers labeled praise records only; praise "
            "packed into criticism records is outside that metric. Quote "
            "authenticity is not excerpt support, entailment, hallucination "
            "prevention, or complete praise coverage. Index completeness is "
            "bookkeeping and is not correct evidence pairing. Narrow frozen-"
            "criterion holds are not quality passes. Targeted source-grounding "
            "results are not diagnostic acceptance."
        ),
        "rows": out_rows,
    }


def render_markdown(report: dict) -> str:
    lines = [
        "# G6i claim-coverage report",
        "",
        "Offline diagnostic on saved G6i source-separation output. No further model",
        "calls in this report. G6i stays unpromoted. Write's public schema is",
        "unchanged. Coverage means linked, not supported. Quote authenticity is",
        "not entailment. Reviewer assessment is recorded or unreviewed. Keeping",
        "G5 as the engine default is continuity, not a quality endorsement.",
        "",
        f"Source: `{report['source_artifact']}`. Prompt `2026-09-12-g6i`.",
        "Engine default remains `2026-09-10-g5`.",
        "",
        "| Measure | G6i |",
        "|---|---|",
        f"| Product-clean completion | {report.get('product_clean_completions') or ''} |",
        f"| Complete structural attachment | {report.get('complete_structural_attachment') or ''} |",
        f"| Quote authenticity (labeled praise excerpts) | {report.get('quote_authenticity_clean') or ''} |",
        f"| Complete diagnostic index vs projected product | {report.get('complete_diagnostic_index')} |",
        f"| Correct evidence pairing | {_pairing_label(report.get('correct_evidence_pairing'))} |",
        "| Tutoring quality | Unresolved until semantic review |",
        f"| Diagnostic accepted | {report.get('diagnostic_accepted')} |",
        "",
        "Product-clean, structural completeness, quote authenticity, and",
        "semantic support stay separate. Quote authenticity 2/4 covers labeled",
        "praise records only. It does not assess praise packed into criticism",
        "records and is not complete praise coverage. Quote authenticity does",
        "not establish that an excerpt supports the attached claim. Index",
        "completeness is bookkeeping completeness. Narrow frozen-criterion",
        "holds are not quality passes. This report is not diagnostic acceptance.",
        "",
    ]
    for row in report["rows"]:
        lines.append(f"## `{row['student_key']}` — letter {row['letter']}")
        lines.append("")
        lines.append(
            f"Product-clean: {row['product_clean']}. "
            f"Structural attachment: {row['structural_attachment_complete']}. "
            f"Quote authenticity clean: {row['quote_authenticity_clean']}. "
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
        if row.get("quote_authenticity_findings"):
            lines.append("")
            lines.append("Quote-authenticity findings:")
            for item in row["quote_authenticity_findings"]:
                lines.append(
                    f"- `{item.get('claim_id')}` {item.get('status')} "
                    f"excerpt={item.get('student_excerpt')!r}"
                )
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
            "Index completeness is not correct evidence pairing.",
            "Quote authenticity is not excerpt support or entailment.",
            "Quote authenticity 2/4 covers labeled praise records only.",
            "Narrow frozen-criterion holds are not quality passes.",
            "Targeted source-grounding results are not diagnostic acceptance.",
            "This report is not a quality pass. Diagnostic accepted: "
            f"{report.get('diagnostic_accepted')}.",
            "",
            "Working diagnostic contract: "
            "`evals/write/reviews/g6h-diagnostic-contract-2026-09-12.md`. "
            "Grading quality still unaccepted.",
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
            f"quote_auth={row['quote_authenticity_clean']} "
            f"index={row['complete_diagnostic_index']} "
            f"claim_id_issues={row['claim_id_issue_count']}"
        )
    print(f"diagnostic_accepted={report['diagnostic_accepted']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
