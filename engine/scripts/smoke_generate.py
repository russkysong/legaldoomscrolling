#!/usr/bin/env python3
"""One-shot JSON generate smoke for Phase 0 setup verification.

Writes a reproducible artifact under evals/artifacts/. Requires a running
Ollama daemon and an installed `irac-coach` model (`bash setup.sh`).

Success requires a clean completion: schema-valid JSON without repair,
nonempty required IRAC sections, and done_reason in {stop, done, ""}.
Empty `{}` and length-stopped responses are failures.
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

from irac_engine import (
    EVAL_PROMPT_VERSION,
    MODEL_NAME,
    generate_irreac_recorded,
    required_sections_nonempty,
)

ARTIFACTS_DIR = ROOT / "evals" / "artifacts"
SMOKE_FACTS = (
    "Buyer emailed Seller offering $500 for a used bicycle. Seller replied "
    "'I accept' the same day. Buyer never paid. Is there a contract?"
)
SMOKE_AREA = "Contracts"


def smoke_ok(result, meta: dict) -> tuple[bool, str]:
    if not meta.get("clean_completion"):
        done = meta.get("done_reason") or ""
        if done == "length":
            return False, "incomplete completion: done_reason=length"
        if meta.get("parse_repaired"):
            return False, "JSON required repair; not a clean completion"
        if not meta.get("parse_ok"):
            return False, f"parse failed — {meta.get('parse_error') or 'unknown'}"
        return False, "not a clean completion"
    if not required_sections_nonempty(result):
        return False, "missing required sections"
    return True, ""


def main(argv: list[str] | None = None) -> int:
    del argv  # reserved for future flags
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    result = None
    meta: dict = {}
    try:
        result, meta = generate_irreac_recorded(
            facts=SMOKE_FACTS,
            area=SMOKE_AREA,
            outline_source="none",
            format_mode="IRREAC",
            timeout=180.0,
        )
    except Exception as exc:
        print(f"SMOKE FAIL: {exc}", file=sys.stderr)
        return 1

    elapsed_s = round(time.perf_counter() - started, 3)
    ok, reason = smoke_ok(result, meta)
    payload = {
        "ok": ok,
        "fail_reason": reason,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "model": MODEL_NAME,
        "prompt_version": EVAL_PROMPT_VERSION,
        "area": SMOKE_AREA,
        "facts_sha256": hashlib.sha256(SMOKE_FACTS.encode()).hexdigest(),
        "elapsed_s": elapsed_s,
        "meta": {
            k: v
            for k, v in meta.items()
            if k not in {"outline_excerpt", "raw_response"}
        },
        "raw_response": meta.get("raw_response") or "",
        "raw_response_sha256": hashlib.sha256(
            (meta.get("raw_response") or "").encode()
        ).hexdigest(),
        "result": {
            "issue": result.issue,
            "rule_statement": result.rule_statement,
            "rule_exploration": result.rule_exploration,
            "application": result.application,
            "conclusion": result.conclusion,
            "tips": result.tips,
        },
    }
    out_path = ARTIFACTS_DIR / "last-smoke-generate.json"
    out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    if not ok:
        print(f"SMOKE FAIL: {reason}", file=sys.stderr)
        print(f"Wrote {out_path}")
        return 1

    print(f"SMOKE OK: clean completion in {elapsed_s}s")
    print(f"Wrote {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
