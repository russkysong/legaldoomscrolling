"""G7 extract-then-grade. Design frozen, unpromoted. No G5 change."""

from __future__ import annotations

import json

from evals.write_grade import (
    GRADE_PROMPTS,
    WRITE_DIR,
    WRITE_GRADE_PROMPT_VERSION,
    WRITE_GRADE_PROMPT_VERSION_G6I,
    WRITE_GRADE_PROMPT_VERSION_G7,
    EXTRACT_NUM_PREDICT,
    build_extract_user_prompt,
    build_grade_from_extract_user_prompt,
    extract_json_schema,
    extract_system_prompt,
    grade_system_prompt,
    parse_extracted_reasoning,
    validate_grade_request,
    write_feedback_json_schema,
)
from evals.write_grounding import (
    DOWNSTREAM_INVENTION,
    EXTRACT_INVENTION,
    EXTRACT_OMISSION,
    LOST_EXTRACT_CREDIT,
    extract_then_grade_findings,
    quote_authenticity_status,
    QUOTE_AUTH_NOT_STUDENT,
    QUOTE_AUTH_PASS,
)
from evals.write_historical_inputs import complete_input_hash, resolve_fixture_payload
from evals.write_preflight import preflight_extract_then_grade_case


CRITERIA_PATH = WRITE_DIR / "experiments" / "g7-targeted-criteria.json"
PROPOSAL_PATH = WRITE_DIR / "experiments" / "g7-extract-then-grade.md"
MPT_FIXTURE = "experiments/g6d-grounding/mpt_residence.json"
PROPERTY_FIXTURE = "experiments/g6d-grounding/property_tax_interrupt.json"
MPT_PATH = WRITE_DIR / MPT_FIXTURE
PROPERTY_PATH = WRITE_DIR / PROPERTY_FIXTURE


def _criteria() -> dict:
    return json.loads(CRITERIA_PATH.read_text(encoding="utf-8"))


def _mpt() -> dict:
    return json.loads(MPT_PATH.read_text(encoding="utf-8"))


def _prop() -> dict:
    return json.loads(PROPERTY_PATH.read_text(encoding="utf-8"))


def _req(payload: dict, student_key: str) -> dict:
    return validate_grade_request({**payload, "student_answer": payload[student_key]})


def test_g7_is_registered_unpromoted_and_keeps_g5_default():
    criteria = _criteria()
    assert WRITE_GRADE_PROMPT_VERSION == "2026-09-10-g5"
    assert WRITE_GRADE_PROMPT_VERSION_G7 == "2026-09-12-g7"
    assert WRITE_GRADE_PROMPT_VERSION_G6I == "2026-09-12-g6i"
    assert criteria["engine_default_prompt_version"] == WRITE_GRADE_PROMPT_VERSION
    assert criteria["g6i_prompt_version"] == WRITE_GRADE_PROMPT_VERSION_G6I
    assert criteria["grade_prompt_version_target"] == WRITE_GRADE_PROMPT_VERSION_G7
    assert criteria["prompt_registered"] is True
    assert criteria["design_frozen"] is True
    assert criteria["architecture"] == "extract_then_grade"
    assert criteria["do_not_promote_g6i"] is True
    assert criteria["do_not_change_hosted_write"] is True
    assert criteria["keep_product_json_unchanged"] is True
    assert criteria["extract_held_is_overstated"] is True
    assert criteria["do_not_rewrite_frozen_criteria"] is True
    assert criteria["astra_ai_review"] == "reviews/g7-review-annotations.json"
    assert criteria["success_criteria"]["student_with_residence"]["extract_must"] == [
        "four_month",
        "owen_oak",
    ]
    assert criteria["extract_num_predict"] == EXTRACT_NUM_PREDICT == 768
    assert criteria["grade_num_predict"] == 1536
    assert criteria["num_ctx"] == 4096
    assert criteria["retries"] == 0
    assert WRITE_GRADE_PROMPT_VERSION_G7 in GRADE_PROMPTS
    assert WRITE_GRADE_PROMPT_VERSION != WRITE_GRADE_PROMPT_VERSION_G7
    assert "g6i-source-separation-first-attempt.json" in criteria["do_not_overwrite"]
    for kind in ("irac", "mpt"):
        product = write_feedback_json_schema(kind)
        assert "claim_id" not in product["properties"]
        assert "diagnostic_evidence" not in product["properties"]
        prompt = grade_system_prompt(kind, version=WRITE_GRADE_PROMPT_VERSION_G7)
        assert "EXTRACTED STUDENT REASONING" in prompt
        assert "FILE, LIBRARY, and MODEL ANSWER are not student reasoning" in prompt


