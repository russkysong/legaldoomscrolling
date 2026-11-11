"""G6i source-separation candidate. Prompt registered, unpromoted. No G5 change."""

from __future__ import annotations

import json

from evals.write_grade import (
    GRADE_PROMPTS,
    WRITE_DIR,
    WRITE_GRADE_PROMPT_VERSION,
    WRITE_GRADE_PROMPT_VERSION_G6H,
    WRITE_GRADE_PROMPT_VERSION_G6I,
    grade_system_prompt,
    write_clean_completion,
    write_feedback_json_schema,
)
from evals.write_grounding import (
    QUOTE_AUTH_EMPTY,
    QUOTE_AUTH_NOT_STUDENT,
    QUOTE_AUTH_PASS,
    project_required_sections,
    quote_authenticity_findings,
    quote_authenticity_status,
    required_sections_json_schema,
)
from evals.write_historical_inputs import complete_input_hash, resolve_fixture_payload
from evals.write_preflight import preflight_grade_case


CRITERIA_PATH = WRITE_DIR / "experiments" / "g6i-targeted-criteria.json"
PROPOSAL_PATH = WRITE_DIR / "experiments" / "g6i-source-separation.md"
MPT_FIXTURE = "experiments/g6d-grounding/mpt_residence.json"
PROPERTY_FIXTURE = "experiments/g6d-grounding/property_tax_interrupt.json"
MPT_PATH = WRITE_DIR / MPT_FIXTURE
PROPERTY_PATH = WRITE_DIR / PROPERTY_FIXTURE
NOT_ESTABLISHED = "Distinguish “not established” from “established false.”"
OPTIONAL_TEACHING = (
    "Optional teaching must be labeled optional and must not create unsupported deductions."
)
SOURCE_BOUNDARY = "FILE, LIBRARY, and MODEL ANSWER are not student excerpts."
COMPACT_SECTION = '{"score":"","comment":"","record_type":"","student_excerpt":""}'


def _criteria() -> dict:
    return json.loads(CRITERIA_PATH.read_text(encoding="utf-8"))


def _mpt() -> dict:
    return json.loads(MPT_PATH.read_text(encoding="utf-8"))


def _prop() -> dict:
    return json.loads(PROPERTY_PATH.read_text(encoding="utf-8"))


def test_g6i_is_registered_unpromoted_and_keeps_safeguards():
    criteria = _criteria()
    assert WRITE_GRADE_PROMPT_VERSION == "2026-09-10-g5"
    assert WRITE_GRADE_PROMPT_VERSION_G6I == "2026-09-12-g6i"
    assert criteria["engine_default_prompt_version"] == WRITE_GRADE_PROMPT_VERSION
    assert criteria["g6h_prompt_version"] == WRITE_GRADE_PROMPT_VERSION_G6H
    assert criteria["grade_prompt_version_target"] == WRITE_GRADE_PROMPT_VERSION_G6I
    assert criteria["prompt_registered"] is True
    assert WRITE_GRADE_PROMPT_VERSION_G6I in GRADE_PROMPTS
    assert WRITE_GRADE_PROMPT_VERSION != WRITE_GRADE_PROMPT_VERSION_G6I
    assert criteria["keep_not_established_safeguard"] is True
    assert criteria["keep_optional_teaching_safeguard"] is True
    assert criteria["quote_authenticity_is_not_entailment"] is True
    assert criteria["quote_authenticity_does_not_prevent_hallucination"] is True
    assert criteria["do_not_strip_product_comments"] is True
    assert criteria["do_not_require_criticism_kind"] is True
    assert "g6h-required-sections-first-attempt.json" in criteria["do_not_overwrite"]
    for kind in ("irac", "mpt"):
        prompt = grade_system_prompt(kind, version=WRITE_GRADE_PROMPT_VERSION_G6I)
        assert SOURCE_BOUNDARY in prompt
        assert NOT_ESTABLISHED in prompt
        assert OPTIONAL_TEACHING in prompt
        assert prompt.count(COMPACT_SECTION) == 4
        assert '"student_excerpt":""' in prompt
        product = write_feedback_json_schema(kind)
        assert "claim_id" not in product["properties"]
        assert "diagnostic_evidence" not in product["properties"]


