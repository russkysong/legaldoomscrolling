#!/usr/bin/env python3
"""Offline extract-then-grade report for a saved G7 first attempt.

Does not call Ollama. Does not overwrite first-attempt artifacts. Does not
change Write's public schema. Findings are candidate checks, not diagnostic
acceptance.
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

SNAPSHOT_PATH = WRITE_DIR / "experiments" / "g7-extract-then-grade.snapshot.json"
ARTIFACT_PATH = ROOT / "evals" / "artifacts" / "g7-extract-then-grade-first-attempt.json"
JSON_OUT = WRITE_DIR / "reviews" / "g7-extract-coverage-2026-09-12.json"
MARKDOWN_OUT = WRITE_DIR / "reviews" / "g7-extract-coverage-2026-09-12.md"


def _load() -> dict:
    if ARTIFACT_PATH.is_file():
        return json.loads(ARTIFACT_PATH.read_text(encoding="utf-8"))
    if SNAPSHOT_PATH.is_file():
        return json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8"))
    raise SystemExit("no G7 artifact or snapshot found")


def _product_blob(feedback: dict) -> dict:
    return {
        "summary": feedback.get("summary") or "",
        "strengths": feedback.get("strengths") or [],
        "improvements": feedback.get("improvements") or [],
        "sections": {
            key: (sec or {}).get("comment") or ""
            for key, sec in (feedback.get("sections") or {}).items()
            if isinstance(sec, dict)
        },
        "letter": feedback.get("letter") or "",
    }


def main() -> int:
    payload = _load()
    rows = []
    for row in payload.get("rows") or []:
        rows.append(
            {
                "id": row.get("id"),
                "student_key": row.get("student_key"),
                "product_clean": row.get("ok"),
                "letter": row.get("letter"),
                "extract": row.get("extract") or {"demonstrated": []},
                "extract_then_grade_findings": row.get("extract_then_grade_findings") or [],
                "extract_authenticity_findings": row.get("extract_authenticity_findings") or [],
                "product": _product_blob(row.get("feedback") or {}),
            }
        )
    report = {
        "experiment": "g7-extract-then-grade",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "source": str(
            ARTIFACT_PATH if ARTIFACT_PATH.is_file() else SNAPSHOT_PATH
        ),
        "engine_default_prompt_version": payload.get("engine_default_prompt_version"),
        "grade_prompt_version": payload.get("grade_prompt_version"),
        "diagnostic_accepted": False,
        "quality_verdict": None,
        "rows": rows,
    }
    JSON_OUT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    lines = [
        "# G7 extract-then-grade coverage",
        "",
        "AI-authored candidate findings. Not human gold. Not diagnostic acceptance.",
        "",
        f"Source: `{Path(report['source']).name}`",
        f"Product-clean: {payload.get('first_attempt_clean_completions')}",
        f"Finding-clean: {payload.get('finding_clean')}",
        "",
    ]
    for row in rows:
        lines.append(f"## {row['student_key']}")
        lines.append("")
        lines.append(f"Product-clean: {row['product_clean']}. Letter: {row['letter'] or '-'}.")
        lines.append("")
        lines.append("Extract:")
        for item in row["extract"].get("demonstrated") or []:
            lines.append(f"- {item.get('text')} (`{item.get('student_excerpt')}`)")
        if not (row["extract"].get("demonstrated") or []):
            lines.append("- (none)")
        lines.append("")
        findings = row["extract_then_grade_findings"]
        lines.append("Needle findings: " + (", ".join(
            f"{item['kind']}:{item['needle']}" for item in findings
        ) if findings else "none"))
        lines.append("")
        lines.append(f"Summary: {row['product']['summary']}")
        lines.append("")
    MARKDOWN_OUT.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    print(f"Wrote {JSON_OUT}")
    print(f"Wrote {MARKDOWN_OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
