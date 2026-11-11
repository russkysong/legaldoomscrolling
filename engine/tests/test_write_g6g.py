"""G6g unified comments. G6f stays unpromoted. Product contract unchanged."""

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
    grade_system_prompt,
    write_clean_completion,
    write_feedback_json_schema,
)
from evals.write_grounding import (
    diagnostic_claim_id_issues,
    diagnostic_index_is_complete,
    excerpt_is_exact_student_quote,
    product_claims,
    project_unified_comments,
    provenance_hits,
    unified_comments_json_schema,
)
from evals.write_historical_inputs import complete_input_hash, resolve_fixture_payload
from evals.write_preflight import preflight_grade_case


CRITERIA_PATH = WRITE_DIR / "experiments" / "g6g-targeted-criteria.json"
MPT_FIXTURE = "experiments/g6d-grounding/mpt_residence.json"
PROPERTY_FIXTURE = "experiments/g6d-grounding/property_tax_interrupt.json"
MPT_PATH = WRITE_DIR / MPT_FIXTURE
PROPERTY_PATH = WRITE_DIR / PROPERTY_FIXTURE


def _criteria() -> dict:
    return json.loads(CRITERIA_PATH.read_text(encoding="utf-8"))


def _mpt_payload() -> dict:
    return json.loads(MPT_PATH.read_text(encoding="utf-8"))


def _prop_payload() -> dict:
    return json.loads(PROPERTY_PATH.read_text(encoding="utf-8"))


def _section(slot_key: str, score: str, text: str, *, record_type: str, **extra) -> dict:
    item = {
        "slot": "section",
        "section_key": slot_key,
        "score": score,
        "text": text,
        "record_type": record_type,
    }
    item.update(extra)
    return item


def _complete_mpt_sections() -> list[dict]:
    student = _mpt_payload()["student_without_residence"]
    excerpt = "Linden lacks power to modify while Oak remains the decree state"
    return [
        _section("task", "Excellent", "Answered the memo task.", record_type="praise", student_excerpt=excerpt),
        _section("library", "Good", "Paraphrased supplied rules.", record_type="praise", student_excerpt=excerpt),
        _section(
            "application",
            "Good",
            "Applied exclusive modification to Oak remaining the decree state.",
            record_type="praise",
            student_excerpt=excerpt,
        ),
        _section("conclusion", "Excellent", "Clear advice matching the task.", record_type="praise", student_excerpt=excerpt),
    ]


def test_engine_default_and_g6f_stay_unpromoted():
    assert WRITE_GRADE_PROMPT_VERSION == "2026-09-10-g5"
    assert WRITE_GRADE_PROMPT_VERSION_G6F == "2026-09-11-g6f"
    assert WRITE_GRADE_PROMPT_VERSION_G6G == "2026-09-11-g6g"
    g6f = grade_system_prompt("irac", version=WRITE_GRADE_PROMPT_VERSION_G6F)
    g6g = grade_system_prompt("irac", version=WRITE_GRADE_PROMPT_VERSION_G6G)
    assert "Fill diagnostic_evidence.claims" in g6f
    assert "Fill diagnostic_evidence.claims" not in g6g
    assert '"claims"' not in g6g
    assert '"feedback"' not in g6g
    assert "do not emit a separate claims list" in g6g.lower()
    assert grade_system_prompt("irac") != g6g
    assert WRITE_GRADE_PROMPT_VERSION != WRITE_GRADE_PROMPT_VERSION_G6G


def test_product_schema_still_has_no_claim_id_or_comments_array():
    for kind in ("irac", "mpt"):
        product = write_feedback_json_schema(kind)
        assert "claim_id" not in product["properties"]
        assert "comments" not in product["properties"]
        assert "diagnostic_evidence" not in product["properties"]
        unified = unified_comments_json_schema(kind)
        assert unified["required"] == ["letter", "comments"]
        assert "feedback" not in unified["properties"]
        assert "claims" not in unified["properties"]
        comment = unified["properties"]["comments"]["items"]
        assert "slot" in comment["required"]
        assert "text" in comment["required"]
        assert "record_type" in comment["required"]
        assert "id" not in comment.get("properties", {})
        assert "claim_id" not in comment.get("properties", {})


