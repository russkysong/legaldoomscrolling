#!/usr/bin/env python3
"""Immutable Legaldoomscrolling quality metric for the autoresearch ratchet.

Agents must not edit this file. Wraps scripts/regression-gate.mjs
(npm test + lint:bundles). Do not add live Workers AI or prod e2e here.
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TIMEOUT_SEC = 600


def run(cmd: list[str]) -> tuple[int, str]:
    try:
        result = subprocess.run(
            cmd,
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=TIMEOUT_SEC,
        )
        return result.returncode, f"{result.stdout}{result.stderr}"
    except subprocess.TimeoutExpired:
        return 1, "EVAL_TIMEOUT\n"


def gate_failures(out: str, status: int) -> int:
    if "EVAL_TIMEOUT" in out:
        return 1
    match = re.search(r"LDS gate: \d+ passed, (\d+) failed", out)
    if match:
        return int(match.group(1))
    if status == 0:
        return 0
    return 1


def main() -> int:
    status, out = run(["node", "scripts/regression-gate.mjs"])
    tests_failed = gate_failures(out, status)
    val_score = 1000 * tests_failed
    print("---")
    print(f"val_score:          {val_score:.6f}")
    print(f"tests_failed:       {tests_failed}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
