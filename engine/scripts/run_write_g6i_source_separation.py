#!/usr/bin/env python3
"""One G6i source-separation diagnostic on frozen G6d pairs.

Preflights every call before any generate. Does not overwrite G5–G6h first
attempts. Does not load holdout. Does not promote G5, G6, G6c, G6d, G6e,
G6f, G6g, G6h, or G6i. Quote-authenticity findings are not entailment and
do not prevent invented reasoning.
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
    WRITE_GRADE_PROMPT_VERSION_G6I,
)
from evals.write_grounding import diagnostic_claim_id_issues, provenance_hits
from evals.write_historical_inputs import resolve_fixture_payload
from evals.write_preflight import format_budget_line, preflight_grade_case
from irac_engine import MODEL_NAME, _OLLAMA_OPTIONS
from scripts.run_write_grade_pilot import ARTIFACTS_DIR, run_case

CRITERIA_PATH = WRITE_DIR / "experiments" / "g6i-targeted-criteria.json"
CANDIDATE_STEM = "g6i-source-separation-first-attempt"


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
            prompt_version=WRITE_GRADE_PROMPT_VERSION_G6I,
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
        row["diagnostic_issues"] = (row.get("meta") or {}).get("diagnostic_issues") or []
        row["structural_attachment_complete"] = (row.get("meta") or {}).get(
            "structural_attachment_complete"
        )
        row["quote_authenticity_findings"] = (row.get("meta") or {}).get(
            "quote_authenticity_findings"
        ) or []
        rows.append(row)
        status = "OK" if row["ok"] else "FAIL"
        print(
            f"{status} {stem} {row['id']} {spec['student_key']} "
            f"letter={row['letter'] or '-'} "
            f"done={row['meta'].get('done_reason') or '-'} "
            f"{row['meta'].get('elapsed_s')}s "
            f"prompt={row['meta'].get('grade_prompt_version')} "
            f"product_clean={row['ok']} "
            f"structural_attachment={row['structural_attachment_complete']} "
            f"quote_authenticity_findings={len(row['quote_authenticity_findings'])} "
            f"claim_id_issues={len(row['claim_id_issues'])}",
            flush=True,
        )
        if not row["ok"]:
            print(f"  {row['fail_reason']}", file=sys.stderr)
    elapsed_s = round(time.perf_counter() - started, 3)
    clean_n = sum(1 for row in rows if row["ok"])
    attached_n = sum(1 for row in rows if row.get("structural_attachment_complete"))
    authenticity_n = sum(1 for row in rows if not row.get("quote_authenticity_findings"))
    return {
        "ok": clean_n == len(rows) and bool(rows),
        "experiment": "g6i-source-separation",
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
        "complete_structural_attachment": f"{attached_n}/{len(rows)}",
        "quote_authenticity_clean": f"{authenticity_n}/{len(rows)}",
        "quality_verdict": None,
        "diagnostic_accepted": False,
        "note": (
            "G6i adds student_excerpt to keyed sections and a source-boundary "
            "instruction. Post-generation praise-excerpt checks record quote "
            "authenticity only. They do not prevent invented reasoning or "
            "establish entailment. Product-clean, structural attachment, and "
            "quote authenticity stay separate. Hosted Write is unchanged. "
            "G5, G6, G6c, G6d, G6e, G6f, G6g, G6h, and G6i are not promoted. "
            "This is not diagnostic acceptance or a quality pass."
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
    if criteria["grade_prompt_version_target"] != WRITE_GRADE_PROMPT_VERSION_G6I:
        print("G6i target prompt mismatch", file=sys.stderr)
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
        print("PREFLIGHT OK: G6i admits on frozen pairs; no model generate")
        return 0

    candidate = _run_arm(CANDIDATE_STEM, WRITE_GRADE_PROMPT_VERSION_G6I, criteria)
    candidate["preflight"] = reports
    candidate_path.write_text(
        json.dumps(candidate, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"Wrote {candidate_path}")
    print(
        f"{CANDIDATE_STEM} product-clean {candidate['first_attempt_clean_completions']} "
        f"structural {candidate['complete_structural_attachment']} "
        f"quote_authenticity {candidate['quote_authenticity_clean']} "
        f"in {candidate['elapsed_s']}s"
    )
    if not candidate["ok"]:
        print("G6i FAIL: one or more grades were not clean completions", file=sys.stderr)
        return 1
    print(
        "G6i recorded first-attempt completions on frozen pairs; "
        "not diagnostic acceptance or a quality pass"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