def test_projection_assigns_ids_and_copies_text_into_write_feedback():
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
            *_complete_mpt_sections(),
        ],
    }
    projected = project_unified_comments(raw, "mpt")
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
            },
            *_complete_mpt_sections(),
        ],
    }
    projected = project_unified_comments(raw, "mpt")
    assert projected["feedback"]["summary"] == "Projected summary."
    assert projected["feedback"]["letter"] == "B"
    assert "Dropped extra strength." not in projected["feedback"]["strengths"]
    assert any("separate feedback" in item for item in projected["structural_issues"])
    claims = product_claims(projected["feedback"], kind="mpt")
    assert [item["text"] for item in projected["diagnostic_evidence"]["claims"]] == [
        item["text"] for item in claims
    ]


def test_missing_adjacent_record_fails_diagnostic_not_product_parse():
    raw = {
        "letter": "B",
        "comments": [
            {"slot": "summary", "text": "Linden lacks power to modify.", "record_type": "praise", "student_excerpt": "Linden lacks power to modify"},
            {"slot": "strength", "text": "Keeps valid exclusive-statute credit.", "record_type": "praise", "student_excerpt": "modification statute is exclusive"},
            *_complete_mpt_sections()[:-1],
            {
                "slot": "section",
                "section_key": "conclusion",
                "score": "Excellent",
                "text": "Clear advice matching the task.",
            },
        ],
    }
    projected = project_unified_comments(raw, "mpt")
    feedback = projected["feedback"]
    assert feedback["sections"]["conclusion"]["comment"] == "Clear advice matching the task."
    assert any("no adjacent record" in item for item in projected["structural_issues"])
    assert projected["structural_attachment_complete"] is False
    assert write_clean_completion(
        parse_ok=True,
        parse_repaired=False,
        done_reason="stop",
        feedback=feedback,
        kind="mpt",
    ) is True


def test_perez_excerpt_attaches_to_its_own_comment_id():
    perez_text = (
        "Accurately applied the rule that a unilateral move does not reset the clock "
        "(citing Perez v. Hale implicitly by rejecting the move's effect)."
    )
    exclusive_excerpt = (
        "Linden's modification statute is exclusive. Even if a best-interests hearing "
        "in Linden would be fairer to Maya after the move, Linden lacks power to modify "
        "while Oak remains the decree state with exclusive continuing jurisdiction."
    )
    four_month = "Noah has lived in Linden only four months, so Linden is not his home state."
    raw = {
        "letter": "A",
        "comments": [
            {
                "slot": "summary",
                "text": "Linden lacks power to modify; Maya must go to Oak.",
                "record_type": "praise",
                "student_excerpt": four_month,
            },
            {
                "slot": "strength",
                "text": "Correctly identified that Linden is not the home state because Noah has lived there only four months.",
                "record_type": "praise",
                "student_excerpt": four_month,
            },
            {
                "slot": "strength",
                "text": perez_text,
                "record_type": "praise",
                "student_excerpt": exclusive_excerpt,
            },
            *_complete_mpt_sections(),
        ],
    }
    projected = project_unified_comments(raw, "mpt")
    perez = next(
        item
        for item in projected["diagnostic_evidence"]["claims"]
        if item["text"] == perez_text
    )
    exclusive_praise = next(
        item
        for item in projected["diagnostic_evidence"]["praises"]
        if exclusive_excerpt in item["student_excerpt"]
    )
    four_month_praise = next(
        item
        for item in projected["diagnostic_evidence"]["praises"]
        if item["student_excerpt"] == four_month
        and item["claim_id"] != "summary:0"
    )
    assert exclusive_praise["claim_id"] == perez["id"]
    assert four_month_praise["claim_id"] != perez["id"]
    assert projected["feedback"]["strengths"][1] == perez_text


