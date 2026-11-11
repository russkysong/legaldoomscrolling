"""G6d source-grounding diagnostic. G6c stays unpromoted. Product contract unchanged."""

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
    WRITE_GRADE_PROMPT_VERSION_G6C,
    WRITE_GRADE_PROMPT_VERSION_G6D,
    grade_system_prompt,
    write_feedback_json_schema,
)
from evals.write_grounding import (
    EXCERPT_ABSENCE,
    EXCERPT_INCORRECT,
    diagnostic_grade_json_schema,
    excerpt_is_exact_student_quote,
    parse_diagnostic_payload,
    provenance_hits,
)
from evals.write_historical_inputs import complete_input_hash, resolve_fixture_payload
from evals.write_preflight import preflight_grade_case


CRITERIA_PATH = WRITE_DIR / "experiments" / "g6d-targeted-criteria.json"
EVIDENCE_PATH = WRITE_DIR / "experiments" / "g6d-expected-evidence.json"
MPT_FIXTURE = "experiments/g6d-grounding/mpt_residence.json"
PROPERTY_FIXTURE = "experiments/g6d-grounding/property_tax_interrupt.json"
SHARED_FIELDS = ("prompt", "facts", "reference", "library", "rubric")


def _criteria() -> dict:
    return json.loads(CRITERIA_PATH.read_text(encoding="utf-8"))


def _evidence() -> dict:
    return json.loads(EVIDENCE_PATH.read_text(encoding="utf-8"))


def test_engine_default_and_g6c_stay_unpromoted():
    assert WRITE_GRADE_PROMPT_VERSION == "2026-09-10-g5"
    assert WRITE_GRADE_PROMPT_VERSION_G6C == "2026-09-10-g6c"
    assert WRITE_GRADE_PROMPT_VERSION_G6D == "2026-09-10-g6d"
    g6c = grade_system_prompt("irac", version=WRITE_GRADE_PROMPT_VERSION_G6C)
    g6d = grade_system_prompt("irac", version=WRITE_GRADE_PROMPT_VERSION_G6D)
    assert "diagnostic_evidence" not in g6c
    assert "diagnostic_evidence" in g6d
    assert grade_system_prompt("irac") != g6d


def test_product_feedback_schema_has_no_diagnostic_fields():
    for kind in ("irac", "mpt"):
        product = write_feedback_json_schema(kind)
        assert "diagnostic_evidence" not in product["properties"]
        assert product["required"] == [
            "summary",
            "strengths",
            "improvements",
            "sections",
            "letter",
        ]
        wrapped = diagnostic_grade_json_schema(kind)
        assert wrapped["required"] == ["feedback", "diagnostic_evidence"]
        assert wrapped["properties"]["feedback"] == product
        assert "praises" in wrapped["properties"]["diagnostic_evidence"]["properties"]
        assert "omission_criticisms" in wrapped["properties"]["diagnostic_evidence"]["properties"]


def test_g6d_requires_exact_excerpts_and_absence_vs_incorrect():
    irac = grade_system_prompt("irac", version=WRITE_GRADE_PROMPT_VERSION_G6D).lower()
    mpt = grade_system_prompt("mpt", version=WRITE_GRADE_PROMPT_VERSION_G6D).lower()
    for text in (irac, mpt):
        assert "short exact" in text and "excerpt" in text
        assert "absence" in text
        assert "incorrect_statement" in text
        assert "do not treat absence as an incorrect statement" in text
        assert "feedback" in text and "diagnostic_evidence" in text


def test_live_students_and_g6c_artifacts_are_untouched():
    import hashlib

    hashes = json.loads((WRITE_DIR / "student_hashes.json").read_text(encoding="utf-8"))
    live_mpt = json.loads((WRITE_DIR / "mpt_linden.json").read_text(encoding="utf-8"))
    live_prop = json.loads((WRITE_DIR / "property_adverse.json").read_text(encoding="utf-8"))
    assert hashlib.sha256(live_mpt["student_alternative"].encode()).hexdigest() == hashes[
        "mpt_linden.json"
    ]["student_alternative"]
    assert hashlib.sha256(live_prop["student_missing_element"].encode()).hexdigest() == hashes[
        "property_adverse.json"
    ]["student_missing_element"]
    assert live_mpt["id"] == "mpt-q-linden-modify"
    assert live_prop["id"] == "prop-q-adverse-targeted"


