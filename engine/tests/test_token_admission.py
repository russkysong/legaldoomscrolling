"""Phase 0b: token admission preserves facts and complete rule units."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from evals.token_admission import (
    TokenAdmissionError,
    admit,
    estimate_tokens,
    extract_modelfile_system,
    prompt_tokens_reported,
    possible_input_truncation,
    split_rule_units,
)


def test_estimate_tokens_is_conservative():
    assert estimate_tokens("") == 0
    assert estimate_tokens("abc") == 1
    assert estimate_tokens("abcdef") == 2


def test_extract_modelfile_system_reads_triple_quoted_block():
    text = 'FROM x\nSYSTEM """\nHello tutor.\n"""\nPARAMETER num_ctx 4096\n'
    assert extract_modelfile_system(text) == "Hello tutor."


def test_split_rule_units_keeps_preamble_and_h2_sections():
    text = (
        "# Contracts Outline\n\nSources: restatement\n\n"
        "## Offer\nOffer body stays whole.\n\n"
        "## Acceptance\nAcceptance body stays whole.\n"
    )
    units = split_rule_units(text)
    assert units[0].startswith("# Contracts Outline")
    assert "Sources: restatement" in units[0]
    assert units[1].startswith("## Offer")
    assert "Offer body stays whole." in units[1]
    assert units[2].startswith("## Acceptance")
    assert not any("[…truncated…]" in u for u in units)


def _build(facts: str):
    def build_prompt(excerpts: str) -> str:
        body = f"Facts:\n{facts}\n"
        if excerpts:
            body = f"Excerpts:\n{excerpts}\n" + body
        return body

    return build_prompt


def test_admit_never_truncates_facts():
    facts = "Alice offered Bob $200 cash only. Bob said he would pay by check."
    excerpts = "## Offer\nAn offer needs intent.\n\n## Acceptance\nAcceptance must match.\n"
    report = admit(
        facts=facts,
        excerpts=excerpts,
        system="You are a tutor.",
        build_prompt=_build(facts),
        num_ctx=4096,
        num_predict=1536,
        margin_tokens=64,
        template_tokens=48,
    )
    prompt = _build(facts)(report["admitted_excerpts"])
    assert facts in prompt
    assert report["rejected"] is False


def test_admit_trims_at_complete_rule_units():
    facts = "short facts"
    offer = "## Offer\n" + ("o" * 600)
    acceptance = "## Acceptance\n" + ("a" * 600)
    extras = "# Title\n\nPreamble.\n\n" + offer + "\n\n" + acceptance
    report = admit(
        facts=facts,
        excerpts=extras,
        system="sys",
        build_prompt=_build(facts),
        num_ctx=400,
        num_predict=100,
        margin_tokens=10,
        template_tokens=8,
    )
    admitted = report["admitted_excerpts"]
    assert report["excerpts_trimmed"] is True
    assert facts in _build(facts)(admitted)
    assert "[…truncated…]" not in admitted
    assert "## Offer" in admitted
    assert "o" * 600 in admitted
    assert "## Acceptance" not in admitted
    assert "a" * 600 not in admitted


def test_admit_skips_oversized_unit_and_keeps_later_complete_unit():
    facts = "short facts"
    huge = "## Huge\n" + ("h" * 2000)
    later = "## Later\n" + ("l" * 200)
    extras = "# Title\n\nPreamble.\n\n" + huge + "\n\n" + later
    report = admit(
        facts=facts,
        excerpts=extras,
        system="sys",
        build_prompt=_build(facts),
        num_ctx=400,
        num_predict=100,
        margin_tokens=10,
        template_tokens=8,
    )
    admitted = report["admitted_excerpts"]
    assert report["excerpts_trimmed"] is True
    assert "## Huge" not in admitted
    assert "## Later" in admitted
    assert "l" * 200 in admitted
    assert facts in _build(facts)(admitted)


def test_admit_drops_excerpts_rather_than_splitting_one_huge_unit():
    facts = "short facts"
    huge = "## Only Unit\n" + ("token " * 4000)
    report = admit(
        facts=facts,
        excerpts=huge,
        system="sys",
        build_prompt=_build(facts),
        num_ctx=800,
        num_predict=200,
        margin_tokens=10,
        template_tokens=8,
    )
    assert report["rejected"] is False
    assert report["admitted_excerpts"] == ""
    assert report["excerpts_trimmed"] is True
    assert facts in _build(facts)(report["admitted_excerpts"])


def test_admit_rejects_when_facts_themselves_overflow():
    facts = "word " * 8000
    with pytest.raises(TokenAdmissionError) as exc:
        admit(
            facts=facts,
            excerpts="",
            system="sys",
            build_prompt=_build(facts),
            num_ctx=4096,
            num_predict=1536,
            margin_tokens=64,
            template_tokens=48,
        )
    assert exc.value.report["rejected"] is True
    assert "fact" in exc.value.report["reason"].lower() or "overflow" in exc.value.report["reason"].lower()


def test_prompt_tokens_reported_treats_cached_as_subset_when_smaller():
    total, cached_is_subset = prompt_tokens_reported(11, 8)
    assert total == 11
    assert cached_is_subset is True


def test_prompt_tokens_reported_adds_when_cached_exceeds_eval_count():
    total, cached_is_subset = prompt_tokens_reported(100, 2000)
    assert total == 2100
    assert cached_is_subset is False


def test_possible_input_truncation_flags_severe_undercount():
    assert possible_input_truncation(
        estimated_prompt_tokens=3000,
        prompt_eval_count=400,
        prompt_eval_cached_count=0,
    )
    assert not possible_input_truncation(
        estimated_prompt_tokens=3000,
        prompt_eval_count=2800,
        prompt_eval_cached_count=200,
    )
