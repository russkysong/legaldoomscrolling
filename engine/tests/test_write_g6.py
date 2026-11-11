"""G6 is an unpromoted paired comparison. Default engine prompt stays G5."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from evals.write_grade import (
    WRITE_DIR,
    WRITE_GRADE_PROMPT_VERSION,
    WRITE_GRADE_PROMPT_VERSION_G6,
    grade_system_prompt,
)
from evals.write_historical_inputs import complete_input_hash, resolve_fixture_payload


CRITERIA_PATH = WRITE_DIR / "experiments" / "g6-targeted-criteria.json"


def test_engine_default_prompt_stays_g5():
    assert WRITE_GRADE_PROMPT_VERSION == "2026-09-10-g5"
    irac = grade_system_prompt("irac")
    mpt = grade_system_prompt("mpt")
    assert "score consequence follows" not in irac.lower()
    assert "score consequence follows" not in mpt.lower()
    assert "omitting section numbers from a correct paraphrase is not" not in mpt.lower()


def test_g6_prompt_is_selectable_and_states_score_consequence():
    irac = grade_system_prompt("irac", version=WRITE_GRADE_PROMPT_VERSION_G6)
    mpt = grade_system_prompt("mpt", version=WRITE_GRADE_PROMPT_VERSION_G6)
    assert "score consequence follows the exercise rubric" in irac.lower()
    assert "score consequence follows the exercise rubric" in mpt.lower()
    assert "omitting section numbers from a correct paraphrase is not" in mpt.lower()
    assert "do not praise an application and also say the student failed" in irac.lower()
    assert grade_system_prompt("irac") != irac


def test_g6_criteria_freeze_binds_v3_property_and_versioned_mpt():
    criteria = json.loads(CRITERIA_PATH.read_text(encoding="utf-8"))
    assert criteria["engine_default_prompt_version"] == WRITE_GRADE_PROMPT_VERSION
    assert criteria["baseline_prompt_version"] == WRITE_GRADE_PROMPT_VERSION
    assert criteria["grade_prompt_version_target"] == WRITE_GRADE_PROMPT_VERSION_G6
    assert criteria["do_not_use_as_property_baseline"] == "g5-dev-first-attempt.json"
    assert criteria["review_method"] == "claim_by_claim_manual"
    assert criteria["checks_are"] == "candidate_findings_only"
    g5_property = json.loads(
        (WRITE_DIR / "archive" / "property_adverse.g5.json").read_text(encoding="utf-8")
    )
    for spec in criteria["cases"]:
        resolved = resolve_fixture_payload("g6-dev-first-attempt", spec["file"])
        assert resolved["archive"] == spec["archive"]
        assert spec["student_key"] in resolved["payload"]
        if spec["file"] == "property_adverse.json":
            assert resolved["fixture_version"] == "2026-09-10-g5-v3"
            assert complete_input_hash(resolved["payload"]) != complete_input_hash(g5_property)
            assert "statutory period" in resolved["payload"]["reference"].lower()
        if spec["file"] == "mpt_linden.json":
            assert resolved["fixture_version"] == "2026-09-10-g6"


def test_g6_comparison_refuses_existing_artifact(tmp_path, monkeypatch):
    from scripts import run_write_g6_comparison as runner

    monkeypatch.setattr(runner, "ARTIFACTS_DIR", tmp_path)
    (tmp_path / "g5-v3-baseline-first-attempt.json").write_text("{}", encoding="utf-8")
    assert runner.main([]) == 2


def test_g6_cases_are_development_not_holdout():
    criteria = json.loads(CRITERIA_PATH.read_text(encoding="utf-8"))
    for spec in criteria["cases"]:
        assert "holdout" not in spec["file"]
        assert "holdout" not in spec["archive"]
        payload = json.loads((WRITE_DIR / spec["archive"]).read_text(encoding="utf-8"))
        assert payload.get("split") == "development"