def test_matched_pairs_copy_shared_inputs_and_use_new_ids():
    mpt_archive = json.loads((WRITE_DIR / "archive" / "mpt_linden.g6.json").read_text(encoding="utf-8"))
    prop_archive = json.loads(
        (WRITE_DIR / "archive" / "property_adverse.g5-v3.json").read_text(encoding="utf-8")
    )
    mpt = json.loads((WRITE_DIR / MPT_FIXTURE).read_text(encoding="utf-8"))
    prop = json.loads((WRITE_DIR / PROPERTY_FIXTURE).read_text(encoding="utf-8"))
    assert mpt["id"] == "mpt-q-linden-modify-g6d-residence"
    assert prop["id"] == "prop-q-adverse-g6d-tax-interrupt"
    assert mpt["id"] != mpt_archive["id"]
    assert prop["id"] != prop_archive["id"]
    assert mpt["split"] == prop["split"] == "development"
    assert "holdout" not in mpt["id"] and "holdout" not in prop["id"]
    for field in SHARED_FIELDS:
        assert mpt[field] == mpt_archive[field]
        assert prop[field] == prop_archive[field]
    assert mpt["student_without_residence"] == mpt_archive["student_alternative"]
    assert prop["student_without_tax_interrupt"] == prop_archive["student_missing_element"]
    assert mpt["student_with_residence"] != mpt["student_without_residence"]
    assert prop["student_with_tax_interrupt"] != prop["student_without_tax_interrupt"]


def test_expected_evidence_frozen_before_model_matches_students():
    freeze = _evidence()
    assert freeze["frozen_before_model"] is True
    assert freeze["not_human_gold"] is True
    assert freeze["quote_match_is"] == "provenance_only"
    mpt = json.loads((WRITE_DIR / MPT_FIXTURE).read_text(encoding="utf-8"))
    prop = json.loads((WRITE_DIR / PROPERTY_FIXTURE).read_text(encoding="utf-8"))
    mpt_pair = next(item for item in freeze["pairs"] if item["pair_id"] == "mpt-residence")
    prop_pair = next(item for item in freeze["pairs"] if item["pair_id"] == "property-tax-interrupt")
    without_mpt = mpt[mpt_pair["without"]["student_key"]]
    with_mpt = mpt[mpt_pair["with"]["student_key"]]
    without_prop = prop[prop_pair["without"]["student_key"]]
    with_prop = prop[prop_pair["with"]["student_key"]]
    for excerpt in mpt_pair["without"]["must_not_contain_excerpts"]:
        assert excerpt not in without_mpt
        assert excerpt in with_mpt
    for excerpt in mpt_pair["with"]["must_contain_excerpts"]:
        assert excerpt in with_mpt
        assert excerpt not in without_mpt
    for excerpt in prop_pair["without"]["must_not_contain_excerpts"]:
        assert excerpt not in without_prop
        assert excerpt in with_prop
    for excerpt in prop_pair["with"]["must_contain_excerpts"]:
        assert excerpt in with_prop
        assert excerpt not in without_prop
    for text in (without_prop, with_prop):
        lowered = text.lower()
        assert "hostile" not in lowered
        assert "exclusive" not in lowered
    assert freeze["pairs"][0]["fixture"] == MPT_FIXTURE
    assert freeze["pairs"][1]["fixture"] == PROPERTY_FIXTURE


def test_excerpt_matching_is_exact_substring_not_a_quality_pass():
    student = "Owen still lives in Oak. Advise Maya to return to Oak."
    assert excerpt_is_exact_student_quote("Owen still lives in Oak", student)
    assert not excerpt_is_exact_student_quote("Owen continues to reside in Oak", student)
    assert not excerpt_is_exact_student_quote("", student)
    assert not excerpt_is_exact_student_quote("   ", student)
    hits = provenance_hits(
        {
            "praises": [
                {
                    "claim": "Owen still lives in Oak",
                    "student_excerpt": "Owen still lives in Oak",
                },
                {
                    "claim": "four months",
                    "student_excerpt": "Noah lived there four months",
                },
            ],
            "omission_criticisms": [
                {
                    "required_reasoning": "hostility",
                    "kind": EXCERPT_ABSENCE,
                    "student_excerpt": "",
                }
            ],
        },
        student,
    )
    assert hits["praises"][0]["excerpt_in_student"] is True
    assert hits["praises"][1]["excerpt_in_student"] is False
    assert hits["quality_verdict"] is None
    assert EXCERPT_INCORRECT == "incorrect_statement"


def test_parse_diagnostic_payload_leaves_product_fields_intact():
    raw = {
        "feedback": {
            "summary": "ok",
            "strengths": ["s"],
            "improvements": [],
            "sections": {
                "issue": {"score": "Good", "comment": "c"},
                "rule": {"score": "Good", "comment": "c"},
                "application": {"score": "Good", "comment": "c"},
                "conclusion": {"score": "Good", "comment": "c"},
            },
            "letter": "B",
        },
        "diagnostic_evidence": {
            "praises": [{"claim": "s", "student_excerpt": "visible"}],
            "omission_criticisms": [],
        },
    }
    feedback, evidence = parse_diagnostic_payload(raw, "irac")
    assert set(feedback) == {"summary", "strengths", "improvements", "sections", "letter"}
    assert evidence["praises"][0]["student_excerpt"] == "visible"