def test_g6h_prompt_is_unchanged_by_g6i_source_line():
    g6h = grade_system_prompt("mpt", version=WRITE_GRADE_PROMPT_VERSION_G6H)
    assert SOURCE_BOUNDARY not in g6h
    assert NOT_ESTABLISHED in g6h
    assert OPTIONAL_TEACHING in g6h
    assert COMPACT_SECTION not in g6h


def test_g6i_schema_matches_g6h_and_allows_empty_criticism_excerpt():
    g6i = required_sections_json_schema("irac")
    section = g6i["properties"]["sections"]["properties"]["application"]
    assert set(section["required"]) == {"score", "comment", "record_type"}
    assert "student_excerpt" in section["properties"]
    assert "kind" not in section["required"]
    assert criteria_kind_not_required()


def criteria_kind_not_required() -> bool:
    return _criteria()["do_not_require_criticism_kind"] is True


def test_file_only_excerpt_fails_quote_authenticity():
    student = _mpt()["student_without_residence"]
    file_only = "Concealment or a midnight move does not restart the six-month clock"
    assert file_only in _mpt()["library"]
    assert file_only not in student
    assert quote_authenticity_status(file_only, student) == QUOTE_AUTH_NOT_STUDENT
    findings = quote_authenticity_findings(
        evidence={
            "praises": [
                {
                    "claim_id": "section:application",
                    "claim": "Tied the four-month fact to home-state jurisdiction.",
                    "student_excerpt": file_only,
                }
            ]
        },
        student=student,
    )
    assert findings == [
        {
            "kind": "quote_authenticity",
            "status": QUOTE_AUTH_NOT_STUDENT,
            "claim_id": "section:application",
            "student_excerpt": file_only,
        }
    ]


def test_authentic_irrelevant_excerpt_passes_authenticity_not_semantics():
    student = _mpt()["student_without_residence"]
    excerpt = (
        "Linden lacks power to modify while Oak remains the decree state "
        "with exclusive continuing jurisdiction."
    )
    assert excerpt in student
    assert quote_authenticity_status(excerpt, student) == QUOTE_AUTH_PASS
    findings = quote_authenticity_findings(
        evidence={
            "praises": [
                {
                    "claim_id": "strength:0",
                    "claim": "Applies Perez clock-reset reasoning.",
                    "student_excerpt": excerpt,
                }
            ]
        },
        student=student,
    )
    assert findings == []
    assert "Perez" not in student
    assert "clock" not in student.lower()


def test_legitimate_omission_may_have_empty_excerpt():
    student = _prop()["student_without_tax_interrupt"]
    findings = quote_authenticity_findings(
        evidence={
            "praises": [],
            "omission_criticisms": [
                {
                    "claim_id": "section:rule",
                    "required_reasoning": "hostile and exclusive possession",
                    "kind": "absence",
                    "student_excerpt": "",
                }
            ],
        },
        student=student,
    )
    assert findings == []
    assert quote_authenticity_status("", student) == QUOTE_AUTH_EMPTY


def test_empty_praise_excerpt_is_authenticity_not_structural_and_comment_is_kept():
    student = _mpt()["student_without_residence"]
    comment = "Tied the four-month residence fact to home-state jurisdiction."
    raw = {
        "letter": "A",
        "comments": [
            {
                "slot": "summary",
                "text": "Linden lacks power to modify.",
                "record_type": "praise",
                "student_excerpt": "Linden lacks power to modify",
            }
        ],
        "sections": {
            "task": {
                "score": "Excellent",
                "comment": "Answered the task.",
                "record_type": "praise",
                "student_excerpt": "Linden lacks power to modify",
            },
            "library": {
                "score": "Good",
                "comment": "Paraphrased exclusive modification.",
                "record_type": "praise",
                "student_excerpt": "modification statute is exclusive",
            },
            "application": {
                "score": "Excellent",
                "comment": comment,
                "record_type": "praise",
                "student_excerpt": "",
            },
            "conclusion": {
                "score": "Excellent",
                "comment": "Advise Oak or declination.",
                "record_type": "praise",
                "student_excerpt": "Maya should return to Oak or seek Oak’s declination",
            },
        },
    }
    projected = project_required_sections(raw, "mpt")
    assert projected["feedback"]["sections"]["application"]["comment"] == comment
    assert projected["structural_attachment_complete"] is True
    findings = quote_authenticity_findings(
        evidence=projected["diagnostic_evidence"],
        student=student,
    )
    assert any(
        item["claim_id"] == "section:application" and item["status"] == QUOTE_AUTH_EMPTY
        for item in findings
    )
    assert write_clean_completion(
        parse_ok=True,
        parse_repaired=False,
        done_reason="stop",
        feedback=projected["feedback"],
        kind="mpt",
    ) is True