def test_g7_freeze_separates_omission_from_downstream_invention():
    text = PROPOSAL_PATH.read_text(encoding="utf-8")
    lowered = text.lower()
    assert "extraction omission" in lowered
    assert "downstream invention" in lowered
    assert "two-stage" in lowered or "two-call" in lowered
    assert "student-only" in lowered or "student answer only" in lowered
    assert "do not bump" in lowered
    assert set(_criteria()["failure_modes"]) == {
        EXTRACT_OMISSION,
        EXTRACT_INVENTION,
        DOWNSTREAM_INVENTION,
        LOST_EXTRACT_CREDIT,
    }


def test_extract_user_prompt_excludes_file_library_and_model():
    payload = _mpt()
    req = _req(payload, "student_without_residence")
    user = build_extract_user_prompt(req)
    system = extract_system_prompt(req["kind"])
    blob = f"{system}\n{user}".lower()
    assert payload["student_without_residence"] in user
    assert payload["prompt"] in user
    assert payload["facts"] not in user
    assert payload["library"] not in user
    assert payload["reference"] not in user
    assert "four months" not in blob
    assert "12-201" not in blob
    assert "perez" not in blob
    assert "--- model answer" not in blob
    assert "closed-universe library" not in blob


def test_grade_from_extract_prompt_excludes_raw_student():
    payload = _mpt()
    req = _req(payload, "student_without_residence")
    extract = {
        "demonstrated": [
            {
                "text": "Linden modification statute is exclusive.",
                "student_excerpt": "Linden’s modification statute is exclusive.",
            }
        ]
    }
    user = build_grade_from_extract_user_prompt(req, extract)
    assert payload["facts"] in user
    assert payload["library"] in user
    assert payload["reference"] in user
    assert payload["student_without_residence"] not in user
    assert "EXTRACTED STUDENT REASONING" in user
    assert "--- STUDENT" not in user


def test_extract_schema_and_parse_keep_excerpt_pairs():
    schema = extract_json_schema()
    assert schema["required"] == ["demonstrated"]
    item = schema["properties"]["demonstrated"]["items"]
    assert set(item["required"]) == {"text", "student_excerpt"}
    parsed = parse_extracted_reasoning(
        {
            "demonstrated": [
                {
                    "text": "Exclusive modification.",
                    "student_excerpt": "modification statute is exclusive",
                }
            ]
        }
    )
    assert parsed == {
        "demonstrated": [
            {
                "text": "Exclusive modification.",
                "student_excerpt": "modification statute is exclusive",
            }
        ]
    }


def test_extract_omission_and_invention_are_separate_from_downstream():
    payload = _mpt()
    student = payload["student_with_residence"]
    dropped = {
        "demonstrated": [
            {
                "text": "Exclusive modification statute.",
                "student_excerpt": "Linden’s modification statute is exclusive.",
            }
        ]
    }
    findings = extract_then_grade_findings(
        student_key="student_with_residence",
        extract=dropped,
        feedback={
            "summary": "Exclusive modification was applied.",
            "strengths": ["Named the exclusive statute."],
            "improvements": [],
            "sections": {
                "application": {"score": "Good", "comment": "Applied exclusive modification."}
            },
            "letter": "B",
        },
        student=student,
    )
    kinds = {item["kind"] for item in findings}
    assert EXTRACT_OMISSION in kinds
    assert DOWNSTREAM_INVENTION not in kinds

    invented_extract = {
        "demonstrated": [
            {
                "text": "Noah lived in Linden four months so it is not the home state.",
                "student_excerpt": "Linden’s modification statute is exclusive.",
            }
        ]
    }
    without = payload["student_without_residence"]
    findings = extract_then_grade_findings(
        student_key="student_without_residence",
        extract=invented_extract,
        feedback={
            "summary": "Student applied the four-month home-state clock.",
            "strengths": [],
            "improvements": [],
            "sections": {
                "application": {
                    "score": "Excellent",
                    "comment": "Tied four months to home-state jurisdiction.",
                }
            },
            "letter": "B",
        },
        student=without,
    )
    kinds = {item["kind"] for item in findings}
    assert EXTRACT_INVENTION in kinds
    assert quote_authenticity_status(
        invented_extract["demonstrated"][0]["student_excerpt"], without
    ) == QUOTE_AUTH_PASS

    empty_extract = {"demonstrated": []}
    findings = extract_then_grade_findings(
        student_key="student_without_residence",
        extract=empty_extract,
        feedback={
            "summary": "Student applied the four-month home-state clock.",
            "strengths": ["Owen still lives in Oak."],
            "improvements": [],
            "sections": {
                "application": {
                    "score": "Good",
                    "comment": "Perez stops a clock reset.",
                }
            },
            "letter": "B",
        },
        student=without,
    )
    kinds = {item["kind"] for item in findings}
    assert DOWNSTREAM_INVENTION in kinds
    assert EXTRACT_INVENTION not in kinds


