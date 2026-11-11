"""G6h required sections. G6g stays unpromoted. Product contract unchanged."""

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
    WRITE_GRADE_PROMPT_VERSION_G6F,
    WRITE_GRADE_PROMPT_VERSION_G6G,
    WRITE_GRADE_PROMPT_VERSION_G6H,
    grade_system_prompt,
    write_clean_completion,
    write_feedback_json_schema,
)
from evals.write_grounding import (
    diagnostic_claim_id_issues,
    diagnostic_index_is_complete,
    excerpt_is_exact_student_quote,
    product_claims,
    project_required_sections,
    provenance_hits,
    required_sections_json_schema,
)
from evals.write_historical_inputs import complete_input_hash, resolve_fixture_payload
from evals.write_preflight import preflight_grade_case


CRITERIA_PATH = WRITE_DIR / "experiments" / "g6h-targeted-criteria.json"
MPT_FIXTURE = "experiments/g6d-grounding/mpt_residence.json"
PROPERTY_FIXTURE = "experiments/g6d-grounding/property_tax_interrupt.json"
MPT_PATH = WRITE_DIR / MPT_FIXTURE
PROPERTY_PATH = WRITE_DIR / PROPERTY_FIXTURE
G6G_ARTIFACT = Path(__file__).resolve().parent.parent / "evals" / "artifacts" / "g6g-unified-comments-first-attempt.json"


def _criteria() -> dict:
    return json.loads(CRITERIA_PATH.read_text(encoding="utf-8"))


def _mpt_payload() -> dict:
    return json.loads(MPT_PATH.read_text(encoding="utf-8"))


def _prop_payload() -> dict:
    return json.loads(PROPERTY_PATH.read_text(encoding="utf-8"))


def _section(score: str, comment: str, *, record_type: str, **extra) -> dict:
    item = {
        "score": score,
        "comment": comment,
        "record_type": record_type,
    }
    item.update(extra)
    return item


def _complete_mpt_sections() -> dict:
    excerpt = "Linden lacks power to modify while Oak remains the decree state"
    return {
        "task": _section("Excellent", "Answered the memo task.", record_type="praise", student_excerpt=excerpt),
        "library": _section("Good", "Paraphrased supplied rules.", record_type="praise", student_excerpt=excerpt),
        "application": _section(
            "Good",
            "Applied exclusive modification to Oak remaining the decree state.",
            record_type="praise",
            student_excerpt=excerpt,
        ),
        "conclusion": _section("Excellent", "Clear advice matching the task.", record_type="praise", student_excerpt=excerpt),
    }


def _complete_irac_sections() -> dict:
    return {
        "issue": _section(
            "Good",
            "Issue ok.",
            record_type="praise",
            student_excerpt="adverse possession",
        ),
        "rule": _section(
            "Good",
            "Rule ok.",
            record_type="praise",
            student_excerpt="open and continuous",
        ),
        "application": _section(
            "Good",
            "Application ok.",
            record_type="praise",
            student_excerpt="fenced",
        ),
        "conclusion": _section(
            "Good",
            "Conclusion ok.",
            record_type="criticism",
            kind="absence",
            required_reasoning="Qualify title.",
            student_excerpt="",
        ),
    }


def test_engine_default_and_g6g_stay_unpromoted():
    assert WRITE_GRADE_PROMPT_VERSION == "2026-09-10-g5"
    assert WRITE_GRADE_PROMPT_VERSION_G6F == "2026-09-11-g6f"
    assert WRITE_GRADE_PROMPT_VERSION_G6G == "2026-09-11-g6g"
    assert WRITE_GRADE_PROMPT_VERSION_G6H == "2026-09-12-g6h"
    g6g = grade_system_prompt("irac", version=WRITE_GRADE_PROMPT_VERSION_G6G)
    g6h = grade_system_prompt("irac", version=WRITE_GRADE_PROMPT_VERSION_G6H)
    assert "Fill diagnostic_evidence.claims" not in g6h
    assert '"claims"' not in g6h
    assert '"feedback"' not in g6h
    assert "do not emit a separate claims list" in g6h.lower()
    assert '"sections"' in g6h
    assert "issue" in g6h
    assert grade_system_prompt("irac") != g6h
    assert WRITE_GRADE_PROMPT_VERSION != WRITE_GRADE_PROMPT_VERSION_G6H
    assert "slot\":\"summary|strength|improvement|section" in g6g or "section_key" in g6g
    assert "section_key" not in g6h