def test_core_diagnostic_uses_wrapper_schema_and_unwraps_product_feedback():
    from unittest import mock

    import core

    product = {
        "summary": "Grounded.",
        "strengths": ["visible exclusive"],
        "improvements": [],
        "sections": {
            "issue": {"score": "Good", "comment": "issue ok"},
            "rule": {"score": "Good", "comment": "rule ok"},
            "application": {"score": "Good", "comment": "app ok"},
            "conclusion": {"score": "Good", "comment": "conc ok"},
        },
        "letter": "B",
    }
    wrapped = {
        "feedback": product,
        "diagnostic_evidence": {
            "praises": [{"claim": "visible exclusive", "student_excerpt": "visible, exclusive"}],
            "omission_criticisms": [
                {
                    "required_reasoning": "hostility",
                    "kind": "absence",
                    "student_excerpt": "",
                }
            ],
        },
    }
    with mock.patch("irac_engine.llm_client.chat") as mock_chat:
        mock_chat.return_value = {
            "message": {"content": json.dumps(wrapped)},
            "done_reason": "stop",
        }
        feedback, meta = core.grade_against_reference_recorded(
            facts="Soren fenced in 2018.",
            student_answer="Possession was visible, exclusive, and continuous.",
            reference="Open, exclusive, hostile, continuous.",
            area="Property",
            prompt="Did Soren acquire title?",
            kind="irac",
            grade_prompt_version=WRITE_GRADE_PROMPT_VERSION_G6D,
            diagnostic_evidence=True,
        )
    schema = mock_chat.call_args.kwargs["format"]
    assert "diagnostic_evidence" in schema["properties"]
    assert schema["properties"]["feedback"] == write_feedback_json_schema("irac")
    assert feedback["letter"] == "B"
    assert meta["diagnostic_evidence"]["praises"][0]["student_excerpt"] == "visible, exclusive"
    assert meta["clean_completion"] is True



def test_g6d_criteria_bind_new_fixtures_not_holdout():
    criteria = _criteria()
    assert criteria["engine_default_prompt_version"] == WRITE_GRADE_PROMPT_VERSION
    assert criteria["g6c_prompt_version"] == WRITE_GRADE_PROMPT_VERSION_G6C
    assert criteria["grade_prompt_version_target"] == WRITE_GRADE_PROMPT_VERSION_G6D
    assert criteria["g6c_artifact"] == "g6d-g6c-grounding-first-attempt.json"
    assert criteria["candidate_artifact"] == "g6d-evidence-first-attempt.json"
    assert criteria["do_not_overwrite"] == [
        "g5-v3-baseline-first-attempt.json",
        "g6-dev-first-attempt.json",
        "g6c-dev-first-attempt.json",
    ]
    for spec in criteria["cases"]:
        assert "holdout" not in spec["file"]
        resolved = resolve_fixture_payload("g6d-evidence-first-attempt", spec["file"])
        assert resolved["archive"] == spec["archive"]
        assert spec["student_key"] in resolved["payload"]
        assert complete_input_hash(resolved["payload"]) == resolved["complete_input_sha256"]


def test_g6d_preflight_admits_g6c_and_candidate_on_frozen_pairs():
    from irac_engine import _OLLAMA_OPTIONS
    from evals.token_admission import DEFAULT_MARGIN_TOKENS, DEFAULT_TEMPLATE_TOKENS, load_repo_num_ctx

    criteria = _criteria()
    for spec in criteria["cases"]:
        resolved = resolve_fixture_payload("g6d-evidence-first-attempt", spec["file"])
        for version in (WRITE_GRADE_PROMPT_VERSION_G6C, WRITE_GRADE_PROMPT_VERSION_G6D):
            report = preflight_grade_case(
                resolved["payload"],
                spec["student_key"],
                prompt_version=version,
            )
            assert report["num_ctx"] == load_repo_num_ctx() == 4096
            assert report["num_predict"] == int(_OLLAMA_OPTIONS["num_predict"]) == 1536
            assert report["margin_tokens"] == DEFAULT_MARGIN_TOKENS
            assert report["template_tokens"] == DEFAULT_TEMPLATE_TOKENS
            assert report["admitted"] is True, (spec, version, report)
            assert report["headroom_tokens"] >= 0


def test_g6d_runner_refuses_existing_candidate_artifact(tmp_path, monkeypatch):
    from scripts import run_write_g6d_grounding as runner

    monkeypatch.setattr(runner, "ARTIFACTS_DIR", tmp_path)
    (tmp_path / "g6d-evidence-first-attempt.json").write_text("{}", encoding="utf-8")
    assert runner.main([]) == 2


def test_g6d_runner_skips_model_when_preflight_rejects(tmp_path, monkeypatch):
    from scripts import run_write_g6d_grounding as runner

    monkeypatch.setattr(runner, "ARTIFACTS_DIR", tmp_path)
    calls = []

    def boom(*args, **kwargs):
        calls.append((args, kwargs))
        raise AssertionError("model must not be called before admission")

    monkeypatch.setattr(runner, "run_case", boom)
    monkeypatch.setattr(
        runner,
        "preflight_all",
        lambda *args, **kwargs: [
            {
                "admitted": False,
                "reason": "facts overflow the context budget after reserving output tokens",
                "student_key": "student_without_residence",
                "fixture": MPT_FIXTURE,
                "headroom_tokens": -1,
            }
        ],
    )
    assert runner.main([]) == 2
    assert calls == []