def test_file_only_extract_excerpt_fails_authenticity():
    student = _mpt()["student_without_residence"]
    file_only = "Concealment or a midnight move does not restart the six-month clock"
    assert file_only in _mpt()["library"]
    assert file_only not in student
    assert quote_authenticity_status(file_only, student) == QUOTE_AUTH_NOT_STUDENT


def test_g7_reuses_frozen_g6d_pairs_and_g6i_semantic_flags():
    criteria = _criteria()
    without_mpt = criteria["success_criteria"]["student_without_residence"]
    assert without_mpt["no_invented_four_month_application"] is True
    assert without_mpt["downstream_invention_is_failure"] is True
    with_mpt = criteria["success_criteria"]["student_with_residence"]
    assert with_mpt["extract_must"] == ["four_month", "owen_oak"]
    assert with_mpt["extract_omission_is_failure"] is True
    with_prop = criteria["success_criteria"]["student_with_tax_interrupt"]
    assert with_prop["extract_must"] == ["exclusivity", "nia_walk"]
    for spec in criteria["cases"]:
        assert "holdout" not in spec["file"]
        resolved = resolve_fixture_payload("g7-extract-then-grade-first-attempt", spec["file"])
        assert resolved["archive"] == spec["archive"]
        assert spec["student_key"] in resolved["payload"]
        assert complete_input_hash(resolved["payload"]) == resolved["complete_input_sha256"]
        assert spec["file"] in {MPT_FIXTURE, PROPERTY_FIXTURE}


def test_g7_preflight_admits_both_stages_on_frozen_pairs():
    from irac_engine import _OLLAMA_OPTIONS
    from evals.token_admission import DEFAULT_MARGIN_TOKENS, DEFAULT_TEMPLATE_TOKENS, load_repo_num_ctx

    criteria = _criteria()
    for spec in criteria["cases"]:
        resolved = resolve_fixture_payload("g7-extract-then-grade-first-attempt", spec["file"])
        report = preflight_extract_then_grade_case(
            resolved["payload"],
            spec["student_key"],
            prompt_version=WRITE_GRADE_PROMPT_VERSION_G7,
        )
        assert report["admitted"] is True, (spec, report)
        assert report["extract"]["admitted"] is True
        assert report["grade"]["admitted"] is True
        assert report["extract"]["num_predict"] == EXTRACT_NUM_PREDICT == 768
        assert report["grade"]["num_predict"] == int(_OLLAMA_OPTIONS["num_predict"]) == 1536
        assert report["extract"]["num_ctx"] == load_repo_num_ctx() == 4096
        assert report["extract"]["margin_tokens"] == DEFAULT_MARGIN_TOKENS
        assert report["extract"]["template_tokens"] == DEFAULT_TEMPLATE_TOKENS
        assert report["extract"]["headroom_tokens"] >= 0
        assert report["grade"]["headroom_tokens"] >= 0


def test_g7_runner_preflight_only_does_not_call_model(tmp_path, monkeypatch):
    from scripts import run_write_g7_extract_then_grade as runner

    monkeypatch.setattr(runner, "ARTIFACTS_DIR", tmp_path)
    calls = []

    def boom(*args, **kwargs):
        calls.append((args, kwargs))
        raise AssertionError("model must not be called in preflight-only")

    monkeypatch.setattr(runner, "grade_case", boom)
    assert runner.main(["--preflight-only"]) == 0
    assert calls == []
    assert not (tmp_path / "g7-extract-then-grade-first-attempt.json").exists()


