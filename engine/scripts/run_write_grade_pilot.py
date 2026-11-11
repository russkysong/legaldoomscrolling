#!/usr/bin/env python3
"""Recorded local Write-grading pilot for Family IRAC and MPT.

Requires a running Ollama daemon and an installed `irac-coach` model.
Does not call Workers AI. Incomplete JSON, empty feedback, and length-stops
are first-attempt completion failures. Claim audit scores feedback against the
student text separately. Letter grades are not tutoring quality. No retries.
"""

from __future__ import annotations

import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import core
from evals.write_claim_audit import audit_fixture_feedback
from evals.write_grade import WRITE_DIR
from irac_engine import MODEL_NAME

ARTIFACTS_DIR = ROOT / "evals" / "artifacts"
ARTIFACT_NAME = "write-grade-pilot.json"

PILOT_CASES: tuple[tuple[str, str], ...] = (
    ("family_layers.json", "student_strong"),
    ("family_layers.json", "student_weak"),
    ("family_layers.json", "student_alternative"),
    ("mpt_linden.json", "student_strong"),
    ("mpt_linden.json", "student_alternative"),
    ("mpt_linden.json", "student_outside"),
)


def row_ok(meta: dict) -> tuple[bool, str]:
    if meta.get("clean_completion"):
        return True, ""
    done = meta.get("done_reason") or ""
    if done == "length":
        return False, "incomplete completion: done_reason=length"
    issues = [str(item) for item in (meta.get("feedback_issues") or []) if str(item).strip()]
    if issues:
        return False, "; ".join(issues)
    if meta.get("parse_error"):
        return False, str(meta["parse_error"])
    return False, "not a clean completion"


def _public_meta(meta: dict) -> dict:
    return {k: v for k, v in meta.items() if k not in {"raw_response"}}


def run_case(
    fixture_name: str,
    student_key: str,
    *,
    timeout: float = 180.0,
    fixture_payload: dict | None = None,
    fixture_path: str | Path | None = None,
    grade_prompt_version: str | None = None,
    diagnostic_evidence: bool = False,
) -> dict:
    from evals.write_historical_inputs import complete_input_hash

    if fixture_payload is not None:
        payload = fixture_payload
        source_label = str(fixture_path) if fixture_path else fixture_name
    elif fixture_path is not None:
        path = Path(fixture_path)
        payload = json.loads(path.read_text(encoding="utf-8"))
        source_label = str(path)
    else:
        path = WRITE_DIR / fixture_name
        payload = json.loads(path.read_text(encoding="utf-8"))
        source_label = str(path)
    student_answer = str(payload[student_key]).strip()
    feedback, meta = core.grade_against_reference_recorded(
        facts=payload["facts"],
        student_answer=student_answer,
        reference=payload["reference"],
        area=payload.get("area") or "",
        prompt=payload.get("prompt") or "",
        library=payload.get("library") or "",
        kind=payload.get("kind") or "irac",
        timeout=timeout,
        acceptable_alternatives=list(payload.get("acceptable_alternatives") or []),
        rubric=payload.get("rubric") or "",
        grade_prompt_version=grade_prompt_version,
        diagnostic_evidence=diagnostic_evidence,
    )
    ok, reason = row_ok(meta)
    claim_audit = audit_fixture_feedback(
        fixture_name,
        student_key,
        feedback,
        fixture_payload=payload,
        fixture_path=source_label,
    )
    raw = meta.get("raw_response") or ""
    return {
        "id": payload.get("id") or fixture_name,
        "fixture": fixture_name,
        "student_key": student_key,
        "ok": ok,
        "fail_reason": reason,
        "letter": feedback.get("letter") or "",
        "first_attempt": True,
        "student_answer_sha256": hashlib.sha256(student_answer.encode()).hexdigest(),
        "complete_input_sha256": complete_input_hash(payload),
        "fixture_version": payload.get("fixture_version"),
        "fixture_source": source_label,
        "feedback": feedback,
        "claim_audit": claim_audit,
        "meta": _public_meta(meta),
        "raw_response": raw,
        "raw_response_sha256": hashlib.sha256(raw.encode()).hexdigest(),
        "diagnostic_evidence": meta.get("diagnostic_evidence"),
    }


def main(argv: list[str] | None = None) -> int:
    del argv
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    rows: list[dict] = []
    for index, (fixture_name, student_key) in enumerate(PILOT_CASES):
        row = run_case(fixture_name, student_key)
        row["first_call"] = index == 0
        rows.append(row)
        status = "OK" if row["ok"] else "FAIL"
        flags = len(row.get("claim_audit", {}).get("regression_flags") or [])
        unreviewed = row.get("claim_audit", {}).get("unreviewed")
        print(
            f"{status} flags={flags} unreviewed={unreviewed} {row['id']} {student_key} "
            f"letter={row['letter'] or '-'} "
            f"done={row['meta'].get('done_reason') or '-'} "
            f"prompt_eval={row['meta'].get('prompt_eval_count')} "
            f"eval={row['meta'].get('eval_count')} "
            f"{row['meta'].get('elapsed_s')}s",
            flush=True,
        )
        if not row["ok"]:
            print(f"  {row['fail_reason']}", file=sys.stderr)

    elapsed_s = round(time.perf_counter() - started, 3)
    clean_n = sum(1 for row in rows if row["ok"])
    flag_n = sum(len(row.get("claim_audit", {}).get("regression_flags") or []) for row in rows)
    unreviewed_n = sum(int(row.get("claim_audit", {}).get("unreviewed") or 0) for row in rows)
    payload = {
        "ok": clean_n == len(rows) and bool(rows),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "model": MODEL_NAME,
        "elapsed_s": elapsed_s,
        "retries": 0,
        "first_attempt_clean_completions": f"{clean_n}/{len(rows)}",
        "clean_completions": f"{clean_n}/{len(rows)}",
        "regression_flags": flag_n,
        "unreviewed_spans": unreviewed_n,
        "evaluator_version": (rows[0].get("claim_audit") or {}).get("evaluator_version") if rows else "",
        "note": (
            "Token admission estimates tokens as 3 characters each, not the "
            "model tokenizer. Clean completion is not tutoring quality. "
            "Regression flags are not a quality score; unreviewed spans are not a pass. "
            "Hosted and local grading still use separate prompts."
        ),
        "rows": rows,
    }
    out_path = ARTIFACTS_DIR / ARTIFACT_NAME
    out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {out_path}")
    print(f"first_attempt_clean_completions {payload['first_attempt_clean_completions']} in {elapsed_s}s")
    print(f"regression_flags {payload['regression_flags']} unreviewed_spans {payload['unreviewed_spans']}")
    if not payload["ok"]:
        print("PILOT FAIL: one or more Write grades were not clean completions", file=sys.stderr)
        return 1
    print("PILOT OK: all Write grades were first-attempt clean completions")
    return 0


if __name__ == "__main__":
    sys.exit(main())
