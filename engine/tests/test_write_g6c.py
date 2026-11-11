"""G6c is an unpromoted compact candidate. Default stays G5. Failed G6 is preserved."""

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
    WRITE_GRADE_PROMPT_VERSION_G6C,
    grade_system_prompt,
)
from evals.write_historical_inputs import complete_input_hash, resolve_fixture_payload
from evals.write_preflight import preflight_grade_case


CRITERIA_PATH = WRITE_DIR / "experiments" / "g6c-targeted-criteria.json"
G6_CRITERIA_PATH = WRITE_DIR / "experiments" / "g6-targeted-criteria.json"
JSON_MARKER = "Respond ONLY with valid JSON"

BANNED_APPLICATION_BLANKET = (
    "do not lower application for file facts",
    "do not credit the student with factual applications",
    "file facts the student did not write, cannot be the reason",
)

REQUIRED_HYPOTHESIS = (
    "assess required legal reasoning from the task",
    "the rubric is not an exhaustive list",
    "credit equivalent wording",
    "credit only reasoning the student demonstrated",
    "missing necessary factual application can justify criticism",
    "do not require every",
    "exact citation wording",
    "not established",
    "established false",
    "optional teaching must not create unsupported deductions",
)


def _json_tail(prompt: str) -> str:
    idx = prompt.find(JSON_MARKER)
    assert idx != -1
    return prompt[idx:]


def _g6c_criteria() -> dict:
    return json.loads(CRITERIA_PATH.read_text(encoding="utf-8"))


def test_engine_default_prompt_stays_g5():
    assert WRITE_GRADE_PROMPT_VERSION == "2026-09-10-g5"
    assert WRITE_GRADE_PROMPT_VERSION_G6 == "2026-09-10-g6"
    assert WRITE_GRADE_PROMPT_VERSION_G6C == "2026-09-10-g6c"
    assert grade_system_prompt("irac") != grade_system_prompt(
        "irac", version=WRITE_GRADE_PROMPT_VERSION_G6C
    )


def test_failed_g6_prompt_is_preserved_as_appended_score_consequence():
    irac = grade_system_prompt("irac", version=WRITE_GRADE_PROMPT_VERSION_G6).lower()
    mpt = grade_system_prompt("mpt", version=WRITE_GRADE_PROMPT_VERSION_G6).lower()
    assert "score consequence follows the exercise rubric" in irac
    assert "do not lower application for file facts" in mpt


def test_g6c_prompt_states_corrected_hypothesis_and_drops_blankets():
    irac = grade_system_prompt("irac", version=WRITE_GRADE_PROMPT_VERSION_G6C)
    mpt = grade_system_prompt("mpt", version=WRITE_GRADE_PROMPT_VERSION_G6C)
    for text in (irac.lower(), mpt.lower()):
        for phrase in REQUIRED_HYPOTHESIS:
            assert phrase in text, phrase
        for banned in BANNED_APPLICATION_BLANKET:
            assert banned not in text, banned
        assert "score consequence follows the exercise rubric" not in text


def test_g6c_replaces_g5_redundancy_instead_of_appending():
    g5_irac = grade_system_prompt("irac")
    g6_irac = grade_system_prompt("irac", version=WRITE_GRADE_PROMPT_VERSION_G6)
    g6c_irac = grade_system_prompt("irac", version=WRITE_GRADE_PROMPT_VERSION_G6C)
    g5_mpt = grade_system_prompt("mpt")
    g6c_mpt = grade_system_prompt("mpt", version=WRITE_GRADE_PROMPT_VERSION_G6C)
    assert len(g6c_irac) < len(g5_irac)
    assert len(g6c_irac) < len(g6_irac)
    assert len(g6c_mpt) < len(g5_mpt)
    assert g6c_irac.count("If you cannot identify a justified correction") == 1
    assert g5_irac.count("If you cannot identify a justified correction") == 2
    assert not g6c_irac.startswith(g5_irac[:80]) or g6c_irac != g5_irac
    assert JSON_MARKER in g6c_irac
    prefix, _, _ = g6c_irac.partition(JSON_MARKER)
    assert "Score consequence follows" not in prefix


def test_g6c_preserves_feedback_schema_and_required_grading_behavior():
    g5_irac = grade_system_prompt("irac")
    g6c_irac = grade_system_prompt("irac", version=WRITE_GRADE_PROMPT_VERSION_G6C)
    g5_mpt = grade_system_prompt("mpt")
    g6c_mpt = grade_system_prompt("mpt", version=WRITE_GRADE_PROMPT_VERSION_G6C)
    assert _json_tail(g6c_irac) == _json_tail(g5_irac)
    assert _json_tail(g6c_mpt) == _json_tail(g5_mpt)
    for text in (g6c_irac.lower(), g6c_mpt.lower()):
        assert "you do not write a new model answer" in text
        assert "you may name a supplied" in text
        assert "do not say the student cited" in text
        assert "never invent statute section numbers" in text
        assert "you may name a supplied statute" in text or "you may name a supplied" in text
    assert "outside authority not in the library is a miss" in g6c_mpt.lower()
    assert "omitting section numbers from a correct paraphrase is not" in g6c_mpt.lower()
    assert "application carries the most weight" in g6c_irac.lower()


