#!/usr/bin/env python3
"""Immutable Legaldoomscrolling Write quality metric for the autoresearch ratchet.

Agents must not edit this file. Wraps `pytest tests/` only.
Do not add live Ollama / Write G6–G7 evals here.
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TIMEOUT_SEC = 600


def python_bin() -> str:
    venv = ROOT / ".venv" / "bin" / "python"
    return str(venv) if venv.exists() else sys.executable


def pytest_failures(out: str, status: int) -> int:
    if "EVAL_TIMEOUT" in out:
        return 1
    if status == 0:
        return 0
    failed_match = re.search(r"(\d+) failed", out)
    error_match = re.search(r"(\d+) error", out)
    failed = int(failed_match.group(1)) if failed_match else 0
    errors = int(error_match.group(1)) if error_match else 0
    total = failed + errors
    if status != 0 and total == 0:
        return 1
    return total


def main() -> int:
    env = os.environ.copy()
    env.pop("IRAC_LIVE_EVAL", None)
    try:
        result = subprocess.run(
            [python_bin(), "-m", "pytest", "tests/", "-q", "--tb=no"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=TIMEOUT_SEC,
            env=env,
        )
        out = f"{result.stdout}{result.stderr}"
        status = result.returncode
    except subprocess.TimeoutExpired:
        out = "EVAL_TIMEOUT\n"
        status = 1

    tests_failed = pytest_failures(out, status)
    val_score = 1000 * tests_failed
    print("---")
    print(f"val_score:          {val_score:.6f}")
    print(f"tests_failed:       {tests_failed}")
    if "EVAL_TIMEOUT" in out:
        print("eval_timeout:       1")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
