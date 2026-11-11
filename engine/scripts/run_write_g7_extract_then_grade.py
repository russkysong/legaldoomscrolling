#!/usr/bin/env python3
"""One G7 extract-then-grade diagnostic on frozen G6d pairs.

Preflights extract and grade calls before any generate. Does not overwrite
G5–G6i first attempts. Does not load holdout. Does not promote G5, G6i, or
G7. Hosted Write is unchanged. Product-clean JSON is not diagnostic
acceptance.
"""

from __future__ import annotations

import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import core
from evals.model_identity import inspect_installed_model
from evals.write_grade import (
    WRITE_DIR,
    WRITE_GRADE_PROMPT_VERSION,
    WRITE_GRADE_PROMPT_VERSION_G7,
)
from evals.write_grounding import extract_then_grade_findings
from evals.write_historical_inputs import complete_input_hash, resolve_fixture_payload
from evals.write_preflight import format_budget_line, preflight_extract_then_grade_case
from irac_engine import MODEL_NAME, _OLLAMA_OPTIONS
from scripts.run_write_grade_pilot import ARTIFACTS_DIR, row_ok, _public_meta

CRITERIA_PATH = WRITE_DIR / "experiments" / "g7-targeted-criteria.json"
CANDIDATE_STEM = "g7-extract-then-grade-first-attempt"


def _criteria() -> dict:
    return json.loads(CRITERIA_PATH.read_text(encoding="utf-8"))


def _resolve_case(stem: str, spec: dict) -> dict:
    resolved = resolve_fixture_payload(stem, spec["file"])
    expected_archive = spec.get("archive")
    if expected_archive and resolved.get("archive") != expected_archive:
        raise SystemExit(
            f"{stem} {spec['file']} bound to {resolved.get('archive')}, "
            f"expected {expected_archive}"
        )
    return resolved


def preflight_all(criteria: dict) -> list[dict]:
    rows: list[dict] = []
    for spec in criteria["cases"]:
        resolved = _resolve_case(CANDIDATE_STEM, spec)
        report = preflight_extract_then_grade_case(
            resolved["payload"],
            spec["student_key"],
            prompt_version=WRITE_GRADE_PROMPT_VERSION_G7,
        )
        report["fixture"] = spec["file"]
        report["archive"] = resolved["archive"]
        report["complete_input_sha256"] = resolved["complete_input_sha256"]
        report["pair_id"] = spec.get("pair_id")
        report["evidence_arm"] = spec.get("evidence_arm")
        report["extract"]["fixture"] = spec["file"]
        report["grade"]["fixture"] = spec["file"]
        rows.append(report)
    return rows


def _print_budget(reports: list[dict]) -> None:
    print("PREFLIGHT budget (no model generate)")
    for report in reports:
        print(
            f"{report.get('fixture')} {report.get('student_key')} "
            f"both={'ADMIT' if report.get('admitted') else 'REJECT'}",
            flush=True,
        )
        for stage in ("extract", "grade"):
            stage_report = dict(report[stage])
            print("  " + format_budget_line(stage_report), flush=True)


def grade_case(
    fixture_name: str,
    student_key: str,
    *,
    fixture_payload: dict,
    fixture_path: str | Path,
    timeout: float = 180.0,
) -> dict:
    student_answer = str(fixture_payload[student_key]).strip()
    feedback, meta = core.grade_against_reference_recorded(
        facts=fixture_payload["facts"],
        student_answer=student_answer,
        reference=fixture_payload["reference"],
        area=fixture_payload.get("area") or "",
        prompt=fixture_payload.get("prompt") or "",
        library=fixture_payload.get("library") or "",
        kind=fixture_payload.get("kind") or "irac",
        timeout=timeout,
        acceptable_alternatives=list(fixture_payload.get("acceptable_alternatives") or []),
        rubric=fixture_payload.get("rubric") or "",
        grade_prompt_version=WRITE_GRADE_PROMPT_VERSION_G7,
    )
    findings = extract_then_grade_findings(
        student_key=student_key,
        extract=meta.get("extract") or {"demonstrated": []},
        feedback=feedback,
        student=student_answer,
    )
    meta["extract_then_grade_findings"] = findings
    ok, reason = row_ok(meta)
    raw = meta.get("raw_response") or ""
    return {
        "id": fixture_payload.get("id") or fixture_name,
        "fixture": fixture_name,
        "student_key": student_key,
        "ok": ok,
        "fail_reason": reason,
        "letter": feedback.get("letter") or "",
        "first_attempt": True,
        "complete_input_sha256": complete_input_hash(fixture_payload),
        "fixture_version": fixture_payload.get("fixture_version"),
        "fixture_source": str(fixture_path),
        "feedback": feedback,
        "extract": meta.get("extract") or {"demonstrated": []},
        "extract_then_grade_findings": findings,
        "extract_authenticity_findings": meta.get("extract_authenticity_findings") or [],
        "meta": _public_meta(meta),
        "raw_response": raw,
    }