def test_product_schema_still_has_no_claim_id_or_required_sections_wrapper():
    for kind in ("irac", "mpt"):
        product = write_feedback_json_schema(kind)
        assert "claim_id" not in product["properties"]
        assert "comments" not in product["properties"]
        assert "diagnostic_evidence" not in product["properties"]
        schema = required_sections_json_schema(kind)
        assert schema["required"] == ["letter", "comments", "sections"]
        assert "feedback" not in schema["properties"]
        assert "claims" not in schema["properties"]
        comment = schema["properties"]["comments"]["items"]
        assert comment["properties"]["slot"]["enum"] == ["summary", "strength", "improvement"]
        assert "id" not in comment.get("properties", {})
        assert "claim_id" not in comment.get("properties", {})
        sections = schema["properties"]["sections"]
        keys = ("issue", "rule", "application", "conclusion") if kind == "irac" else (
            "task",
            "library",
            "application",
            "conclusion",
        )
        assert sections["required"] == list(keys)
        for key in keys:
            item = sections["properties"][key]
            assert item["required"] == ["score", "comment", "record_type"]
            assert item["properties"]["comment"]["minLength"] == 1


def test_projection_assigns_ids_and_copies_keyed_sections_into_write_feedback():
    raw = {
        "letter": "B+",
        "comments": [
            {
                "slot": "summary",
                "text": "Linden lacks power to modify.",
                "record_type": "praise",
                "student_excerpt": "Linden lacks power to modify while Oak remains the decree state",
            },
            {
                "slot": "strength",
                "text": "Credits exclusive modification.",
                "record_type": "praise",
                "student_excerpt": "Linden’s modification statute is exclusive.",
            },
            {
                "slot": "improvement",
                "text": "Could label the teaching optional.",
                "record_type": "criticism",
                "kind": "absence",
                "required_reasoning": "Optional teaching must be labeled optional.",
                "student_excerpt": "",
            },
        ],
        "sections": _complete_mpt_sections(),
    }
    projected = project_required_sections(raw, "mpt")
    feedback = projected["feedback"]
    assert set(feedback) == {"summary", "strengths", "improvements", "sections", "letter"}
    assert feedback["summary"] == "Linden lacks power to modify."
    assert feedback["strengths"] == ["Credits exclusive modification."]
    assert feedback["improvements"] == ["Could label the teaching optional."]
    assert feedback["letter"] == "B+"
    assert feedback["sections"]["application"]["comment"].startswith("Applied exclusive")
    evidence = projected["diagnostic_evidence"]
    by_id = {item["id"]: item for item in evidence["claims"]}
    assert by_id["summary:0"]["text"] == feedback["summary"]
    assert by_id["strength:0"]["text"] == feedback["strengths"][0]
    assert by_id["improvement:0"]["text"] == feedback["improvements"][0]
    assert by_id["section:application"]["text"] == feedback["sections"]["application"]["comment"]
    assert evidence["praises"][0]["claim_id"] == "summary:0"
    assert evidence["omission_criticisms"][0]["claim_id"] == "improvement:0"
    assert diagnostic_index_is_complete(
        diagnostic_claim_id_issues(feedback=feedback, evidence=evidence, kind="mpt")
    )
    assert projected["structural_attachment_complete"] is True
    assert projected["structural_issues"] == []


