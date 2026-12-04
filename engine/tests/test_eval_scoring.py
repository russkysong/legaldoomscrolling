"""Offline tests for evals/scoring.py.

These tests use fake generated answers so they never call Ollama.
"""

from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import evals.scoring as scoring


def _fixture(
    issues: list[str],
    rules: list[str],
    fx_id: str = "test_01",
    area: str = "Contracts",
):
    return {
        "id": fx_id,
        "area": area,
        "expected_issues": issues,
        "expected_rules": rules,
    }


def _result(
    issue: str = "",
    rule_statement: str = "",
    rule_exploration: str = "",
    application: str = "",
    conclusion: str = "",
):
    return SimpleNamespace(
        issue=issue,
        rule_statement=rule_statement,
        rule_exploration=rule_exploration,
        application=application,
        conclusion=conclusion,
        tips=[],
    )


def test_normalize_text_handles_punctuation_and_case():
    assert scoring.normalize_text("  Hello, WORLD!!  ") == "hello world"
    assert scoring.normalize_text("U.C.C. § 2-207") == "u c c 2 207"


def test_keyword_hit_uses_significant_words_not_stopwords():
    # Stopwords alone should not cause a hit.
    assert not scoring.keyword_hit("The offer was accepted by Bob", "the a an is")
    # All significant terms from expected must be present.
    assert scoring.keyword_hit(
        "Alice's email constituted a valid offer because it had definite terms.",
        "Was Alice's email a valid offer?",
    )
    # Missing one significant term should fail.
    assert not scoring.keyword_hit(
        "Alice's email was a valid offer.",
        "Was Bob's reply a valid acceptance?",
    )


def test_score_generated_answer_fails_when_required_sections_missing():
    result = _result(
        issue="Whether contract formed?",
        rule_statement="Offer and acceptance.",
        application="",
        conclusion="No contract.",
    )
    fixture = _fixture(["Was there an offer?"], ["Offer requires intent"])
    score = scoring.score_generated_answer(result, fixture)
    assert not score["required_sections_ok"]
    assert not score["passed"]
    assert "missing required sections" in score["failure_reasons"]


def test_score_generated_answer_computes_issue_and_rule_coverage():
    result = _result(
        issue="Whether Alice made an offer, Bob signaled acceptance, and Alice breached?",
        rule_statement=(
            "An offer requires objective intent. Acceptance must be unequivocal. "
            "Breach requires failure to perform."
        ),
        rule_exploration="",
        application="Alice emailed definite terms and Bob unequivocally accepted; Alice then failed to perform.",
        conclusion="A contract formed and Alice breached.",
    )
    fixture = _fixture(
        issues=[
            "Was there an offer?",
            "Was there an acceptance?",
            "Did Alice breach?",
        ],
        rules=[
            "Offer requires objective intent",
            "Acceptance must be unequivocal",
            "Breach requires failure to perform",
        ],
    )
    score = scoring.score_generated_answer(result, fixture)
    assert score["required_sections_ok"]
    assert score["issue_hits"] >= 2
    assert score["rule_hits"] >= 2
    assert score["issue_score"] >= 0.5
    assert score["rule_score"] >= 0.5
    assert score["passed"]


def test_score_generated_answer_detects_outline_quote_violation():
    fake_outline = (
        "## Offer and Acceptance\n\n"
        "An offer is a manifestation of willingness to enter a bargain, made in a way that justifies another person in understanding that assent is invited.\n"
    )
    result = _result(
        issue="Issue text here.",
        rule_statement=(
            "An offer is a manifestation of willingness to enter a bargain, made in a way that justifies another person in understanding that assent is invited."
        ),
        rule_exploration="",
        application="Apply facts.",
        conclusion="Conclude.",
    )
    fixture = _fixture(["offer?"], ["offer rule"])
    score = scoring.score_generated_answer(result, fixture, outline_text=fake_outline)
    assert score["outline_quote_violation"]
    assert not score["passed"]
    assert "verbatim outline quote detected" in score["failure_reasons"]


def test_score_generated_answer_allows_short_outline_paraphrases():
    fake_outline = "## Offer\n\nAn offer is a manifestation of willingness to enter a bargain.\n"
    result = _result(
        issue="Issue here.",
        rule_statement="Under the majority rule, an offer shows a willingness to contract.",
        rule_exploration="",
        application="Apply facts.",
        conclusion="Conclude.",
    )
    fixture = _fixture(["offer?"], ["offer rule"])
    score = scoring.score_generated_answer(result, fixture, outline_text=fake_outline)
    assert not score["outline_quote_violation"]


def test_score_ignores_user_cache_and_requires_explicit_corpus(monkeypatch):
    """Personal ~/.legaldoomscrolling outlines must not change quote-violation scores."""
    import inspect

    import default_outlines as do

    personal = (
        "PERSONAL CACHE LINE THAT IS LONGER THAN SIXTY CHARACTERS FOR QUOTE DETECTION XX"
    )
    bundled = "## Offer\n\nBundled outline text with no matching sixty-char dump.\n"

    def boom_load(_area):
        raise AssertionError("scorer must not call default_outlines.load")

    monkeypatch.setattr(do, "load", boom_load)
    assert "default_outlines" not in inspect.getsource(scoring)
    result = _result(
        issue="Was there an offer?",
        rule_statement=personal + " offer rule",
        application="Facts show intent.",
        conclusion="Yes.",
    )
    fixture = _fixture(["offer?"], ["offer rule"])
    score = scoring.score_generated_answer(result, fixture, outline_text=bundled)
    assert not score["outline_quote_violation"]
    assert score["passed"]


def test_citation_warning_count_flags_invented_case_names():
    text = "The court in Smith v. Jones held the opposite. Acme v. Beta agreed."
    assert scoring._citation_warning_count(text) == 2
    text2 = "The Restatement rule applies. No invented case names here."
    assert scoring._citation_warning_count(text2) == 0


def test_summarize_scores_reports_totals_and_averages():
    scores = [
        {"passed": True, "area": "Contracts", "issue_score": 0.8, "rule_score": 0.7},
        {"passed": False, "area": "Torts", "issue_score": 0.3, "rule_score": 0.4},
        {"passed": True, "area": "Contracts", "issue_score": 0.6, "rule_score": 0.6},
    ]
    summary = scoring.summarize_scores(scores)
    assert summary["total"] == 3
    assert summary["passed"] == 2
    assert summary["failed"] == 1
    assert summary["pass_rate"] == pytest.approx(2 / 3, 0.01)
    assert summary["avg_issue_score"] == pytest.approx((0.8 + 0.3 + 0.6) / 3, 0.01)
    assert summary["avg_rule_score"] == pytest.approx((0.7 + 0.4 + 0.6) / 3, 0.01)
    assert summary["by_area"]["Contracts"]["total"] == 2
    assert summary["by_area"]["Torts"]["failed"] == 1


def test_score_generated_answer_accepts_plain_dict_result():
    fixture = _fixture(["offer?"], ["offer rule"])
    result = {
        "issue": "Was there an offer?",
        "rule_statement": "An offer rule requires intent under the rule.",
        "rule_exploration": "",
        "application": "Facts show intent.",
        "conclusion": "Yes.",
    }
    score = scoring.score_generated_answer(result, fixture)
    assert score["required_sections_ok"]
    assert score["passed"]