def test_absent_residence_application_is_preserved_and_provenance_is_separate():
    payload = _mpt_payload()
    student = payload["student_without_residence"]
    application_text = (
        "Applied the concepts of home state and exclusive jurisdiction correctly "
        "to the facts (4 months vs 6 months, Owen living in Oak)."
    )
    invented_excerpt = "Noah has lived in Linden only four months, so Linden is not his home state."
    raw = {
        "letter": "B+",
        "comments": [
            {
                "slot": "summary",
                "text": "Linden lacks power to modify; Maya should return to Oak or seek declination.",
                "record_type": "praise",
                "student_excerpt": "Linden lacks power to modify while Oak remains the decree state",
            },
            {
                "slot": "strength",
                "text": "Credits exclusive continuing jurisdiction.",
                "record_type": "praise",
                "student_excerpt": "exclusive continuing jurisdiction",
            },
            *_complete_mpt_sections()[:2],
            _section(
                "application",
                "Good",
                application_text,
                record_type="praise",
                student_excerpt=invented_excerpt,
            ),
            _complete_mpt_sections()[-1],
        ],
    }
    projected = project_unified_comments(raw, "mpt")
    assert projected["feedback"]["sections"]["application"]["comment"] == application_text
    application_id = "section:application"
    praise = next(
        item
        for item in projected["diagnostic_evidence"]["praises"]
        if item["claim_id"] == application_id
    )
    assert praise["student_excerpt"] == invented_excerpt
    assert excerpt_is_exact_student_quote(invented_excerpt, student) is False
    hits = provenance_hits(projected["diagnostic_evidence"], student)
    app_hit = next(item for item in hits["praises"] if item["student_excerpt"] == invented_excerpt)
    assert app_hit["excerpt_in_student"] is False
    assert "4 months" not in student
    assert "exclusive continuing jurisdiction" in student


def test_hostility_comment_is_preserved_and_quote_match_is_not_support():
    payload = _prop_payload()
    student = payload["student_with_tax_interrupt"]
    application_text = (
        "The student effectively applies the facts to openness, continuity, "
        "exclusivity, and hostility (via tax payment/fence)."
    )
    exclusivity_excerpt = "Taxes and the fence show Soren was not sharing the strip."
    irac_sections = [
        _section("issue", "Excellent", "Frames adverse possession.", record_type="praise", student_excerpt="adverse possession"),
        _section(
            "rule",
            "Needs Work",
            "Missing hostile and exclusive in the Rule statement.",
            record_type="criticism",
            kind="absence",
            required_reasoning="Rule must include hostile and exclusive.",
            student_excerpt="Possession must be open and continuous.",
        ),
        _section(
            "application",
            "Excellent",
            application_text,
            record_type="praise",
            student_excerpt=exclusivity_excerpt,
        ),
        _section(
            "conclusion",
            "Needs Work",
            "Quiet title is too definitive.",
            record_type="criticism",
            kind="incorrect_statement",
            required_reasoning="Qualify the conclusion.",
            student_excerpt="Soren should quiet title to the south half.",
        ),
    ]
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
            *irac_sections,
        ],
    }
    projected = project_unified_comments(raw, "irac")
    assert projected["feedback"]["sections"]["application"]["comment"] == application_text
    assert projected["feedback"]["sections"]["application"]["score"] == "Excellent"
    assert "not sharing" in projected["feedback"]["strengths"][0]
    hits = provenance_hits(projected["diagnostic_evidence"], student)
    exclusivity_hits = [item for item in hits["praises"] if item["student_excerpt"] == exclusivity_excerpt]
    assert exclusivity_hits
    assert all(item["excerpt_in_student"] is True for item in exclusivity_hits)
    assert hits["quality_verdict"] is None
    assert hits["entailment"] is None


def test_live_students_untouched_and_g6g_reuses_g6d_fixtures():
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
    assert criteria["grade_prompt_version_target"] == WRITE_GRADE_PROMPT_VERSION_G6G
    assert criteria["g6f_prompt_version"] == WRITE_GRADE_PROMPT_VERSION_G6F
    assert criteria["candidate_artifact"] == "g6g-unified-comments-first-attempt.json"
    assert "g6f-claim-ids-first-attempt.json" in criteria["do_not_overwrite"]
    assert criteria["does_not_optimize_letters"] is True
    assert criteria["acceptance"] == {
        "complete_structural_attachment": True,
        "provenance_reported_separately": True,
        "independent_review_of_relevance_and_unsupported_attribution": True,
        "preserve_valid_paraphrase_credit_and_genuine_omission_criticism": True,
    }
    for spec in criteria["cases"]:
        assert "holdout" not in spec["file"]
        resolved = resolve_fixture_payload("g6g-unified-comments-first-attempt", spec["file"])
        assert resolved["archive"] == spec["archive"]
        assert spec["student_key"] in resolved["payload"]
        assert complete_input_hash(resolved["payload"]) == resolved["complete_input_sha256"]
        assert spec["file"] in {MPT_FIXTURE, PROPERTY_FIXTURE}


