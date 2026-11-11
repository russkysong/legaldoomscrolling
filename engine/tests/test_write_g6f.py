"""G6f nonempty claim IDs. G6e stays unpromoted. Product contract unchanged."""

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
    WRITE_GRADE_PROMPT_VERSION_G6D,
    WRITE_GRADE_PROMPT_VERSION_G6E,
    WRITE_GRADE_PROMPT_VERSION_G6F,
    grade_system_prompt,
    write_feedback_json_schema,
)
from evals.write_grounding import (
    CLAIM_ID_PATTERN,
    diagnostic_claim_id_issues,
    diagnostic_grade_json_schema,
    product_claims,
)
from evals.write_historical_inputs import complete_input_hash, resolve_fixture_payload
from evals.write_preflight import preflight_grade_case


CRITERIA_PATH = WRITE_DIR / "experiments" / "g6f-targeted-criteria.json"
MPT_FIXTURE = "experiments/g6d-grounding/mpt_residence.json"
PROPERTY_FIXTURE = "experiments/g6d-grounding/property_tax_interrupt.json"


def _criteria() -> dict:
    return json.loads(CRITERIA_PATH.read_text(encoding="utf-8"))


def _mpt_sections():
    return {
        "task": {"score": "Good", "comment": "task ok"},
        "library": {"score": "Good", "comment": "library ok"},
        "application": {"score": "Good", "comment": "app ok"},
        "conclusion": {"score": "Good", "comment": "conc ok"},
    }


def test_engine_default_and_g6e_stay_unpromoted():
    assert WRITE_GRADE_PROMPT_VERSION == "2026-09-10-g5"
    assert WRITE_GRADE_PROMPT_VERSION_G6D == "2026-09-10-g6d"
    assert WRITE_GRADE_PROMPT_VERSION_G6E == "2026-09-11-g6e"
    assert WRITE_GRADE_PROMPT_VERSION_G6F == "2026-09-11-g6f"
    g6e = grade_system_prompt("irac", version=WRITE_GRADE_PROMPT_VERSION_G6E)
    g6f = grade_system_prompt("irac", version=WRITE_GRADE_PROMPT_VERSION_G6F)
    assert '"claim_id":""' in g6e
    assert '"claim_id":""' not in g6f
    assert "rule:0" in g6f.lower()
    assert "section:" in g6f
    assert grade_system_prompt("irac") != g6f
    assert WRITE_GRADE_PROMPT_VERSION != WRITE_GRADE_PROMPT_VERSION_G6F


def test_product_schema_still_has_no_claim_id():
    for kind in ("irac", "mpt"):
        product = write_feedback_json_schema(kind)
        assert "claim_id" not in product["properties"]
        g6e = diagnostic_grade_json_schema(kind, require_claim_ids=True)
        claims = g6e["properties"]["diagnostic_evidence"]["properties"]["claims"]
        assert "minItems" not in claims
        g6f = diagnostic_grade_json_schema(kind, nonempty_claim_ids=True)
        evidence = g6f["properties"]["diagnostic_evidence"]
        assert evidence["properties"]["claims"]["minItems"] == 1
        praise_id = evidence["properties"]["praises"]["items"]["properties"]["claim_id"]
        assert praise_id["minLength"] == 1
        assert praise_id["pattern"] == CLAIM_ID_PATTERN
        omission_id = evidence["properties"]["omission_criticisms"]["items"]["properties"][
            "claim_id"
        ]
        assert omission_id["minLength"] == 1
        assert omission_id["pattern"] == CLAIM_ID_PATTERN
        claim_id = evidence["properties"]["claims"]["items"]["properties"]["id"]
        assert claim_id["minLength"] == 1
        assert claim_id["pattern"] == CLAIM_ID_PATTERN
        assert g6f["properties"]["feedback"] == product


def test_g6e_empty_claims_are_claim_id_issues_and_rule_zero_is_not_a_product_id():
    feedback = {
        "summary": "One.",
        "strengths": ["Alpha"],
        "improvements": ["Fix rule."],
        "sections": _mpt_sections(),
        "letter": "B",
    }
    empty = diagnostic_claim_id_issues(
        feedback=feedback,
        evidence={"claims": [], "praises": [{"claim_id": "", "claim": "", "student_excerpt": "x"}],
                  "omission_criticisms": []},
        kind="mpt",
    )
    assert any("empty" in item or "claims" in item for item in empty)
    wrong = diagnostic_claim_id_issues(
        feedback=feedback,
        evidence={
            "claims": [
                {"id": "summary:0", "location": "summary", "text": "One."},
                {"id": "strength:0", "location": "strength", "text": "Alpha"},
                {"id": "improvement:0", "location": "improvement", "text": "Fix rule."},
                {"id": "section:task", "location": "section", "text": "task ok"},
                {"id": "section:library", "location": "section", "text": "library ok"},
                {"id": "section:application", "location": "section", "text": "app ok"},
                {"id": "section:conclusion", "location": "section", "text": "conc ok"},
            ],
            "praises": [
                {"claim_id": "strength:0", "claim": "Alpha", "student_excerpt": "x"}
            ],
            "omission_criticisms": [
                {
                    "claim_id": "rule:0",
                    "required_reasoning": "Need the rule.",
                    "kind": "absence",
                    "student_excerpt": "",
                }
            ],
        },
        kind="mpt",
    )
    assert any("rule:0" in item for item in wrong)
    filled = diagnostic_claim_id_issues(
        feedback=feedback,
        evidence={
            "claims": [
                {"id": item["id"], "location": item["location"], "text": item["text"]}
                for item in product_claims(feedback, kind="mpt")
            ],
            "praises": [
                {"claim_id": "strength:0", "claim": "Alpha", "student_excerpt": "x"}
            ],
            "omission_criticisms": [
                {
                    "claim_id": "improvement:0",
                    "required_reasoning": "Need the rule.",
                    "kind": "absence",
                    "student_excerpt": "",
                }
            ],
        },
        kind="mpt",
    )
    assert filled == []


