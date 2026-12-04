#!/usr/bin/env python3
"""CLI runner for live Legaldoomscrolling Write evals against the local Ollama model.

Corpus isolation: outline sources for this runner are only
  none | bundled | pair
Never consult ~/.legaldoomscrolling/private_outlines or regenerated user caches.
Generation uses outline_source=bundled (repo default_outlines/*.txt only).
Scoring uses the same bundled text, passed in explicitly — never user cache.

Examples:
    python3 scripts/run_live_evals.py
    python3 scripts/run_live_evals.py --limit 5
    python3 scripts/run_live_evals.py --all
    python3 scripts/run_live_evals.py --area Contracts
    python3 scripts/run_live_evals.py --outline-source pair
    python3 scripts/run_live_evals.py --all --json-out evals/artifacts/run.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import default_outlines as _do
from evals.model_identity import inspect_installed_model
from evals.scoring import score_generated_answer, summarize_scores
from irac_engine import (
    EVAL_PROMPT_VERSION,
    MODEL_NAME,
    _OLLAMA_OPTIONS,
    generate_irreac_recorded,
)

# Re-export for offline tests that call runner.summarize_scores.
__all__ = [
    "main",
    "summarize_scores",
    "DEFAULT_LIMIT",
    "FIXTURES_PATH",
    "inspect_installed_model",
]

FIXTURES_PATH = ROOT / "evals" / "fixtures.json"
ARTIFACTS_DIR = ROOT / "evals" / "artifacts"
DEFAULT_LIMIT = 5
OUTLINE_CHOICES = ("none", "bundled", "pair")
CLEAN_DONE_REASONS = {"", "stop", "done"}


def _load_fixtures():
    with FIXTURES_PATH.open(encoding="utf-8") as f:
        return json.load(f)["fixtures"]


def _select_fixtures(fixtures, args):
    if args.area:
        fixtures = [fx for fx in fixtures if fx.get("area") == args.area]
    if not args.all:
        fixtures = fixtures[: args.limit]
    return fixtures


def _sha256_text(text: str) -> str:
    return hashlib.sha256((text or "").encode()).hexdigest()


def _fixture_hash(fixtures) -> str:
    blob = json.dumps(fixtures, sort_keys=True, ensure_ascii=False).encode()
    return hashlib.sha256(blob).hexdigest()


def _outline_corpus_hash(areas) -> str:
    parts = []
    for area in sorted(set(areas)):
        parts.append(area)
        parts.append(_do.load_bundled(area) or "")
    return hashlib.sha256("\n".join(parts).encode()).hexdigest()


def _modelfile_sha256() -> str:
    path = ROOT / "Modelfile"
    if not path.exists():
        return ""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _setup_modelfile_sha_recorded() -> str:
    p = ARTIFACTS_DIR / "last-setup-modelfile.sha256"
    if not p.exists():
        return ""
    return p.read_text(encoding="utf-8").strip()


def _print_table(scores, args):
    if args.format == "markdown":
        print("| fixture | area | src | pass | clean | issue | rule | failures |")
        print("|---|---|---|---|---|---|---|---|")
    else:
        print(
            f"{'fixture':28} {'area':18} {'src':8} {'pass':5} {'clean':5} "
            f"{'issue':6} {'rule':6}  failures"
        )

    for s in scores:
        fx_id = s.get("fixture_id", "")
        area = s.get("area", "")
        src = s.get("outline_source", "")
        passed = "✓" if s.get("passed") else "✗"
        clean = "✓" if s.get("clean_completion") else "✗"
        issue = f"{s.get('issue_score', 0):.2f}"
        rule = f"{s.get('rule_score', 0):.2f}"
        failures = "; ".join(s.get("failure_reasons", [])) or "-"
        if args.format == "markdown":
            print(
                f"| {fx_id} | {area} | {src} | {passed} | {clean} | "
                f"{issue} | {rule} | {failures} |"
            )
        else:
            print(
                f"{fx_id:28} {area:18} {src:8} {passed:5} {clean:5} "
                f"{issue:6} {rule:6}  {failures}"
            )


def _print_summary(summary):
    print()
    print(
        f"Summary: {summary['passed']}/{summary['total']} passed "
        f"({summary['pass_rate']:.0%}) — "
        f"avg issue {summary['avg_issue_score']:.2f}, "
        f"avg rule {summary['avg_rule_score']:.2f}"
    )
    if summary.get("clean_rate") is not None:
        print(
            f"Clean completions: {summary.get('clean_completions', 0)}/"
            f"{summary['total']} ({summary['clean_rate']:.0%})"
        )
    if summary.get("by_area"):
        print("By area:")
        for area, bucket in sorted(summary["by_area"].items()):
            print(f"  {area:22} {bucket['passed']:3}/{bucket['total']:3} passed")
    if summary.get("by_outline_source"):
        print("By outline source:")
        for src, bucket in sorted(summary["by_outline_source"].items()):
            print(
                f"  {src:8} {bucket['passed']:3}/{bucket['total']:3} passed "
                f"(clean {bucket.get('clean', 0)})"
            )


def _log_admission(fx: dict, outline_source: str, meta: dict) -> None:
    """Print per-call token admission and Ollama prompt metrics to stderr."""
    adm = meta.get("admission") or {}
    print(
        "[admission] "
        f"fixture={fx.get('id')} source={outline_source} "
        f"rejected={adm.get('rejected')} trimmed={adm.get('excerpts_trimmed')} "
        f"est_prompt={adm.get('estimated_prompt_tokens')} "
        f"prompt_eval={meta.get('prompt_eval_count')} "
        f"cached={meta.get('prompt_eval_cached_count')} "
        f"eval={meta.get('eval_count')} "
        f"possible_truncation={meta.get('possible_input_truncation')} "
        f"hit_ctx={meta.get('hit_context_ceiling')}",
        file=sys.stderr,
    )


def _sources_for_run(outline_source: str, fixture_index: int) -> list[str]:
    if outline_source == "pair":
        if fixture_index % 2 == 0:
            return ["none", "bundled"]
        return ["bundled", "none"]
    return [outline_source]


def _error_score(fx: dict, outline_source: str, exc: Exception, first_call: bool = False) -> dict:
    return {
        "fixture_id": fx.get("id", ""),
        "area": fx.get("area", ""),
        "outline_source": outline_source,
        "required_sections_ok": False,
        "issue_hits": 0,
        "issue_total": len(fx.get("expected_issues", [])),
        "rule_hits": 0,
        "rule_total": len(fx.get("expected_rules", [])),
        "issue_score": 0.0,
        "rule_score": 0.0,
        "outline_quote_violation": False,
        "citation_warning_count": 0,
        "passed": False,
        "clean_completion": False,
        "parse_repaired": False,
        "first_call": first_call,
        "failure_reasons": [f"generation error: {exc}"],
        "error": str(exc),
        "raw_response": "",
    }


def _fail_unclean_row(score: dict, meta: dict) -> None:
    """Unclean completions must fail the individual row, not only the process."""
    reasons = list(score.get("failure_reasons") or [])
    admission = meta.get("admission") or {}
    if admission.get("rejected"):
        reasons.append("admission rejected: input exceeds context budget")
    elif not meta.get("parse_ok"):
        reasons.append("unparseable JSON")
    if meta.get("parse_repaired"):
        reasons.append("repaired JSON (not a clean completion)")
    done = str(meta.get("done_reason") or "")
    if done == "length":
        reasons.append("incomplete completion: done_reason=length")
    elif done and done not in CLEAN_DONE_REASONS:
        reasons.append(f"incomplete completion: done_reason={done}")
    if not meta.get("clean_completion") and not any(
        r.startswith("incomplete") or r.startswith("unparseable") or r.startswith("repaired")
        or r.startswith("admission")
        for r in reasons
    ):
        reasons.append("incomplete completion")
    seen = set()
    deduped = []
    for r in reasons:
        if r not in seen:
            seen.add(r)
            deduped.append(r)
    if not meta.get("clean_completion"):
        score["passed"] = False
        score["failure_reasons"] = deduped


def _run_one(fx: dict, outline_source: str, first_call: bool, timeout: float) -> dict:
    wall_started = time.perf_counter()
    result, meta = generate_irreac_recorded(
        facts=fx["facts"],
        area=fx["area"],
        outline_source=outline_source,
        format_mode=fx.get("format_mode", "IRREAC"),
        timeout=timeout,
    )
    wall_s = round(time.perf_counter() - wall_started, 3)
    outline_text = _do.load_bundled(fx["area"]) or ""
    score = score_generated_answer(result, fx, outline_text=outline_text)
    _fail_unclean_row(score, meta)
    _log_admission(fx, outline_source, meta)
    raw = meta.get("raw_response") or ""
    excerpt = meta.get("outline_excerpt") or ""
    score.update(
        {
            "outline_source": outline_source,
            "outline_source_effective": meta.get("outline_source_effective"),
            "outline_excerpt": excerpt,
            "outline_excerpt_chars": meta.get("outline_excerpt_chars"),
            "outline_excerpt_sha256": meta.get("outline_excerpt_sha256") or _sha256_text(excerpt),
            "prompt_chars": meta.get("prompt_chars"),
            "prompt_sha256": meta.get("prompt_sha256"),
            "prompt_version": meta.get("prompt_version"),
            "effective_options": meta.get("effective_options"),
            "done_reason": meta.get("done_reason"),
            "prompt_eval_count": meta.get("prompt_eval_count"),
            "prompt_eval_cached_count": meta.get("prompt_eval_cached_count"),
            "eval_count": meta.get("eval_count"),
            "total_duration_ns": meta.get("total_duration_ns"),
            "load_duration_ns": meta.get("load_duration_ns"),
            "parse_ok": meta.get("parse_ok"),
            "parse_repaired": meta.get("parse_repaired"),
            "parse_partial": meta.get("parse_partial"),
            "parse_error": meta.get("parse_error"),
            "clean_completion": bool(meta.get("clean_completion")),
            "first_call": first_call,
            "admission": meta.get("admission") or {},
            "possible_input_truncation": bool(meta.get("possible_input_truncation")),
            "hit_context_ceiling": bool(meta.get("hit_context_ceiling")),
            "wall_seconds": wall_s,
            "raw_response": raw,
            "raw_response_sha256": _sha256_text(raw),
            "result": {
                "issue": result.issue,
                "rule_statement": result.rule_statement,
                "rule_exploration": result.rule_exploration,
                "application": result.application,
                "conclusion": result.conclusion,
                "tips": result.tips,
            },
        }
    )
    return score


def _enrich_summary(scores: list[dict], summary: dict) -> dict:
    clean_n = sum(1 for s in scores if s.get("clean_completion"))
    summary = dict(summary)
    summary["clean_completions"] = clean_n
    summary["clean_rate"] = round(clean_n / len(scores), 2) if scores else 0.0
    by_src: dict[str, dict[str, int]] = {}
    for s in scores:
        src = s.get("outline_source", "unknown")
        bucket = by_src.setdefault(src, {"total": 0, "passed": 0, "failed": 0, "clean": 0})
        bucket["total"] += 1
        if s.get("passed"):
            bucket["passed"] += 1
        else:
            bucket["failed"] += 1
        if s.get("clean_completion"):
            bucket["clean"] += 1
    summary["by_outline_source"] = by_src
    return summary


def main(argv=None):
    parser = argparse.ArgumentParser(
        description=(
            "Run live Legaldoomscrolling Write evals against the local Ollama model. "
            "Outline sources are corpus-isolated (none|bundled|pair)."
        ),
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=DEFAULT_LIMIT,
        help=f"Number of fixtures to run when --all is not set (default: {DEFAULT_LIMIT}).",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Run every selected fixture, ignoring --limit.",
    )
    parser.add_argument(
        "--area",
        type=str,
        default="",
        help="Filter fixtures to one area of law (e.g., 'Contracts').",
    )
    parser.add_argument(
        "--outline-source",
        choices=OUTLINE_CHOICES,
        default="none",
        help=(
            "Outline injection for eval: none (baseline), bundled (repo pack only), "
            "or pair (both, alternating order). Never uses private outlines."
        ),
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=180.0,
        help="Per-call Ollama timeout in seconds (default: 180).",
    )
    parser.add_argument(
        "--format",
        choices=["table", "markdown"],
        default="table",
        help="Output format (default: table).",
    )
    parser.add_argument(
        "--json-out",
        type=str,
        default="",
        help="Write full scores + summary to this JSON file.",
    )
    args = parser.parse_args(argv)

    fixtures = _load_fixtures()
    selected = _select_fixtures(fixtures, args)

    if not selected:
        print("No fixtures matched the request.", file=sys.stderr)
        return 1

    fixture_hash = _fixture_hash(selected)
    outline_hash = _outline_corpus_hash(fx.get("area", "") for fx in selected)
    model_identity = inspect_installed_model(MODEL_NAME)
    effective_options = {**_OLLAMA_OPTIONS, "timeout": args.timeout, "format": "json"}
    run_meta = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "model": MODEL_NAME,
        "model_identity": model_identity,
        "prompt_version": EVAL_PROMPT_VERSION,
        "outline_source": args.outline_source,
        "fixture_hash": fixture_hash,
        "outline_corpus_hash": outline_hash,
        "corpus_hash": hashlib.sha256(
            f"{fixture_hash}\n{outline_hash}".encode()
        ).hexdigest(),
        "fixture_count": len(selected),
        "modelfile_sha256": _modelfile_sha256(),
        "setup_modelfile_sha256": _setup_modelfile_sha_recorded(),
        "effective_options": effective_options,
    }

    scores = []
    call_index = 0
    for fx_i, fx in enumerate(selected):
        for src in _sources_for_run(args.outline_source, fx_i):
            first_call = call_index == 0
            call_index += 1
            try:
                score = _run_one(fx, src, first_call=first_call, timeout=args.timeout)
            except Exception as exc:
                score = _error_score(fx, src, exc, first_call=first_call)
            scores.append(score)

    _print_table(scores, args)
    summary = _enrich_summary(scores, summarize_scores(scores))
    _print_summary(summary)

    if args.json_out:
        out_path = Path(args.json_out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(
            json.dumps(
                {"run": run_meta, "scores": scores, "summary": summary},
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        print(f"\nWrote JSON report to {out_path}")

    if summary.get("failed", 0) != 0:
        return 1
    if summary.get("clean_completions", 0) != summary.get("total", 0):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
