#!/usr/bin/env python3
"""Paired G5-vs-G6 first-attempt grades on frozen G6 inputs.

Runs the unpromoted G5 prompt and the G6 prompt on the same archived
complete inputs, model, and Ollama options. Does not use historical G5
property outputs as the property-v3 baseline. Does not overwrite G1–G5
artifacts. Does not load holdout. Does not promote either prompt.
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
    WRITE_GRADE_PROMPT_VERSION_G6,
)
from evals.write_historical_inputs import complete_input_hash, resolve_fixture_payload
from irac_engine import MODEL_NAME, _OLLAMA_OPTIONS
from scripts.run_write_grade_pilot import ARTIFACTS_DIR, run_case

CRITERIA_PATH = WRITE_DIR / "experiments" / "g6-targeted-criteria.json"
BASELINE_STEM = "g5-v3-baseline-first-attempt"
G6_STEM = "g6-dev-first-attempt"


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


def _run_arm(stem: str, prompt_version: str, criteria: dict) -> dict:
    out_path = ARTIFACTS_DIR / f"{stem}.json"
    started = time.perf_counter()
    rows: list[dict] = []
    identity = inspect_installed_model(MODEL_NAME)
    for index, spec in enumerate(criteria["cases"]):
        resolved = _resolve_case(stem, spec)
        payload = resolved["payload"]
        if spec["file"] == "property_adverse.json":
            g5_property = json.loads(
                (WRITE_DIR / "archive" / "property_adverse.g5.json").read_text(encoding="utf-8")
            )
            if complete_input_hash(payload) == complete_input_hash(g5_property):
                raise SystemExit(
                    "refusing to use historical G5 property inputs as the v3 baseline"
                )
        row = run_case(
            spec["file"],
            spec["student_key"],
            fixture_payload=payload,
            fixture_path=resolved["path"],
            grade_prompt_version=prompt_version,
        )
        row["first_call"] = index == 0
        row["grade_prompt_version"] = prompt_version
        row["targeted_checks"] = evaluate_g5_feedback(
            spec,
            row.get("feedback") or {},
            payload[spec["student_key"]],
            facts=payload.get("facts") or "",
            rubric=payload.get("rubric") or "",
        )
        rows.append(row)
        status = "OK" if row["ok"] else "FAIL"
        print(
            f"{status} {stem} {row['id']} {spec['student_key']} "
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
        "experiment": "g6-paired",
        "arm": stem,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "model": MODEL_NAME,
        "model_identity": identity,
        "grade_prompt_version": prompt_version,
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
        "note": (
            "Paired comparison arm. Same frozen inputs as the other arm. "
            "Historical G5 property grades are not this baseline. "
            "Targeted checks are candidate findings only. Letters are not "
            "tutoring quality. Hosted Write is unchanged. Neither prompt is promoted."
        ),
        "rows": rows,
    }
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {out_path}")
    print(
        f"{stem} first_attempt_clean_completions "
        f"{payload['first_attempt_clean_completions']} in {elapsed_s}s"
    )
    return payload


def main(argv: list[str] | None = None) -> int:
    del argv
    criteria = _criteria()
    if criteria["engine_default_prompt_version"] != WRITE_GRADE_PROMPT_VERSION:
        print("engine default prompt drifted; G5 must stay unpromoted", file=sys.stderr)
        return 2
    if criteria["baseline_prompt_version"] != WRITE_GRADE_PROMPT_VERSION:
        print("baseline prompt must be the frozen G5 prompt", file=sys.stderr)
        return 2
    if criteria["grade_prompt_version_target"] != WRITE_GRADE_PROMPT_VERSION_G6:
        print("G6 target prompt mismatch", file=sys.stderr)
        return 2
    for stem in (BASELINE_STEM, G6_STEM):
        out_path = ARTIFACTS_DIR / f"{stem}.json"
        if out_path.exists():
            print(f"refusing to overwrite first-attempt artifact {out_path}", file=sys.stderr)
            return 2
    baseline = _run_arm(BASELINE_STEM, WRITE_GRADE_PROMPT_VERSION, criteria)
    g6 = _run_arm(G6_STEM, WRITE_GRADE_PROMPT_VERSION_G6, criteria)
    if [row["complete_input_sha256"] for row in baseline["rows"]] != [
        row["complete_input_sha256"] for row in g6["rows"]
    ]:
        print("paired arms used different complete inputs", file=sys.stderr)
        return 1
    if baseline["model"] != g6["model"] or baseline["ollama_options"] != g6["ollama_options"]:
        print("paired arms used different model or options", file=sys.stderr)
        return 1
    print(
        "paired comparison recorded: "
        f"{BASELINE_STEM} ({baseline['grade_prompt_version']}) vs "
        f"{G6_STEM} ({g6['grade_prompt_version']})"
    )
    if not baseline["ok"] or not g6["ok"]:
        print("PAIR FAIL: one or more grades were not clean completions", file=sys.stderr)
        return 1
    print("PAIR recorded first-attempt completions on frozen inputs; not a quality pass")
    return 0


if __name__ == "__main__":
    sys.exit(main())