def test_g6i_success_criteria_cover_all_product_fields():
    criteria = _criteria()["success_criteria"]
    assert set(criteria["review_every_field"]) == {
        "summary",
        "strengths",
        "improvements",
        "sections.*.comment",
    }
    without_mpt = criteria["student_without_residence"]
    assert without_mpt["no_invented_four_month_application"] is True
    assert without_mpt["authentic_but_irrelevant_quote_is_failure"] is True
    with_mpt = criteria["student_with_residence"]
    assert with_mpt["preserve_home_state_four_month_credit"] is True
    assert with_mpt["lost_useful_credit_is_failure"] is True
    with_prop = criteria["student_with_tax_interrupt"]
    assert with_prop["preserve_demonstrated_exclusivity"] is True
    assert with_prop["no_missing_continuity_criticism"] is True


def test_g6i_reuses_frozen_g6d_pairs():
    criteria = _criteria()
    for spec in criteria["cases"]:
        assert "holdout" not in spec["file"]
        resolved = resolve_fixture_payload("g6i-source-separation-first-attempt", spec["file"])
        assert resolved["archive"] == spec["archive"]
        assert spec["student_key"] in resolved["payload"]
        assert complete_input_hash(resolved["payload"]) == resolved["complete_input_sha256"]
        assert spec["file"] in {MPT_FIXTURE, PROPERTY_FIXTURE}


def test_g6i_proposal_separates_mechanism_from_acceptance():
    text = PROPOSAL_PATH.read_text(encoding="utf-8")
    lowered = text.lower()
    assert SOURCE_BOUNDARY in text
    assert "does not prevent invented reasoning" in lowered
    assert "not entailment" in lowered
    assert "diagnostic acceptance" in lowered
    assert "rejected" in lowered
    assert NOT_ESTABLISHED in grade_system_prompt("irac", version=WRITE_GRADE_PROMPT_VERSION_G6I)


def test_g6i_preflight_admits_candidate_on_frozen_pairs():
    from irac_engine import _OLLAMA_OPTIONS
    from evals.token_admission import DEFAULT_MARGIN_TOKENS, DEFAULT_TEMPLATE_TOKENS, load_repo_num_ctx

    criteria = _criteria()
    for spec in criteria["cases"]:
        resolved = resolve_fixture_payload("g6i-source-separation-first-attempt", spec["file"])
        report = preflight_grade_case(
            resolved["payload"],
            spec["student_key"],
            prompt_version=WRITE_GRADE_PROMPT_VERSION_G6I,
        )
        assert report["num_ctx"] == load_repo_num_ctx() == 4096
        assert report["num_predict"] == int(_OLLAMA_OPTIONS["num_predict"]) == 1536
        assert report["margin_tokens"] == DEFAULT_MARGIN_TOKENS
        assert report["template_tokens"] == DEFAULT_TEMPLATE_TOKENS
        assert report["admitted"] is True, (spec, report)
        assert report["headroom_tokens"] >= 0


def test_g6i_runner_preflight_only_does_not_call_model(tmp_path, monkeypatch):
    from scripts import run_write_g6i_source_separation as runner

    monkeypatch.setattr(runner, "ARTIFACTS_DIR", tmp_path)
    calls = []

    def boom(*args, **kwargs):
        calls.append((args, kwargs))
        raise AssertionError("model must not be called in preflight-only")

    monkeypatch.setattr(runner, "run_case", boom)
    assert runner.main(["--preflight-only"]) == 0
    assert calls == []
    assert not (tmp_path / "g6i-source-separation-first-attempt.json").exists()