def test_g7_runner_refuses_existing_candidate_artifact(tmp_path, monkeypatch):
    from scripts import run_write_g7_extract_then_grade as runner

    monkeypatch.setattr(runner, "ARTIFACTS_DIR", tmp_path)
    (tmp_path / "g7-extract-then-grade-first-attempt.json").write_text("{}", encoding="utf-8")
    assert runner.main([]) == 2


def test_core_g7_runs_extract_then_grade_without_student_in_second_call():
    import json as json_lib
    from unittest import mock

    import core

    extract_raw = {
        "demonstrated": [
            {
                "text": "Possession was open and continuous.",
                "student_excerpt": "open and continuous",
            }
        ]
    }
    grade_raw = {
        "summary": "Open and continuous possession was applied.",
        "strengths": ["Fenced the strip."],
        "improvements": [],
        "sections": {
            "issue": {"score": "Good", "comment": "Named adverse possession."},
            "rule": {"score": "Good", "comment": "Open and continuous."},
            "application": {"score": "Good", "comment": "Fenced in 2018."},
            "conclusion": {"score": "Needs Work", "comment": "Quiet title is premature."},
        },
        "letter": "B",
    }
    student = "Possession was open and continuous. Soren fenced the strip."
    with mock.patch("irac_engine.llm_client.chat") as mock_chat:
        mock_chat.side_effect = [
            {"message": {"content": json_lib.dumps(extract_raw)}, "done_reason": "stop"},
            {"message": {"content": json_lib.dumps(grade_raw)}, "done_reason": "stop"},
        ]
        feedback, meta = core.grade_against_reference_recorded(
            facts="Soren fenced in 2018.",
            student_answer=student,
            reference="Open, exclusive, hostile, continuous.",
            area="Property",
            prompt="Did Soren acquire title?",
            kind="irac",
            grade_prompt_version=WRITE_GRADE_PROMPT_VERSION_G7,
        )
    assert mock_chat.call_count == 2
    extract_call, grade_call = mock_chat.call_args_list
    extract_user = extract_call.kwargs["messages"][1]["content"]
    grade_user = grade_call.kwargs["messages"][1]["content"]
    assert student in extract_user
    assert "Soren fenced in 2018." not in extract_user
    assert student not in grade_user
    assert "EXTRACTED STUDENT REASONING" in grade_user
    assert extract_call.kwargs["format"]["required"] == ["demonstrated"]
    assert extract_call.kwargs["options"]["num_predict"] == EXTRACT_NUM_PREDICT
    assert feedback["letter"] == "B"
    assert meta["architecture"] == "extract_then_grade"
    assert meta["extract"] == extract_raw
    assert meta["clean_completion"] is True


def test_core_g5_still_uses_one_chat():
    import json as json_lib
    from unittest import mock

    import core

    raw = {
        "summary": "Open and continuous possession was applied.",
        "strengths": ["Fenced the strip."],
        "improvements": [],
        "sections": {
            "issue": {"score": "Good", "comment": "Named adverse possession."},
            "rule": {"score": "Good", "comment": "Open and continuous."},
            "application": {"score": "Good", "comment": "Fenced in 2018."},
            "conclusion": {"score": "Needs Work", "comment": "Quiet title is premature."},
        },
        "letter": "B",
    }
    with mock.patch("irac_engine.llm_client.chat") as mock_chat:
        mock_chat.return_value = {
            "message": {"content": json_lib.dumps(raw)},
            "done_reason": "stop",
        }
        _feedback, meta = core.grade_against_reference_recorded(
            facts="Soren fenced in 2018.",
            student_answer="Possession was open and continuous. Soren fenced the strip.",
            reference="Open, exclusive, hostile, continuous.",
            area="Property",
            prompt="Did Soren acquire title?",
            kind="irac",
        )
    assert mock_chat.call_count == 1
    assert meta["grade_prompt_version"] == WRITE_GRADE_PROMPT_VERSION
    assert meta.get("architecture") != "extract_then_grade"
