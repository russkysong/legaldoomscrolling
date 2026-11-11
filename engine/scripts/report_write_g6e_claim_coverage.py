#!/usr/bin/env python3
"""Offline claim-coverage report for saved G6e claim-ID output.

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
from evals.write_grounding import claim_coverage_report
from scripts.report_write_g6d_claim_coverage import (
    FIXTURE_BY_STUDENT,
    _compact_claim,
    _compact_evidence,
    _md_list,
)

SNAPSHOT_PATH = WRITE_DIR / "experiments" / "g6e-claim-ids.snapshot.json"
ARTIFACT_PATH = ROOT / "evals" / "artifacts" / "g6e-claim-ids-first-attempt.json"
PROTECTED_ARTIFACTS = (
    ARTIFACT_PATH,
    ROOT / "evals" / "artifacts" / "g6d-evidence-first-attempt.json",
    ROOT / "evals" / "artifacts" / "g6d-g6c-grounding-first-attempt.json",
    ROOT / "evals" / "artifacts" / "g6c-dev-first-attempt.json",
    ROOT / "evals" / "artifacts" / "g6-dev-first-attempt.json",
    ROOT / "evals" / "artifacts" / "g5-v3-baseline-first-attempt.json",
)
JSON_OUT = WRITE_DIR / "reviews" / "g6e-claim-coverage-2026-09-11.json"
MARKDOWN_OUT = WRITE_DIR / "reviews" / "g6e-claim-coverage-2026-09-11.md"
ANNOTATIONS_PATH = WRITE_DIR / "reviews" / "g6e-review-annotations.json"


def _load_rows() -> tuple[list[dict], str]:
    if SNAPSHOT_PATH.is_file():
        snap = json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8"))
        rows = snap["rows"]
        source = snap.get("source_artifact") or "g6e-claim-ids.snapshot.json"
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
        raise SystemExit("missing G6e artifact and snapshot")
    artifact = json.loads(ARTIFACT_PATH.read_text(encoding="utf-8"))
    return artifact["rows"], "g6e-claim-ids-first-attempt.json"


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
        out_rows.append(
            {
                "student_key": student_key,
                "kind": kind,
                "letter": row.get("letter") or row["feedback"].get("letter"),
                "claim_count": len(coverage["claims"]),
                "uncovered_count": len(coverage["uncovered_claims"]),
                "unattached_evidence_count": len(coverage["unattached_evidence"]),
                "unaccounted_count": len(unaccounted),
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
        "experiment": "g6e-claim-coverage",
        "reported_at": datetime.now(timezone.utc).isoformat(),
        "source_snapshot": str(SNAPSHOT_PATH.relative_to(ROOT)) if SNAPSHOT_PATH.is_file() else "",
        "source_artifact": source,
        "grade_prompt_version": "2026-09-11-g6e",
        "engine_default_unchanged": "2026-09-10-g5",
        "product_schema_unchanged": True,
        "no_model_calls": True,
        "quality_verdict": None,
        "entailment": None,
        "note": (
            "Diagnostic only. Coverage means linked, not supported. Generation-time "
            "claim_id linkage is exact id or exact product text. Unaccounted product "
            "comments stay visible. Reviewer assessment is recorded or unreviewed."
        ),
        "rows": out_rows,
    }


def render_markdown(report: dict) -> str:
    lines = [
        "# G6e claim-coverage report",
        "",
        "Offline diagnostic on saved G6e claim-ID output. No further model calls.",
        "G6e stays unpromoted. Write's public schema is unchanged. Coverage means",
        "linked, not supported. Reviewer assessment is recorded or unreviewed.",
        "",
        f"Source: `{report['source_artifact']}`. Prompt `2026-09-11-g6e`.",
        "Engine default remains `2026-09-10-g5`.",
        "",
    ]
    for row in report["rows"]:
        lines.append(f"## `{row['student_key']}` — letter {row['letter']}")
        lines.append("")
        lines.append(
            f"{row['uncovered_count']} uncovered of {row['claim_count']} product claims. "
            f"{row['unattached_evidence_count']} evidence records unattached. "
            f"{row['unaccounted_count']} product comments unaccounted in diagnostic claims. "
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
                        f"strict={item.get('strict_quote')} "
                        f"typography={item.get('typography_normalized_quote')}"
                    )
            lines.append("")
    lines.extend(
        [
            "Remaining semantic judgments are unreviewed unless annotated.",
            "This report is not a quality pass.",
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
            f"unaccounted={row['unaccounted_count']} "
            f"findings={len(row['findings'])} quality_verdict={row['quality_verdict']}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