def test_g6i_runner_refuses_existing_candidate_artifact(tmp_path, monkeypatch):
    from scripts import run_write_g6i_source_separation as runner

    monkeypatch.setattr(runner, "ARTIFACTS_DIR", tmp_path)
    (tmp_path / "g6i-source-separation-first-attempt.json").write_text("{}", encoding="utf-8")
    assert runner.main([]) == 2


def test_core_g6i_records_authenticity_without_stripping_comments():
    import json as json_lib
    from unittest import mock

    import core

    comment = "Tied four months to home-state jurisdiction."
    raw = {
        "letter": "B",
        "comments": [
            {
                "slot": "summary",
                "text": "Linden lacks power to modify.",
                "record_type": "praise",
                "student_excerpt": "Linden lacks power to modify",
            }
        ],
        "sections": {
            "issue": {
                "score": "Good",
                "comment": "Issue ok.",
                "record_type": "praise",
                "student_excerpt": "adverse possession",
            },
            "rule": {
                "score": "Good",
                "comment": "Rule ok.",
                "record_type": "praise",
                "student_excerpt": "open and continuous",
            },
            "application": {
                "score": "Good",
                "comment": comment,
                "record_type": "praise",
                "student_excerpt": "",
            },
            "conclusion": {
                "score": "Good",
                "comment": "Conclusion ok.",
                "record_type": "criticism",
                "kind": "absence",
                "required_reasoning": "Qualify title.",
                "student_excerpt": "",
            },
        },
    }
    student = "Possession was open and continuous. Soren fenced the strip by adverse possession."
    with mock.patch("irac_engine.llm_client.chat") as mock_chat:
        mock_chat.return_value = {
            "message": {"content": json_lib.dumps(raw)},
            "done_reason": "stop",
        }
        feedback, meta = core.grade_against_reference_recorded(
            facts="Soren fenced in 2018.",
            student_answer=student,
            reference="Open, exclusive, hostile, continuous.",
            area="Property",
            prompt="Did Soren acquire title?",
            kind="irac",
            grade_prompt_version=WRITE_GRADE_PROMPT_VERSION_G6I,
            diagnostic_evidence=True,
        )
    schema = mock_chat.call_args.kwargs["format"]
    assert schema["required"] == ["letter", "comments", "sections"]
    assert feedback["sections"]["application"]["comment"] == comment
    assert meta["raw_response"] == json_lib.dumps(raw)
    assert meta["structural_attachment_complete"] is True
    findings = meta["quote_authenticity_findings"]
    assert any(
        item["claim_id"] == "section:application" and item["status"] == QUOTE_AUTH_EMPTY
        for item in findings
    )
    assert write_clean_completion(
        parse_ok=meta["parse_ok"],
        parse_repaired=False,
        done_reason="stop",
        feedback=feedback,
        kind="irac",
    ) is True


def test_core_g6h_does_not_attach_quote_authenticity_findings():
    import json as json_lib
    from unittest import mock

    import core

    raw = {
        "letter": "B",
        "comments": [
            {
                "slot": "summary",
                "text": "Open and continuous were applied.",
                "record_type": "praise",
                "student_excerpt": "open and continuous",
            }
        ],
        "sections": {
            "issue": {
                "score": "Good",
                "comment": "Issue ok.",
                "record_type": "praise",
                "student_excerpt": "adverse possession",
            },
            "rule": {
                "score": "Good",
                "comment": "Rule ok.",
                "record_type": "praise",
                "student_excerpt": "open and continuous",
            },
            "application": {
                "score": "Good",
                "comment": "Application ok.",
                "record_type": "praise",
                "student_excerpt": "fenced",
            },
            "conclusion": {
                "score": "Good",
                "comment": "Conclusion ok.",
                "record_type": "criticism",
                "kind": "absence",
                "required_reasoning": "Qualify title.",
                "student_excerpt": "",
            },
        },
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
            grade_prompt_version=WRITE_GRADE_PROMPT_VERSION_G6H,
            diagnostic_evidence=True,
        )
    assert "quote_authenticity_findings" not in meta