def test_missing_section_is_not_manufactured():
    sections = _complete_irac_sections()
    del sections["application"]
    raw = {
        "letter": "B",
        "comments": [
            {
                "slot": "summary",
                "text": "Open and continuous were applied.",
                "record_type": "praise",
                "student_excerpt": "open and continuous",
            },
            {
                "slot": "section",
                "section_key": "application",
                "score": "Excellent",
                "text": "Manufactured from comments array.",
                "record_type": "praise",
                "student_excerpt": "fenced",
            },
        ],
        "sections": sections,
    }
    projected = project_required_sections(raw, "irac")
    assert "application" not in projected["feedback"]["sections"]
    assert "Manufactured from comments array." not in json.dumps(projected["feedback"])
    assert any("missing section application" in item for item in projected["structural_issues"])
    assert any("section comments in comments array are ignored" in item for item in projected["structural_issues"])
    assert projected["structural_attachment_complete"] is False
    assert write_clean_completion(
        parse_ok=True,
        parse_repaired=False,
        done_reason="stop",
        feedback=projected["feedback"],
        kind="irac",
    ) is False


def test_invalid_key_score_and_empty_comment_fail_without_fill():
    sections = _complete_mpt_sections()
    sections["library"] = _section("Superb", "Paraphrased supplied rules.", record_type="praise", student_excerpt="exclusive")
    sections["application"] = _section("Good", "   ", record_type="praise", student_excerpt="exclusive")
    sections["damages"] = _section("Good", "Invented section.", record_type="praise", student_excerpt="exclusive")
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
        "sections": sections,
    }
    projected = project_required_sections(raw, "mpt")
    issues = projected["structural_issues"]
    assert any("invalid score" in item and "library" in item for item in issues)
    assert any("empty comment" in item and "application" in item for item in issues)
    assert any("unknown section_key damages" in item for item in issues)
    assert "damages" not in projected["feedback"]["sections"]
    assert projected["feedback"]["sections"].get("application", {}).get("comment", "") == ""
    assert projected["structural_attachment_complete"] is False
    assert "Invented section." not in json.dumps(projected["feedback"]["sections"])


def test_code_built_index_matches_product_and_ignores_separate_feedback_object():
    raw = {
        "letter": "B",
        "feedback": {
            "summary": "Separately generated summary must not be used.",
            "strengths": ["Dropped extra strength."],
            "improvements": [],
            "sections": {},
            "letter": "A",
        },
        "comments": [
            {
                "slot": "summary",
                "text": "Projected summary.",
                "record_type": "praise",
                "student_excerpt": "Linden lacks power to modify",
            }
        ],
        "sections": _complete_mpt_sections(),
    }
    projected = project_required_sections(raw, "mpt")
    assert projected["feedback"]["summary"] == "Projected summary."
    assert projected["feedback"]["letter"] == "B"
    assert "Dropped extra strength." not in projected["feedback"]["strengths"]
    assert any("separate feedback" in item for item in projected["structural_issues"])
    claims = product_claims(projected["feedback"], kind="mpt")
    assert [item["text"] for item in projected["diagnostic_evidence"]["claims"]] == [
        item["text"] for item in claims
    ]


def test_summary_sentence_split_still_attaches_every_summary_claim():
    summary = (
        "Linden's modification statute is exclusive. Even if a best-interests hearing "
        "in Linden would be fairer, Linden lacks power to modify."
    )
    raw = {
        "letter": "A",
        "comments": [
            {
                "slot": "summary",
                "text": summary,
                "record_type": "praise",
                "student_excerpt": "Linden's modification statute is exclusive.",
            }
        ],
        "sections": _complete_mpt_sections(),
    }
    projected = project_required_sections(raw, "mpt")
    feedback = projected["feedback"]
    claims = product_claims(feedback, kind="mpt")
    summary_ids = [item["id"] for item in claims if item["location"] == "summary"]
    assert len(summary_ids) >= 2
    attached = {
        item["claim_id"]
        for item in projected["diagnostic_evidence"]["praises"]
        if item["claim_id"].startswith("summary:")
    }
    assert set(summary_ids) <= attached
    issues = diagnostic_claim_id_issues(
        feedback=feedback,
        evidence=projected["diagnostic_evidence"],
        kind="mpt",
    )
    assert diagnostic_index_is_complete(issues)
    assert projected["structural_attachment_complete"] is True