def _run_arm(stem: str, criteria: dict) -> dict:
    started = time.perf_counter()
    identity = inspect_installed_model(MODEL_NAME)
    rows: list[dict] = []
    for index, spec in enumerate(criteria["cases"]):
        resolved = _resolve_case(stem, spec)
        payload = resolved["payload"]
        row = grade_case(
            spec["file"],
            spec["student_key"],
            fixture_payload=payload,
            fixture_path=resolved["path"],
        )
        row["first_call"] = index == 0
        row["grade_prompt_version"] = WRITE_GRADE_PROMPT_VERSION_G7
        row["pair_id"] = spec.get("pair_id")
        row["evidence_arm"] = spec.get("evidence_arm")
        rows.append(row)
        status = "OK" if row["ok"] else "FAIL"
        findings = row.get("extract_then_grade_findings") or []
        print(
            f"{status} {stem} {row['id']} {spec['student_key']} "
            f"letter={row['letter'] or '-'} "
            f"done={row['meta'].get('done_reason') or '-'} "
            f"{row['meta'].get('elapsed_s')}s "
            f"product_clean={row['ok']} "
            f"extract_items={len(row.get('extract', {}).get('demonstrated') or [])} "
            f"findings={len(findings)}",
            flush=True,
        )
        if not row["ok"]:
            print(f"  {row['fail_reason']}", file=sys.stderr)
    elapsed_s = round(time.perf_counter() - started, 3)
    clean_n = sum(1 for row in rows if row["ok"])
    finding_n = sum(1 for row in rows if not (row.get("extract_then_grade_findings") or []))
    return {
        "ok": clean_n == len(rows) and bool(rows),
        "experiment": "g7-extract-then-grade",
        "arm": stem,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "model": MODEL_NAME,
        "model_identity": identity,
        "grade_prompt_version": WRITE_GRADE_PROMPT_VERSION_G7,
        "engine_default_prompt_version": WRITE_GRADE_PROMPT_VERSION,
        "architecture": "extract_then_grade",
        "ollama_options": dict(_OLLAMA_OPTIONS),
        "elapsed_s": elapsed_s,
        "retries": 0,
        "first_attempt_clean_completions": f"{clean_n}/{len(rows)}",
        "clean_completions": f"{clean_n}/{len(rows)}",
        "finding_clean": f"{finding_n}/{len(rows)}",
        "quality_verdict": None,
        "diagnostic_accepted": False,
        "note": (
            "G7 extracts demonstrated reasoning from the student answer only, "
            "then grades that extract. Product-clean JSON is not diagnostic "
            "acceptance. Hosted Write is unchanged. G5, G6i, and G7 are not "
            "promoted."
        ),
        "rows": rows,
    }


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    preflight_only = "--preflight-only" in args
    criteria = _criteria()
    if criteria["engine_default_prompt_version"] != WRITE_GRADE_PROMPT_VERSION:
        print("engine default prompt drifted; G5 must stay unpromoted", file=sys.stderr)
        return 2
    if criteria["grade_prompt_version_target"] != WRITE_GRADE_PROMPT_VERSION_G7:
        print("G7 target prompt mismatch", file=sys.stderr)
        return 2
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    candidate_path = ARTIFACTS_DIR / f"{CANDIDATE_STEM}.json"
    if not preflight_only and candidate_path.exists():
        print(f"refusing to overwrite first-attempt artifact {candidate_path}", file=sys.stderr)
        return 2
    reports = preflight_all(criteria)
    _print_budget(reports)
    if any(not report.get("admitted") for report in reports):
        print(
            "PREFLIGHT FAIL: a frozen case does not admit; refusing model generate",
            file=sys.stderr,
        )
        return 2
    if preflight_only:
        print("PREFLIGHT OK: G7 extract and grade admit on frozen pairs; no model generate")
        return 0

    candidate = _run_arm(CANDIDATE_STEM, criteria)
    candidate["preflight"] = reports
    candidate_path.write_text(
        json.dumps(candidate, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"Wrote {candidate_path}")
    print(
        f"{CANDIDATE_STEM} product-clean {candidate['first_attempt_clean_completions']} "
        f"finding_clean {candidate['finding_clean']} "
        f"in {candidate['elapsed_s']}s"
    )
    if not candidate["ok"]:
        print("G7 FAIL: one or more grades were not clean completions", file=sys.stderr)
        return 1
    print(
        "G7 recorded first-attempt completions on frozen pairs; "
        "not diagnostic acceptance or a quality pass"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
