#!/usr/bin/env python3
"""One G6c compact-candidate attempt per frozen case.

Preflights every frozen case before any generate call. Does not overwrite
the failed G6 artifact or the G5-v3 baseline. Does not load holdout. Does
not promote G5, G6, or G6c.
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
from evals.write_experiment_checks import evaluate_g5_feedback
from evals.write_grade import (
    WRITE_DIR,
    WRITE_GRADE_PROMPT_VERSION,
    WRITE_GRADE_PROMPT_VERSION_G6C,
)
from evals.write_historical_inputs import complete_input_hash, resolve_fixture_payload
from evals.write_preflight import format_budget_line, preflight_grade_case
from irac_engine import MODEL_NAME, _OLLAMA_OPTIONS
from scripts.run_write_grade_pilot import ARTIFACTS_DIR, run_case

CRITERIA_PATH = WRITE_DIR / "experiments" / "g6c-targeted-criteria.json"
BASELINE_STEM = "g5-v3-baseline-first-attempt"
G6_STEM = "g6-dev-first-attempt"
CANDIDATE_STEM = "g6c-dev-first-attempt"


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


def preflight_frozen_cases(criteria: dict, prompt_version: str) -> list[dict]:
    rows: list[dict] = []
    for spec in criteria["cases"]:
        resolved = _resolve_case(CANDIDATE_STEM, spec)
        payload = resolved["payload"]
        if spec["file"] == "property_adverse.json":
            g5_property = json.loads(
                (WRITE_DIR / "archive" / "property_adverse.g5.json").read_text(encoding="utf-8")
            )
            if complete_input_hash(payload) == complete_input_hash(g5_property):
                raise SystemExit(
                    "refusing to use historical G5 property inputs as the v3 baseline"
                )
        report = preflight_grade_case(
            payload,
            spec["student_key"],
            prompt_version=prompt_version,
        )
        report["fixture"] = spec["file"]
        report["archive"] = resolved["archive"]
        report["complete_input_sha256"] = resolved["complete_input_sha256"]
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


def verify_baseline(path: Path, criteria: dict, identity: dict) -> dict:
    mismatches: list[str] = []
    if not path.is_file():
        return {
            "ok": False,
            "reused": False,
            "mismatches": [f"missing baseline artifact {path}"],
        }
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("model") != MODEL_NAME:
        mismatches.append(f"model {data.get('model')!r} != {MODEL_NAME!r}")
    if data.get("grade_prompt_version") != WRITE_GRADE_PROMPT_VERSION:
        mismatches.append(
            f"grade_prompt_version {data.get('grade_prompt_version')!r} "
            f"!= {WRITE_GRADE_PROMPT_VERSION!r}"
        )
    if dict(data.get("ollama_options") or {}) != dict(_OLLAMA_OPTIONS):
        mismatches.append(
            f"ollama_options {data.get('ollama_options')!r} != {dict(_OLLAMA_OPTIONS)!r}"
        )
    recorded = (data.get("model_identity") or {}).get("digest") or ""
    current = identity.get("digest") or ""
    if recorded and current and recorded != current:
        mismatches.append(f"model digest {recorded!r} != {current!r}")
    expected_hashes = []
    actual_hashes = [row.get("complete_input_sha256") for row in data.get("rows") or []]
    for spec in criteria["cases"]:
        resolved = _resolve_case(CANDIDATE_STEM, spec)
        expected_hashes.append(resolved["complete_input_sha256"])
    if actual_hashes != expected_hashes:
        mismatches.append("complete_input_sha256 sequence does not match frozen cases")
    return {
        "ok": not mismatches,
        "reused": not mismatches,
        "mismatches": mismatches,
        "path": str(path),
        "first_attempt_clean_completions": data.get("first_attempt_clean_completions"),
        "grade_prompt_version": data.get("grade_prompt_version"),
        "model": data.get("model"),
        "digest": recorded,
        "ollama_options": data.get("ollama_options"),
    }


def main(argv: list[str] | None = None) -> int:
    del argv
    criteria = _criteria()
    if criteria["engine_default_prompt_version"] != WRITE_GRADE_PROMPT_VERSION:
        print("engine default prompt drifted; G5 must stay unpromoted", file=sys.stderr)
        return 2
    if criteria["baseline_prompt_version"] != WRITE_GRADE_PROMPT_VERSION:
        print("baseline prompt must be the frozen G5 prompt", file=sys.stderr)
        return 2
    if criteria["grade_prompt_version_target"] != WRITE_GRADE_PROMPT_VERSION_G6C:
        print("G6c target prompt mismatch", file=sys.stderr)
        return 2
    out_path = ARTIFACTS_DIR / f"{CANDIDATE_STEM}.json"
    if out_path.exists():
        print(f"refusing to overwrite first-attempt artifact {out_path}", file=sys.stderr)
        return 2
    g6_path = ARTIFACTS_DIR / f"{G6_STEM}.json"
    if not g6_path.exists():
        print(f"failed G6 artifact missing at {g6_path}; preserve that run", file=sys.stderr)
        return 2

    reports = preflight_frozen_cases(criteria, WRITE_GRADE_PROMPT_VERSION_G6C)
    _print_budget(reports)
    if any(not report.get("admitted") for report in reports):
        print(
            "PREFLIGHT FAIL: a frozen case does not admit; refusing model generate",
            file=sys.stderr,
        )
        return 2

    identity = inspect_installed_model(MODEL_NAME)
    baseline = verify_baseline(ARTIFACTS_DIR / f"{BASELINE_STEM}.json", criteria, identity)
    if baseline["ok"]:
        print(
            f"baseline reused {BASELINE_STEM}: matching complete inputs, "
            f"model {baseline.get('model')}, digest {baseline.get('digest')}, "
            f"options {baseline.get('ollama_options')}"
        )
    else:
        print("baseline not reused:", "; ".join(baseline["mismatches"]), file=sys.stderr)

    started = time.perf_counter()
    rows: list[dict] = []
    for index, spec in enumerate(criteria["cases"]):
        resolved = _resolve_case(CANDIDATE_STEM, spec)
        payload = resolved["payload"]
        row = run_case(
            spec["file"],
            spec["student_key"],
            fixture_payload=payload,
            fixture_path=resolved["path"],
            grade_prompt_version=WRITE_GRADE_PROMPT_VERSION_G6C,
        )
        row["first_call"] = index == 0
        row["grade_prompt_version"] = WRITE_GRADE_PROMPT_VERSION_G6C
        row["targeted_checks"] = evaluate_g5_feedback(
            spec,
            row.get("feedback") or {},
            payload[spec["student_key"]],
            facts=payload.get("facts") or "",
            rubric=payload.get("rubric") or "",
        )
        row["preflight"] = {
            key: reports[index][key]
            for key in (
                "admitted",
                "num_ctx",
                "num_predict",
                "margin_tokens",
                "template_tokens",
                "estimated_system_tokens",
                "estimated_user_tokens",
                "estimated_prompt_tokens",
                "estimated_total_with_output",
                "headroom_tokens",
            )
        }
        rows.append(row)
        status = "OK" if row["ok"] else "FAIL"
        print(
            f"{status} {CANDIDATE_STEM} {row['id']} {spec['student_key']} "
            f"letter={row['letter'] or '-'} "
            f"done={row['meta'].get('done_reason') or '-'} "
            f"{row['meta'].get('elapsed_s')}s "
            f"prompt={row['meta'].get('grade_prompt_version')} "
            f"input={row.get('complete_input_sha256', '')[:12]}",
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
        "experiment": "g6c-compact",
        "arm": CANDIDATE_STEM,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "model": MODEL_NAME,
        "model_identity": identity,
        "grade_prompt_version": WRITE_GRADE_PROMPT_VERSION_G6C,
        "engine_default_prompt_version": WRITE_GRADE_PROMPT_VERSION,
        "evaluator_version": (rows[0].get("claim_audit") or {}).get("evaluator_version") if rows else "",
        "check_version": criteria.get("check_version"),
        "ollama_options": dict(_OLLAMA_OPTIONS),
        "elapsed_s": elapsed_s,
        "retries": 0,
        "first_attempt_clean_completions": f"{clean_n}/{len(rows)}",
        "clean_completions": f"{clean_n}/{len(rows)}",
        "regression_flags": flag_n,
        "unreviewed_spans": unreviewed_n,
        "quality_verdict": None,
        "baseline_reused": baseline["ok"],
        "baseline_verification": baseline,
        "preflight": reports,
        "preserved_g6_artifact": str(g6_path),
        "note": (
            "G6c compact candidate. Same frozen inputs as failed G6. "
            "Failed G6 artifact was not overwritten. Targeted checks are "
            "candidate findings only. Letters are not tutoring quality. "
            "Hosted Write is unchanged. G5, G6, and G6c are not promoted."
        ),
        "rows": rows,
    }
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {out_path}")
    print(
        f"{CANDIDATE_STEM} first_attempt_clean_completions "
        f"{payload['first_attempt_clean_completions']} in {elapsed_s}s"
    )
    if not payload["ok"]:
        print("G6c FAIL: one or more grades were not clean completions", file=sys.stderr)
        return 1
    print("G6c recorded first-attempt completions on frozen inputs; not a quality pass")
    return 0


if __name__ == "__main__":
    sys.exit(main())
