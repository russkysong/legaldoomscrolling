#!/usr/bin/env python3
"""One G6f nonempty claim-ID diagnostic on frozen G6d pairs.

Preflights every call before any generate. Does not overwrite G5–G6e first
attempts. Does not load holdout. Does not promote G5, G6, G6c, G6d, G6e,
or G6f. Diagnostic claim IDs are not part of the Write product feedback
contract.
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

from evals.model_identity import inspect_installed_model
from evals.write_grade import (
    WRITE_DIR,
    WRITE_GRADE_PROMPT_VERSION,
    WRITE_GRADE_PROMPT_VERSION_G6F,
)
from evals.write_grounding import diagnostic_claim_id_issues, provenance_hits
from evals.write_historical_inputs import resolve_fixture_payload
from evals.write_preflight import format_budget_line, preflight_grade_case
from irac_engine import MODEL_NAME, _OLLAMA_OPTIONS
from scripts.run_write_grade_pilot import ARTIFACTS_DIR, run_case

CRITERIA_PATH = WRITE_DIR / "experiments" / "g6f-targeted-criteria.json"
CANDIDATE_STEM = "g6f-claim-ids-first-attempt"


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
        report = preflight_grade_case(
            resolved["payload"],
            spec["student_key"],
            prompt_version=WRITE_GRADE_PROMPT_VERSION_G6F,
        )
        report["fixture"] = spec["file"]
        report["archive"] = resolved["archive"]
        report["complete_input_sha256"] = resolved["complete_input_sha256"]
        report["pair_id"] = spec.get("pair_id")
        report["evidence_arm"] = spec.get("evidence_arm")
        rows.append(report)
    return rows


def _print_budget(reports: list[dict]) -> None:
    print("PREFLIGHT budget (no model generate)")
    for report in reports:
        print(format_budget_line(report), flush=True)
        print(
            "  breakdown: "
            f"num_ctx={report.get('num_ctx')} "
            f"num_predict={report.get('num_predict')} "
            f"margin_tokens={report.get('margin_tokens')} "
            f"template_tokens={report.get('template_tokens')} "
            f"estimated_system_tokens={report.get('estimated_system_tokens')} "
            f"estimated_user_tokens={report.get('estimated_user_tokens')} "
            f"estimated_prompt_tokens={report.get('estimated_prompt_tokens')} "
            f"estimated_total_with_output={report.get('estimated_total_with_output')} "
            f"headroom_tokens={report.get('headroom_tokens')}",
            flush=True,
        )


def _run_arm(stem: str, prompt_version: str, criteria: dict) -> dict:
    started = time.perf_counter()
    identity = inspect_installed_model(MODEL_NAME)
    rows: list[dict] = []
    for index, spec in enumerate(criteria["cases"]):
        resolved = _resolve_case(stem, spec)
        payload = resolved["payload"]
        row = run_case(
            spec["file"],
            spec["student_key"],
            fixture_payload=payload,
            fixture_path=resolved["path"],
            grade_prompt_version=prompt_version,
            diagnostic_evidence=True,
        )
        row["first_call"] = index == 0
        row["grade_prompt_version"] = prompt_version
        row["pair_id"] = spec.get("pair_id")
        row["evidence_arm"] = spec.get("evidence_arm")
        student = payload[spec["student_key"]]
        row["provenance"] = provenance_hits(row.get("diagnostic_evidence") or {}, student)
        row["claim_id_issues"] = diagnostic_claim_id_issues(
            feedback=row.get("feedback") or {},
            evidence=row.get("diagnostic_evidence") or {},
            kind=payload["kind"],
        )
        rows.append(row)
        status = "OK" if row["ok"] else "FAIL"
        print(
            f"{status} {stem} {row['id']} {spec['student_key']} "
            f"letter={row['letter'] or '-'} "
            f"done={row['meta'].get('done_reason') or '-'} "
            f"{row['meta'].get('elapsed_s')}s "
            f"prompt={row['meta'].get('grade_prompt_version')} "
            f"claim_id_issues={len(row['claim_id_issues'])}",
            flush=True,
        )
        if not row["ok"]:
            print(f"  {row['fail_reason']}", file=sys.stderr)
    elapsed_s = round(time.perf_counter() - started, 3)
    clean_n = sum(1 for row in rows if row["ok"])
    return {
        "ok": clean_n == len(rows) and bool(rows),
        "experiment": "g6f-claim-ids",
        "arm": stem,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "model": MODEL_NAME,
        "model_identity": identity,
        "grade_prompt_version": prompt_version,
        "engine_default_prompt_version": WRITE_GRADE_PROMPT_VERSION,
        "ollama_options": dict(_OLLAMA_OPTIONS),
        "elapsed_s": elapsed_s,
        "retries": 0,
        "first_attempt_clean_completions": f"{clean_n}/{len(rows)}",
        "clean_completions": f"{clean_n}/{len(rows)}",
        "quality_verdict": None,
        "note": (
            "G6f nonempty generation-time claim IDs. Coverage means linked, not "
            "supported. Quote matches are provenance only. Hosted Write is unchanged. "
            "G5, G6, G6c, G6d, G6e, and G6f are not promoted."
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
    if criteria["grade_prompt_version_target"] != WRITE_GRADE_PROMPT_VERSION_G6F:
        print("G6f target prompt mismatch", file=sys.stderr)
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
        print("PREFLIGHT OK: G6f admits on frozen pairs; no model generate")
        return 0

    candidate = _run_arm(CANDIDATE_STEM, WRITE_GRADE_PROMPT_VERSION_G6F, criteria)
    candidate["preflight"] = reports
    candidate_path.write_text(
        json.dumps(candidate, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"Wrote {candidate_path}")
    print(
        f"{CANDIDATE_STEM} {candidate['first_attempt_clean_completions']} "
        f"in {candidate['elapsed_s']}s"
    )
    if not candidate["ok"]:
        print("G6f FAIL: one or more grades were not clean completions", file=sys.stderr)
        return 1
    print("G6f recorded first-attempt completions on frozen pairs; not a quality pass")
    return 0


if __name__ == "__main__":
    sys.exit(main())