def test_g6c_criteria_freeze_binds_same_inputs_as_failed_g6():
    criteria = _g6c_criteria()
    g6 = json.loads(G6_CRITERIA_PATH.read_text(encoding="utf-8"))
    assert criteria["engine_default_prompt_version"] == WRITE_GRADE_PROMPT_VERSION
    assert criteria["baseline_prompt_version"] == WRITE_GRADE_PROMPT_VERSION
    assert criteria["grade_prompt_version_target"] == WRITE_GRADE_PROMPT_VERSION_G6C
    assert criteria["g6_artifact"] == "g6-dev-first-attempt.json"
    assert criteria["candidate_artifact"] == "g6c-dev-first-attempt.json"
    assert criteria["baseline_artifact"] == "g5-v3-baseline-first-attempt.json"
    assert [(c["file"], c["student_key"], c["archive"]) for c in criteria["cases"]] == [
        (c["file"], c["student_key"], c["archive"]) for c in g6["cases"]
    ]
    assert "holdout" not in json.dumps(criteria)
    for spec in criteria["cases"]:
        resolved = resolve_fixture_payload("g6c-dev-first-attempt", spec["file"])
        assert resolved["archive"] == spec["archive"]
        g6_resolved = resolve_fixture_payload("g6-dev-first-attempt", spec["file"])
        assert complete_input_hash(resolved["payload"]) == complete_input_hash(
            g6_resolved["payload"]
        )


def test_g6c_preflight_admits_every_frozen_case_without_changing_budget():
    from irac_engine import _OLLAMA_OPTIONS
    from evals.token_admission import (
        DEFAULT_MARGIN_TOKENS,
        DEFAULT_TEMPLATE_TOKENS,
        load_repo_num_ctx,
    )

    criteria = _g6c_criteria()
    for spec in criteria["cases"]:
        resolved = resolve_fixture_payload("g6c-dev-first-attempt", spec["file"])
        g6c = preflight_grade_case(
            resolved["payload"],
            spec["student_key"],
            prompt_version=WRITE_GRADE_PROMPT_VERSION_G6C,
        )
        g5 = preflight_grade_case(
            resolved["payload"],
            spec["student_key"],
            prompt_version=WRITE_GRADE_PROMPT_VERSION,
        )
        g6 = preflight_grade_case(
            resolved["payload"],
            spec["student_key"],
            prompt_version=WRITE_GRADE_PROMPT_VERSION_G6,
        )
        assert g6c["num_ctx"] == load_repo_num_ctx() == 4096
        assert g6c["num_predict"] == int(_OLLAMA_OPTIONS["num_predict"]) == 1536
        assert g6c["margin_tokens"] == DEFAULT_MARGIN_TOKENS
        assert g6c["template_tokens"] == DEFAULT_TEMPLATE_TOKENS
        assert g6c["estimated_user_tokens"] == g5["estimated_user_tokens"]
        assert g6c["admitted"] is True
        assert g6c["headroom_tokens"] == g6c["num_ctx"] - g6c["estimated_total_with_output"]
        assert g6c["headroom_tokens"] >= 0
        assert g6["admitted"] is False
        assert g5["admitted"] is True


def test_g6c_runner_refuses_existing_candidate_artifact(tmp_path, monkeypatch):
    from scripts import run_write_g6c_candidate as runner

    monkeypatch.setattr(runner, "ARTIFACTS_DIR", tmp_path)
    (tmp_path / "g6c-dev-first-attempt.json").write_text("{}", encoding="utf-8")
    assert runner.main([]) == 2


def test_g6c_runner_skips_model_when_preflight_rejects(tmp_path, monkeypatch):
    from scripts import run_write_g6c_candidate as runner

    monkeypatch.setattr(runner, "ARTIFACTS_DIR", tmp_path)
    (tmp_path / "g6-dev-first-attempt.json").write_text("{}", encoding="utf-8")
    calls = []

    def boom(*args, **kwargs):
        calls.append((args, kwargs))
        raise AssertionError("model must not be called before admission")

    monkeypatch.setattr(runner, "run_case", boom)
    monkeypatch.setattr(
        runner,
        "preflight_frozen_cases",
        lambda *args, **kwargs: [
            {
                "admitted": False,
                "reason": "facts overflow the context budget after reserving output tokens",
                "student_key": "student_paraphrase",
                "fixture": "property_adverse.json",
                "headroom_tokens": -1,
            }
        ],
    )
    assert runner.main([]) == 2
    assert calls == []