def test_hostility_comment_is_preserved_and_quote_match_is_not_support():
    payload = _prop_payload()
    student = payload["student_with_tax_interrupt"]
    application_text = (
        "The student effectively applies the facts to openness, continuity, "
        "exclusivity, and hostility (via tax payment/fence)."
    )
    exclusivity_excerpt = "Taxes and the fence show Soren was not sharing the strip."
    sections = _complete_irac_sections()
    sections["application"] = _section(
        "Excellent",
        application_text,
        record_type="praise",
        student_excerpt=exclusivity_excerpt,
    )
    raw = {
        "letter": "B",
        "comments": [
            {
                "slot": "summary",
                "text": "Open and continuous were applied; hostility was attributed through taxes and the fence.",
                "record_type": "praise",
                "student_excerpt": exclusivity_excerpt,
            },
            {
                "slot": "strength",
                "text": "Good factual inference on exclusivity: 'Taxes and the fence show Soren was not sharing the strip.'",
                "record_type": "praise",
                "student_excerpt": exclusivity_excerpt,
            },
        ],
        "sections": sections,
    }
    projected = project_required_sections(raw, "irac")
    assert projected["feedback"]["sections"]["application"]["comment"] == application_text
    assert projected["feedback"]["sections"]["application"]["score"] == "Excellent"
    assert "not sharing" in projected["feedback"]["strengths"][0]
    hits = provenance_hits(projected["diagnostic_evidence"], student)
    exclusivity_hits = [item for item in hits["praises"] if item["student_excerpt"] == exclusivity_excerpt]
    assert exclusivity_hits
    assert all(item["excerpt_in_student"] is True for item in exclusivity_hits)
    assert hits["quality_verdict"] is None
    assert hits["entailment"] is None
    assert excerpt_is_exact_student_quote(exclusivity_excerpt, student) is True


def test_live_students_untouched_and_g6h_reuses_g6d_fixtures():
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
    criteria = _criteria()
    assert criteria["engine_default_prompt_version"] == WRITE_GRADE_PROMPT_VERSION
    assert criteria["grade_prompt_version_target"] == WRITE_GRADE_PROMPT_VERSION_G6H
    assert criteria["g6g_prompt_version"] == WRITE_GRADE_PROMPT_VERSION_G6G
    assert criteria["candidate_artifact"] == "g6h-required-sections-first-attempt.json"
    assert "g6g-unified-comments-first-attempt.json" in criteria["do_not_overwrite"]
    assert criteria["does_not_optimize_letters"] is True
    assert criteria["not_human_gold"] is True
    assert criteria["stop_live_generation"] is True
    assert criteria["do_not_start_g6i_to_require_kind"] is True
    assert criteria["working_diagnostic_contract"].endswith("g6h-diagnostic-contract-2026-09-12.md")
    assert criteria["diagnostic_accepted"] is False
    assert criteria["grading_quality_accepted"] is False
    assert "g6h-required-sections-first-attempt.json" in criteria["do_not_overwrite"]
    for spec in criteria["cases"]:
        assert "holdout" not in spec["file"]
        resolved = resolve_fixture_payload("g6h-required-sections-first-attempt", spec["file"])
        assert resolved["archive"] == spec["archive"]
        assert spec["student_key"] in resolved["payload"]
        assert complete_input_hash(resolved["payload"]) == resolved["complete_input_sha256"]
        assert spec["file"] in {MPT_FIXTURE, PROPERTY_FIXTURE}