def test_duplicate_ids_and_index_text_location_mismatches_are_issues():
    from evals.write_grounding import diagnostic_index_is_complete

    feedback = {
        "summary": "One.",
        "strengths": ["Alpha"],
        "improvements": [],
        "sections": _mpt_sections(),
        "letter": "B",
    }
    product = [
        {"id": item["id"], "location": item["location"], "text": item["text"]}
        for item in product_claims(feedback, kind="mpt")
    ]
    dup = diagnostic_claim_id_issues(
        feedback=feedback,
        evidence={
            "claims": [product[0], product[0], *product[1:]],
            "praises": [],
            "omission_criticisms": [],
        },
        kind="mpt",
    )
    assert any("duplicate claims id summary:0" in item for item in dup)
    assert diagnostic_index_is_complete(dup) is False
    mismatched = diagnostic_claim_id_issues(
        feedback=feedback,
        evidence={
            "claims": [
                {
                    "id": "summary:0",
                    "location": "strength",
                    "text": "Noah has lived in Linden only four months.",
                },
                *product[1:],
            ],
            "praises": [],
            "omission_criticisms": [],
        },
        kind="mpt",
    )
    assert any("location" in item and "summary:0" in item for item in mismatched)
    assert any("text does not match" in item and "summary:0" in item for item in mismatched)
    assert diagnostic_index_is_complete(mismatched) is False
    aligned = diagnostic_claim_id_issues(
        feedback=feedback,
        evidence={"claims": product, "praises": [], "omission_criticisms": []},
        kind="mpt",
    )
    assert diagnostic_index_is_complete(aligned) is True
    assert aligned == []
    assert diagnostic_index_is_complete(["praise has empty claim_id"]) is True
    assert diagnostic_index_is_complete(
        ["omission claim_id improvement:0 is not a product comment"]
    ) is True
    assert diagnostic_index_is_complete(["unaccounted product claim section:task"]) is False


def test_live_students_untouched_and_g6f_reuses_g6d_fixtures():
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
    assert criteria["grade_prompt_version_target"] == WRITE_GRADE_PROMPT_VERSION_G6F
    assert criteria["candidate_artifact"] == "g6f-claim-ids-first-attempt.json"
    assert "g6e-claim-ids-first-attempt.json" in criteria["do_not_overwrite"]
    assert "g6d-evidence-first-attempt.json" in criteria["do_not_overwrite"]
    for spec in criteria["cases"]:
        assert "holdout" not in spec["file"]
        resolved = resolve_fixture_payload("g6f-claim-ids-first-attempt", spec["file"])
        assert resolved["archive"] == spec["archive"]
        assert spec["student_key"] in resolved["payload"]
        assert complete_input_hash(resolved["payload"]) == resolved["complete_input_sha256"]
        assert spec["file"] in {MPT_FIXTURE, PROPERTY_FIXTURE}


def test_g6f_preflight_admits_candidate_on_frozen_pairs():
    from irac_engine import _OLLAMA_OPTIONS
    from evals.token_admission import DEFAULT_MARGIN_TOKENS, DEFAULT_TEMPLATE_TOKENS, load_repo_num_ctx

    criteria = _criteria()
    for spec in criteria["cases"]:
        resolved = resolve_fixture_payload("g6f-claim-ids-first-attempt", spec["file"])
        report = preflight_grade_case(
            resolved["payload"],
            spec["student_key"],
            prompt_version=WRITE_GRADE_PROMPT_VERSION_G6F,
        )
        assert report["num_ctx"] == load_repo_num_ctx() == 4096
        assert report["num_predict"] == int(_OLLAMA_OPTIONS["num_predict"]) == 1536
        assert report["margin_tokens"] == DEFAULT_MARGIN_TOKENS
        assert report["template_tokens"] == DEFAULT_TEMPLATE_TOKENS
        assert report["admitted"] is True, (spec, report)
        assert report["headroom_tokens"] >= 0


def test_g6f_runner_preflight_only_does_not_call_model(tmp_path, monkeypatch):
    from scripts import run_write_g6f_claim_ids as runner

    monkeypatch.setattr(runner, "ARTIFACTS_DIR", tmp_path)
    calls = []

    def boom(*args, **kwargs):
        calls.append((args, kwargs))
        raise AssertionError("model must not be called in preflight-only")

    monkeypatch.setattr(runner, "run_case", boom)
    assert runner.main(["--preflight-only"]) == 0
    assert calls == []
    assert not (tmp_path / "g6f-claim-ids-first-attempt.json").exists()


def test_g6f_runner_refuses_existing_candidate_artifact(tmp_path, monkeypatch):
    from scripts import run_write_g6f_claim_ids as runner

    monkeypatch.setattr(runner, "ARTIFACTS_DIR", tmp_path)
    (tmp_path / "g6f-claim-ids-first-attempt.json").write_text("{}", encoding="utf-8")
    assert runner.main([]) == 2
