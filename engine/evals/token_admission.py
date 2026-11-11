"""Budget generate prompts against num_ctx before calling Ollama.

Admission never truncates facts. Outline excerpts are dropped only as complete
rule units (markdown `##` sections). If facts plus the system prompt, chat
template, output reserve, and margin still exceed `num_ctx`, the call is
rejected instead of silently clipping the hypo.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Callable

REPO_ROOT = Path(__file__).resolve().parent.parent
MODELFILE_PATH = REPO_ROOT / "Modelfile"

CHARS_PER_TOKEN = 3
DEFAULT_NUM_CTX = 4096
DEFAULT_NUM_PREDICT = 1536
DEFAULT_MARGIN_TOKENS = 64
DEFAULT_TEMPLATE_TOKENS = 48
TRUNCATION_RATIO = 0.5

_H2_RE = re.compile(r"^##\s+\S")
_SYSTEM_OPEN = 'SYSTEM """'


class TokenAdmissionError(Exception):
    """Facts/system/template do not fit after reserving output tokens."""

    def __init__(self, message: str, report: dict):
        super().__init__(message)
        self.report = report


def estimate_tokens(text: str) -> int:
    if not text:
        return 0
    return (len(text) + CHARS_PER_TOKEN - 1) // CHARS_PER_TOKEN


def extract_modelfile_system(modelfile_text: str) -> str:
    start = modelfile_text.find(_SYSTEM_OPEN)
    if start == -1:
        return ""
    start += len(_SYSTEM_OPEN)
    end = modelfile_text.find('"""', start)
    if end == -1:
        return modelfile_text[start:].strip()
    return modelfile_text[start:end].strip()


def parse_modelfile_num_ctx(modelfile_text: str, default: int = DEFAULT_NUM_CTX) -> int:
    for line in modelfile_text.splitlines():
        lower = line.lower()
        if "num_ctx" not in lower:
            continue
        parts = line.split()
        for token in reversed(parts):
            try:
                return int(token)
            except ValueError:
                continue
    return default


def load_repo_modelfile_system(path: Path | None = None) -> str:
    target = path or MODELFILE_PATH
    return extract_modelfile_system(target.read_text(encoding="utf-8"))


def load_repo_num_ctx(path: Path | None = None) -> int:
    target = path or MODELFILE_PATH
    return parse_modelfile_num_ctx(target.read_text(encoding="utf-8"))


def split_rule_units(text: str) -> list[str]:
    """Split on `##` headings. Preamble before the first `##` is its own unit."""
    if not (text or "").strip():
        return []
    sections: list[list[str]] = []
    current: list[str] = []
    for line in text.splitlines():
        if _H2_RE.match(line) and current:
            sections.append(current)
            current = []
        current.append(line)
    if current:
        sections.append(current)
    return ["\n".join(lines).strip() for lines in sections if "".join(lines).strip()]


def _join_units(units: list[str]) -> str:
    return "\n\n".join(unit for unit in units if unit.strip())


def admit(
    *,
    facts: str,
    excerpts: str,
    system: str,
    build_prompt: Callable[[str], str],
    num_ctx: int = DEFAULT_NUM_CTX,
    num_predict: int = DEFAULT_NUM_PREDICT,
    margin_tokens: int = DEFAULT_MARGIN_TOKENS,
    template_tokens: int = DEFAULT_TEMPLATE_TOKENS,
) -> dict:
    """Return an admission report. Raises TokenAdmissionError if facts cannot fit."""

    def budget_used(excerpts_text: str) -> int:
        prompt = build_prompt(excerpts_text)
        return (
            estimate_tokens(system)
            + template_tokens
            + estimate_tokens(prompt)
            + num_predict
            + margin_tokens
        )

    def report_for(admitted: str, *, rejected: bool, reason: str, trimmed: bool) -> dict:
        prompt = build_prompt(admitted) if not rejected else build_prompt("")
        user_tokens = estimate_tokens(prompt)
        system_tokens = estimate_tokens(system)
        estimated_prompt = system_tokens + template_tokens + user_tokens
        return {
            "num_ctx": num_ctx,
            "num_predict": num_predict,
            "margin_tokens": margin_tokens,
            "template_tokens": template_tokens,
            "estimated_system_tokens": estimate_tokens(system),
            "estimated_user_tokens": user_tokens,
            "estimated_prompt_tokens": estimated_prompt,
            "estimated_total_with_output": estimated_prompt + num_predict + margin_tokens,
            "excerpts_original_chars": len(excerpts or ""),
            "excerpts_admitted_chars": len(admitted),
            "excerpts_trimmed": trimmed,
            "rejected": rejected,
            "reason": reason,
            "admitted_excerpts": admitted,
        }

    empty_used = budget_used("")
    if empty_used > num_ctx:
        report = report_for(
            "",
            rejected=True,
            reason="facts overflow the context budget after reserving output tokens",
            trimmed=bool(excerpts),
        )
        raise TokenAdmissionError(report["reason"], report)

    original = excerpts or ""
    if budget_used(original) <= num_ctx:
        return report_for(original, rejected=False, reason="", trimmed=False)

    kept: list[str] = []
    for unit in split_rule_units(original):
        candidate = _join_units(kept + [unit])
        if budget_used(candidate) <= num_ctx:
            kept.append(unit)
            continue
        # Skip an oversized complete unit; never split it.
    admitted = _join_units(kept)
    return report_for(
        admitted,
        rejected=False,
        reason="excerpts trimmed to complete rule units",
        trimmed=True,
    )


def prompt_tokens_reported(
    prompt_eval_count: int | None,
    prompt_eval_cached_count: int | None,
) -> tuple[int, bool]:
    """Combine Ollama prompt metrics without assuming one cache convention.

    Docs describe `prompt_eval_count` as tokens in the prompt and
    `prompt_eval_cached_count` as how many of those were read from cache (a
    subset). If cached exceeds eval count, treat the fields as additive
    instead — some servers report only uncached eval tokens.
    """
    eval_n = int(prompt_eval_count or 0)
    if prompt_eval_cached_count is None:
        return eval_n, False
    cached = int(prompt_eval_cached_count)
    if cached <= eval_n:
        return eval_n, True
    return eval_n + cached, False


def possible_input_truncation(
    estimated_prompt_tokens: int,
    prompt_eval_count: int | None,
    prompt_eval_cached_count: int | None,
) -> bool:
    """Heuristic only. Tokenizer mismatch is not proof of discard."""
    reported, _subset = prompt_tokens_reported(
        prompt_eval_count, prompt_eval_cached_count
    )
    if not estimated_prompt_tokens or not reported:
        return False
    return reported < int(estimated_prompt_tokens * TRUNCATION_RATIO)