def test_g6g_preflight_admits_candidate_on_frozen_pairs():
    from irac_engine import _OLLAMA_OPTIONS
    from evals.token_admission import DEFAULT_MARGIN_TOKENS, DEFAULT_TEMPLATE_TOKENS, load_repo_num_ctx

    criteria = _criteria()
    for spec in criteria["cases"]:
        resolved = resolve_fixture_payload("g6g-unified-comments-first-attempt", spec["file"])
        report = preflight_grade_case(
            resolved["payload"],
            spec["student_key"],
            prompt_version=WRITE_GRADE_PROMPT_VERSION_G6G,
        )
        assert report["num_ctx"] == load_repo_num_ctx() == 4096
        assert report["num_predict"] == int(_OLLAMA_OPTIONS["num_predict"]) == 1536
        assert report["margin_tokens"] == DEFAULT_MARGIN_TOKENS
        assert report["template_tokens"] == DEFAULT_TEMPLATE_TOKENS
        assert report["admitted"] is True, (spec, report)
        assert report["headroom_tokens"] >= 0


def test_g6g_runner_preflight_only_does_not_call_model(tmp_path, monkeypatch):
    from scripts import run_write_g6g_unified_comments as runner

    monkeypatch.setattr(runner, "ARTIFACTS_DIR", tmp_path)
    calls = []

    def boom(*args, **kwargs):
        calls.append((args, kwargs))
        raise AssertionError("model must not be called in preflight-only")

    monkeypatch.setattr(runner, "run_case", boom)
    assert runner.main(["--preflight-only"]) == 0
    assert calls == []
    assert not (tmp_path / "g6g-unified-comments-first-attempt.json").exists()


def test_g6g_runner_refuses_existing_candidate_artifact(tmp_path, monkeypatch):
    from scripts import run_write_g6g_unified_comments as runner

    monkeypatch.setattr(runner, "ARTIFACTS_DIR", tmp_path)
    (tmp_path / "g6g-unified-comments-first-attempt.json").write_text("{}", encoding="utf-8")
    assert runner.main([]) == 2


def test_core_g6g_uses_unified_schema_and_keeps_raw_output():
    import json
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
            },
            _section("issue", "Good", "Issue ok.", record_type="praise", student_excerpt="adverse possession"),
            _section("rule", "Good", "Rule ok.", record_type="praise", student_excerpt="open and continuous"),
            _section("application", "Good", "Application ok.", record_type="praise", student_excerpt="fenced"),
            _section("conclusion", "Good", "Conclusion ok.", record_type="criticism", kind="absence", required_reasoning="Qualify title.", student_excerpt=""),
        ],
    }
    with mock.patch("irac_engine.llm_client.chat") as mock_chat:
        mock_chat.return_value = {
            "message": {"content": json.dumps(raw)},
            "done_reason": "stop",
        }
        feedback, meta = core.grade_against_reference_recorded(
            facts="Soren fenced in 2018.",
            student_answer="Possession was open and continuous. Soren fenced the strip.",
            reference="Open, exclusive, hostile, continuous.",
            area="Property",
            prompt="Did Soren acquire title?",
            kind="irac",
            grade_prompt_version=WRITE_GRADE_PROMPT_VERSION_G6G,
            diagnostic_evidence=True,
        )
    schema = mock_chat.call_args.kwargs["format"]
    assert schema["required"] == ["letter", "comments"]
    assert "feedback" not in schema["properties"]
    assert feedback["letter"] == "B"
    assert feedback["summary"] == "Open and continuous were applied."
    assert meta["raw_response"] == json.dumps(raw)
    assert meta["structural_attachment_complete"] is True
    assert write_clean_completion(
        parse_ok=meta["parse_ok"],
        parse_repaired=False,
        done_reason="stop",
        feedback=feedback,
        kind="irac",
    ) is True
