"""Pure, offline scoring helpers for Legaldoomscrolling Write live evals.

No Ollama imports here. This module compares a generated IRRAC-style answer
against an eval fixture and returns a deterministic score dict.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# Small English stopword set. We only strip these when comparing significant
# terms; legal keywords like "offer", "acceptance", "takings" are preserved.
_STOPWORDS = {
    "the", "a", "an", "is", "are", "was", "were", "be", "been", "being",
    "to", "of", "and", "or", "in", "on", "at", "for", "with", "by", "from",
    "as", "that", "this", "it", "its", "if", "whether", "did", "do", "does",
    "can", "could", "would", "should", "will", "shall", "may", "might",
    "must", "have", "has", "had", "not", "no", "than", "then", "so", "such",
    "any", "all", "each", "every", "one", "two", "three", "when", "where",
    "who", "what", "which", "how", "there", "here", "was", "were",
}

# Tunable pass threshold. A fixture passes when all of these hold.
DEFAULT_PASS_THRESHOLD = {
    "required_sections_ok": True,
    "min_issue_score": 0.50,
    "min_rule_score": 0.50,
    "no_outline_quote_violation": True,
}

# Minimum exact outline line length that counts as a verbatim-quote violation.
_OUTLINE_QUOTE_THRESHOLD = 60


def normalize_text(text: str) -> str:
    """Lowercase, strip punctuation, collapse whitespace."""
    text = (text or "").lower()
    text = re.sub(r"[^\w\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _significant_terms(text: str) -> set[str]:
    """Return normalized terms that are not stopwords and longer than one char."""
    return {
        t
        for t in normalize_text(text).split()
        if t not in _STOPWORDS and len(t) > 1
    }


def keyword_hit(text: str, expected: str) -> bool:
    """Return True if the significant words in `expected` appear in `text`.

    Falls back to normalized substring matching if `expected` has no
    significant words (e.g., it is only stopwords/punctuation).
    """
    expected_terms = _significant_terms(expected)
    if not expected_terms:
        return normalize_text(expected) in normalize_text(text)
    text_terms = _significant_terms(text)
    return expected_terms <= text_terms


def _result_as_dict(result: Any) -> dict[str, Any]:
    """Normalize IRRACOutput / dict / SimpleNamespace into a plain dict."""
    if isinstance(result, dict):
        return result
    return {k: getattr(result, k, "") for k in (
        "issue", "rule_statement", "rule_exploration", "application",
        "conclusion", "tips",
    )}


def _combined_text(result: Any) -> str:
    """Concatenate the main IRAC/IRREAC sections for coverage checks."""
    d = _result_as_dict(result)
    parts = [d.get(k, "") for k in (
        "issue", "rule_statement", "rule_exploration", "application", "conclusion",
    )]
    return "\n".join(str(p) for p in parts)


def _outline_quote_violation(text: str, outline_text: str) -> bool:
    """Detect 60+ character exact lines copied from the provided eval corpus.

    Callers must pass the isolated evaluation outline text. This function
    never reads ~/.legaldoomscrolling caches.
    """
    if not outline_text:
        return False
    outline_lines = [
        line.strip()
        for line in outline_text.splitlines()
        if len(line.strip()) >= _OUTLINE_QUOTE_THRESHOLD
    ]
    for line in outline_lines:
        if line in text:
            return True
    return False


def _citation_warning_count(text: str) -> int:
    """Conservative heuristic for possibly invented case citations.

    Counts case-name patterns like "Smith v. Jones" or "Acme Corp. v. Beta".
    Well-known public cases match the same pattern, so this is only a warning
    count, not a pass/fail signal.
    """
    invented_case = re.findall(
        r"\b[A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)*\s+v\.\s+[A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)*\b",
        text,
    )
    return len(invented_case)


def score_generated_answer(result: Any, fixture: dict, outline_text: str = "") -> dict:
    """Score one generated answer against one eval fixture.

    Returns a deterministic dict. No model calls. The `result` argument may be
    an IRRACOutput, a dict, or any object with issue/rule_statement/etc attrs.

    `outline_text` is the isolated evaluation corpus for verbatim-quote
    checks. Do not pass user-cache outlines. Empty text skips the quote check.
    """
    area = fixture.get("area", "Contracts")
    d = _result_as_dict(result)
    text = _combined_text(result)

    required_sections_ok = all(
        str(d.get(k, "")).strip() for k in ("issue", "rule_statement", "application", "conclusion")
    )

    expected_issues = fixture.get("expected_issues", []) or []
    expected_rules = fixture.get("expected_rules", []) or []

    issue_hits = sum(1 for issue in expected_issues if keyword_hit(text, issue))
    rule_hits = sum(1 for rule in expected_rules if keyword_hit(text, rule))
    issue_total = len(expected_issues)
    rule_total = len(expected_rules)

    issue_score = issue_hits / issue_total if issue_total else 0.0
    rule_score = rule_hits / rule_total if rule_total else 0.0

    outline_quote_violation = _outline_quote_violation(text, outline_text)
    citation_warning_count = _citation_warning_count(text)

    threshold = DEFAULT_PASS_THRESHOLD
    failure_reasons: list[str] = []
    if not required_sections_ok:
        failure_reasons.append("missing required sections")
    if issue_score < threshold["min_issue_score"]:
        failure_reasons.append(
            f"issue coverage {issue_score:.2f} < {threshold['min_issue_score']}"
        )
    if rule_score < threshold["min_rule_score"]:
        failure_reasons.append(
            f"rule coverage {rule_score:.2f} < {threshold['min_rule_score']}"
        )
    if outline_quote_violation:
        failure_reasons.append("verbatim outline quote detected")

    passed = not failure_reasons

    return {
        "fixture_id": fixture.get("id", ""),
        "area": area,
        "required_sections_ok": required_sections_ok,
        "issue_hits": issue_hits,
        "issue_total": issue_total,
        "rule_hits": rule_hits,
        "rule_total": rule_total,
        "issue_score": round(issue_score, 2),
        "rule_score": round(rule_score, 2),
        "outline_quote_violation": outline_quote_violation,
        "citation_warning_count": citation_warning_count,
        "passed": passed,
        "failure_reasons": failure_reasons,
    }


def summarize_scores(scores: list[dict]) -> dict:
    """Aggregate a list of score dicts into a compact summary."""
    total = len(scores)
    passed = sum(1 for s in scores if s.get("passed"))
    failed = total - passed

    issue_scores = [s["issue_score"] for s in scores if "issue_score" in s]
    rule_scores = [s["rule_score"] for s in scores if "rule_score" in s]

    by_area: dict[str, dict[str, int]] = {}
    for s in scores:
        area = s.get("area", "Unknown")
        bucket = by_area.setdefault(area, {"total": 0, "passed": 0, "failed": 0})
        bucket["total"] += 1
        if s.get("passed"):
            bucket["passed"] += 1
        else:
            bucket["failed"] += 1

    return {
        "total": total,
        "passed": passed,
        "failed": failed,
        "pass_rate": round(passed / total, 2) if total else 0.0,
        "avg_issue_score": round(sum(issue_scores) / len(issue_scores), 2) if issue_scores else 0.0,
        "avg_rule_score": round(sum(rule_scores) / len(rule_scores), 2) if rule_scores else 0.0,
        "by_area": by_area,
    }
