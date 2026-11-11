"""Optional live eval using the local Ollama model.

Run with:
    IRAC_LIVE_EVAL=1 python3 -m pytest tests/test_live_eval.py -v

These tests call the local LLM and check output quality using the same
offline scoring helpers as scripts/run_live_evals.py. They are skipped by
default so CI/offline runs remain fast.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pytest

if not os.environ.get("IRAC_LIVE_EVAL"):
    pytest.skip("set IRAC_LIVE_EVAL=1 to run live eval", allow_module_level=True)

import core
import irac_engine as engine
from evals.scoring import score_generated_answer, summarize_scores
import default_outlines as _do


def _load_fixtures():
    with (ROOT / "evals" / "fixtures.json").open(encoding="utf-8") as f:
        return json.load(f)["fixtures"]


@pytest.mark.parametrize("fixture", _load_fixtures()[:7])
def test_live_generate_passes_scoring_threshold(fixture):
    result = core.generate(fixture["facts"], fixture["area"])
    score = score_generated_answer(
        result, fixture, outline_text=_do.load_bundled(fixture["area"]) or "",
    )
    assert score["required_sections_ok"], (
        f"missing required sections for {fixture['id']}: {score['failure_reasons']}"
    )
    assert not score["outline_quote_violation"], (
        f"ver outline quote in {fixture['id']}"
    )
    assert score["passed"], (
        f"fixture {fixture['id']} failed scoring: {score['failure_reasons']}"
    )


@pytest.mark.parametrize("fixture", _load_fixtures()[:3])
def test_live_grade_returns_feedback(fixture):
    student = (
        "Issue: Whether contract formed. Rule: Offer and acceptance. "
        "Application: The facts show an offer but no acceptance. "
        "Conclusion: No contract."
    )
    result = core.grade(fixture["facts"], fixture["area"], student)
    assert result.overall_grade
    assert result.key_insight


@pytest.mark.parametrize("fixture", _load_fixtures()[:3])
def test_live_issue_spot_returns_result(fixture):
    result = core.issue_spot(fixture["facts"], fixture["area"], fixture["expected_issues"][0])
    assert result.coverage_score


@pytest.mark.parametrize("area", engine.AREAS_OF_LAW[:5])
def test_live_mbe_returns_question(area):
    result = core.mbe(area)
    assert result.facts.strip()
    assert result.call_of_question.strip()
    assert len(result.choices) == 4
    assert result.correct_letter in {"A", "B", "C", "D"}
    assert all(k in result.explanations for k in "ABCD")


def test_model_ready():
    assert engine.check_model_ready(), "local model not available; run setup.sh"


def test_live_eval_summary_is_sensible():
    fixtures = _load_fixtures()[:5]
    scores = []
    for fx in fixtures:
        try:
            result = core.generate(fx["facts"], fx["area"])
            scores.append(
                score_generated_answer(
                    result, fx, outline_text=_do.load_bundled(fx["area"]) or "",
                )
            )
        except Exception as exc:
            scores.append({
                "fixture_id": fx["id"],
                "area": fx["area"],
                "passed": False,
                "issue_score": 0.0,
                "rule_score": 0.0,
                "failure_reasons": [str(exc)],
            })
    summary = summarize_scores(scores)
    assert summary["total"] == len(fixtures)
    assert "passed" in summary and "failed" in summary
