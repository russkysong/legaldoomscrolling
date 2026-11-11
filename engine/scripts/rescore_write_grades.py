#!/usr/bin/env python3
"""Rescore saved Write-grade artifacts with the current evaluator version.

Does not call Ollama. Does not modify original artifacts. Evaluator changes
must not be reported as model improvement.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from evals.write_claim_audit import EVALUATOR_VERSION, audit_fixture_feedback
from evals.write_historical_inputs import HistoricalInputError, resolve_fixture_payload

DEFAULT_INPUTS = (
    ROOT / "evals" / "artifacts" / "write-grade-pilot-before-quality.json",
    ROOT / "evals" / "artifacts" / "write-grade-pilot.json",
    ROOT / "evals" / "artifacts" / "g1-dev-first-attempt.json",
    ROOT / "evals" / "artifacts" / "g2-dev-first-attempt.json",
    ROOT / "evals" / "artifacts" / "g3-dev-first-attempt.json",
    ROOT / "evals" / "artifacts" / "g4-dev-first-attempt.json",
    ROOT / "evals" / "artifacts" / "g5-dev-first-attempt.json",
)
SCORED_DIR = ROOT / "evals" / "artifacts" / "scored"


def rescore_payload(payload: dict, *, source_path: Path | None = None) -> dict:
    stem = source_path.stem if source_path is not None else ""
    rows = []
    historical_errors: list[str] = []
    for row in payload.get("rows") or []:
        fixture = row.get("fixture")
        student_key = row.get("student_key")
        feedback = row.get("feedback") or {}
        if not fixture or not student_key:
            scored = {"error": "missing fixture or student_key"}
        else:
            try:
                resolved = resolve_fixture_payload(stem, fixture)
                scored = audit_fixture_feedback(
                    fixture,
                    student_key,
                    feedback,
                    fixture_payload=resolved["payload"],
                    fixture_path=resolved["path"],
                )
                scored["fixture_binding"] = resolved["source"]
            except HistoricalInputError as exc:
                historical_errors.append(str(exc))
                scored = {
                    "error": str(exc),
                    "regression_flags": [],
                    "unreviewed": 0,
                }
        next_row = dict(row)
        next_row["claim_audit"] = scored
        rows.append(next_row)
    flags = sum(len(r.get("claim_audit", {}).get("regression_flags") or []) for r in rows)
    unreviewed = sum(int(r.get("claim_audit", {}).get("unreviewed") or 0) for r in rows)
    return {
        "source_ok": payload.get("ok"),
        "rescored_at": datetime.now(timezone.utc).isoformat(),
        "evaluator_version": EVALUATOR_VERSION,
        "artifact_stem": stem,
        "original_timestamp": payload.get("timestamp"),
        "original_elapsed_s": payload.get("elapsed_s"),
        "original_clean_completions": payload.get("first_attempt_clean_completions")
        or payload.get("clean_completions"),
        "retries": payload.get("retries", 0),
        "regression_flags": flags,
        "unreviewed_spans": unreviewed,
        "quality_verdict": None,
        "historical_input_errors": historical_errors,
        "note": (
            "Rescore only. Same evaluator version must be used on every artifact "
            "compared. Historical rows bind to archived complete inputs and hashes. "
            "Regression flags are not tutoring quality."
        ),
        "rows": rows,
    }


def rescore_file(src: Path, dest: Path) -> dict:
    payload = json.loads(src.read_text(encoding="utf-8"))
    scored = rescore_payload(payload, source_path=src)
    scored["source_path"] = str(src)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(scored, indent=2, ensure_ascii=False), encoding="utf-8")
    return scored


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("inputs", nargs="*", type=Path)
    args = parser.parse_args(argv)
    inputs = list(args.inputs) or [p for p in DEFAULT_INPUTS if p.exists()]
    if not inputs:
        print("no artifacts to rescore", file=sys.stderr)
        return 1
    for src in inputs:
        dest = SCORED_DIR / f"{src.stem}.{EVALUATOR_VERSION}.json"
        scored = rescore_file(src, dest)
        errors = scored.get("historical_input_errors") or []
        print(
            f"{src.name} -> {dest.name} flags={scored['regression_flags']} "
            f"unreviewed={scored['unreviewed_spans']}"
        )
        if errors:
            print("historical input binding failed:", file=sys.stderr)
            for item in errors:
                print(f"  {item}", file=sys.stderr)
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