def test_g6h_preflight_admits_candidate_on_frozen_pairs():
    from irac_engine import _OLLAMA_OPTIONS
    from evals.token_admission import DEFAULT_MARGIN_TOKENS, DEFAULT_TEMPLATE_TOKENS, load_repo_num_ctx

    criteria = _criteria()
    for spec in criteria["cases"]:
        resolved = resolve_fixture_payload("g6h-required-sections-first-attempt", spec["file"])
        report = preflight_grade_case(
            resolved["payload"],
            spec["student_key"],
            prompt_version=WRITE_GRADE_PROMPT_VERSION_G6H,
        )
        assert report["num_ctx"] == load_repo_num_ctx() == 4096
        assert report["num_predict"] == int(_OLLAMA_OPTIONS["num_predict"]) == 1536
        assert report["margin_tokens"] == DEFAULT_MARGIN_TOKENS
        assert report["template_tokens"] == DEFAULT_TEMPLATE_TOKENS
        assert report["admitted"] is True, (spec, report)
        assert report["headroom_tokens"] >= 0


def test_g6h_runner_preflight_only_does_not_call_model(tmp_path, monkeypatch):
    from scripts import run_write_g6h_required_sections as runner

    monkeypatch.setattr(runner, "ARTIFACTS_DIR", tmp_path)
    calls = []

    def boom(*args, **kwargs):
        calls.append((args, kwargs))
        raise AssertionError("model must not be called in preflight-only")

    monkeypatch.setattr(runner, "run_case", boom)
    assert runner.main(["--preflight-only"]) == 0
    assert calls == []
    assert not (tmp_path / "g6h-required-sections-first-attempt.json").exists()


def test_g6h_runner_refuses_existing_candidate_artifact(tmp_path, monkeypatch):
    from scripts import run_write_g6h_required_sections as runner

    monkeypatch.setattr(runner, "ARTIFACTS_DIR", tmp_path)
    (tmp_path / "g6h-required-sections-first-attempt.json").write_text("{}", encoding="utf-8")
    assert runner.main([]) == 2


def test_g6g_artifact_was_not_overwritten():
    assert G6G_ARTIFACT.is_file()
    payload = json.loads(G6G_ARTIFACT.read_text(encoding="utf-8"))
    assert payload.get("grade_prompt_version") == "2026-09-11-g6g"


def test_core_g6h_uses_required_sections_schema_and_keeps_raw_output():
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
        "sections": _complete_irac_sections(),
    }
    with mock.patch("irac_engine.llm_client.chat") as mock_chat:
        mock_chat.return_value = {
            "message": {"content": json_lib.dumps(raw)},
            "done_reason": "stop",
        }
        feedback, meta = core.grade_against_reference_recorded(
            facts="Soren fenced in 2018.",
            student_answer="Possession was open and continuous. Soren fenced the strip.",
            reference="Open, exclusive, hostile, continuous.",
            area="Property",
            prompt="Did Soren acquire title?",
            kind="irac",
            grade_prompt_version=WRITE_GRADE_PROMPT_VERSION_G6H,
            diagnostic_evidence=True,
        )
    schema = mock_chat.call_args.kwargs["format"]
    assert schema["required"] == ["letter", "comments", "sections"]
    assert "feedback" not in schema["properties"]
    assert feedback["letter"] == "B"
    assert feedback["summary"] == "Open and continuous were applied."
    assert feedback["sections"]["issue"]["comment"] == "Issue ok."
    assert meta["raw_response"] == json_lib.dumps(raw)
    assert meta["structural_attachment_complete"] is True
    assert write_clean_completion(
        parse_ok=meta["parse_ok"],
        parse_repaired=False,
        done_reason="stop",
        feedback=feedback,
        kind="irac",
    ) is True
