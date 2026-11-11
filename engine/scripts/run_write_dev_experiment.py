#!/usr/bin/env python3
"""First-attempt grades for a named development experiment.

Does not overwrite Family/MPT six-case pilots or G1 artifacts.
Does not load holdout. Retries are not performed.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from evals.write_grade import WRITE_GRADE_PROMPT_VERSION
from irac_engine import MODEL_NAME
from scripts.run_write_grade_pilot import ARTIFACTS_DIR, run_case

EXPERIMENTS: dict[str, dict] = {
    "g2": {
        "artifact": "g2-dev-first-attempt.json",
        "cases": (
            ("contracts_mailbox.json", "student_strong"),
            ("contracts_mailbox.json", "student_alternative"),
            ("torts_battery_long.json", "student_strong"),
            ("mpt_linden.json", "student_alternative"),
        ),
        "note": (
            "G2 first-attempt on reviewed development cases. Holdout was not loaded. "
            "Clean completion and regression flags are not tutoring quality. "
            "Hosted Write is unchanged."
        ),
    },
    "g3": {
        "artifact": "g3-dev-first-attempt.json",
        "cases": (
            ("contracts_mailbox.json", "student_strong"),
            ("contracts_mailbox.json", "student_alternative"),
            ("torts_battery_long.json", "student_strong"),
            ("mpt_linden.json", "student_alternative"),
        ),
        "note": (
            "G3 first-attempt. Holdout was not loaded. "
            "Clean completion and regression flags are not tutoring quality. "
            "Hosted Write is unchanged."
        ),
    },
    "g4": {
        "artifact": "g4-dev-first-attempt.json",
        "cases": (
            ("contracts_mailbox.json", "student_strong"),
            ("contracts_mailbox.json", "student_alternative"),
            ("torts_battery_long.json", "student_strong"),
            ("mpt_linden.json", "student_alternative"),
            ("contracts_mailbox.json", "student_weak"),
            ("family_layers.json", "student_weak"),
            ("crim_larceny.json", "student_weak"),
            ("crim_larceny.json", "student_strong"),
        ),
        "note": (
            "G4 first-attempt. First four rows compare to G3 on the same inputs. "
            "Remaining rows are missing-reasoning controls and fresh wording. "
            "Holdout was not loaded. Hosted Write is unchanged."
        ),
    },
    "g5": {
        "artifact": "g5-dev-first-attempt.json",
        "cases": (
            ("property_adverse.json", "student_paraphrase"),
            ("property_adverse.json", "student_missing_element"),
            ("property_adverse.json", "student_wrong_fact"),
            ("mpt_linden.json", "student_alternative"),
        ),
        "note": (
            "G5 first-attempt. Targeted missing-element, wrong-fact, and "
            "paraphrase cases plus the G4 MPT alternative. Holdout was not "
            "loaded. Hosted Write is unchanged. Clean completions are not "
            "tutoring quality."
        ),
    },
}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("experiment", choices=sorted(EXPERIMENTS))
    args = parser.parse_args(argv)
    spec = EXPERIMENTS[args.experiment]
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    out_path = ARTIFACTS_DIR / spec["artifact"]
    if out_path.exists():
        print(
            f"refusing to overwrite first-attempt artifact {out_path}",
            file=sys.stderr,
        )
        return 2
    started = time.perf_counter()
    rows: list[dict] = []
    for index, (fixture_name, student_key) in enumerate(spec["cases"]):
        row = run_case(fixture_name, student_key)
        row["first_call"] = index == 0
        rows.append(row)
        status = "OK" if row["ok"] else "FAIL"
        flags = len(row.get("claim_audit", {}).get("regression_flags") or [])
        print(
            f"{status} flags={flags} unreviewed={row.get('claim_audit', {}).get('unreviewed')} "
            f"{row['id']} {student_key} letter={row['letter'] or '-'} "
            f"done={row['meta'].get('done_reason') or '-'} "
            f"{row['meta'].get('elapsed_s')}s "
            f"prompt={row['meta'].get('grade_prompt_version')}",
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
        "experiment": args.experiment,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "model": MODEL_NAME,
        "grade_prompt_version": WRITE_GRADE_PROMPT_VERSION,
        "evaluator_version": (rows[0].get("claim_audit") or {}).get("evaluator_version") if rows else "",
        "elapsed_s": elapsed_s,
        "retries": 0,
        "first_attempt_clean_completions": f"{clean_n}/{len(rows)}",
        "clean_completions": f"{clean_n}/{len(rows)}",
        "regression_flags": flag_n,
        "unreviewed_spans": unreviewed_n,
        "note": spec["note"],
        "rows": rows,
    }
    out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {out_path}")
    print(f"first_attempt_clean_completions {payload['first_attempt_clean_completions']} in {elapsed_s}s")
    print(f"regression_flags {payload['regression_flags']} unreviewed_spans {payload['unreviewed_spans']}")
    if not payload["ok"]:
        print(f"{args.experiment} FAIL: one or more grades were not clean completions", file=sys.stderr)
        return 1
    print(f"{args.experiment} first-attempt clean completions on the selected development cases")
    return 0


if __name__ == "__main__":
    sys.exit(main())
