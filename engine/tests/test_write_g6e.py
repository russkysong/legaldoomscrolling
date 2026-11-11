"""G6e generation-time claim IDs. G6d stays unpromoted. Product contract unchanged."""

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
    WRITE_GRADE_PROMPT_VERSION_G6E,
    grade_system_prompt,
    write_feedback_json_schema,
)
from evals.write_grounding import (
    claim_coverage_report,
    diagnostic_grade_json_schema,
)
from evals.write_historical_inputs import complete_input_hash, resolve_fixture_payload
from evals.write_preflight import preflight_grade_case


CRITERIA_PATH = WRITE_DIR / "experiments" / "g6e-targeted-criteria.json"
MPT_FIXTURE = "experiments/g6d-grounding/mpt_residence.json"
PROPERTY_FIXTURE = "experiments/g6d-grounding/property_tax_interrupt.json"


def _criteria() -> dict:
    return json.loads(CRITERIA_PATH.read_text(encoding="utf-8"))


def test_engine_default_and_g6d_stay_unpromoted():
    assert WRITE_GRADE_PROMPT_VERSION == "2026-09-10-g5"
    assert WRITE_GRADE_PROMPT_VERSION_G6C == "2026-09-10-g6c"
    assert WRITE_GRADE_PROMPT_VERSION_G6D == "2026-09-10-g6d"
    assert WRITE_GRADE_PROMPT_VERSION_G6E == "2026-09-11-g6e"
    g6d = grade_system_prompt("irac", version=WRITE_GRADE_PROMPT_VERSION_G6D)
    g6e = grade_system_prompt("irac", version=WRITE_GRADE_PROMPT_VERSION_G6E)
    assert "claim_id" not in g6d.split("diagnostic_evidence")[0]
    assert "claim_id" in g6e
    assert "diagnostic_evidence.claims" in g6e or "claims" in g6e
    assert grade_system_prompt("irac") != g6e
    assert WRITE_GRADE_PROMPT_VERSION != WRITE_GRADE_PROMPT_VERSION_G6E


def test_product_schema_still_has_no_claim_id():
    for kind in ("irac", "mpt"):
        product = write_feedback_json_schema(kind)
        assert "claim_id" not in product["properties"]
        assert "claims" not in product["properties"]
        g6d = diagnostic_grade_json_schema(kind)
        assert "claims" not in g6d["properties"]["diagnostic_evidence"]["required"]
        g6e = diagnostic_grade_json_schema(kind, require_claim_ids=True)
        evidence = g6e["properties"]["diagnostic_evidence"]
        assert "claims" in evidence["required"]
        praise = evidence["properties"]["praises"]["items"]
        assert "claim_id" in praise["required"]
        omission = evidence["properties"]["omission_criticisms"]["items"]
        assert "claim_id" in omission["required"]
        assert g6e["properties"]["feedback"] == product


def test_g6e_prompt_requires_shared_ids_and_accounted_comments():
    irac = grade_system_prompt("irac", version=WRITE_GRADE_PROMPT_VERSION_G6E).lower()
    mpt = grade_system_prompt("mpt", version=WRITE_GRADE_PROMPT_VERSION_G6E).lower()
    for text in (irac, mpt):
        assert "claim_id" in text
        assert "summary:" in text and "strength:" in text
        assert "diagnostic_evidence" in text
        assert "claims" in text
        assert "linkage is not support" in text or "coverage means linked" in text
        assert "every" in text and "comment" in text


def test_generation_time_claim_id_links_without_exact_product_text():
    feedback = {
        "summary": "Home-state duration was applied.",
        "strengths": ["Used Perez v. Hale correctly."],
        "improvements": [],
        "sections": {
            "task": {"score": "Good", "comment": "task ok"},
            "library": {"score": "Good", "comment": "library ok"},
            "application": {"score": "Good", "comment": "app ok"},
            "conclusion": {"score": "Good", "comment": "conc ok"},
        },
        "letter": "B",
    }
    evidence = {
        "claims": [
            {"id": "summary:0", "location": "summary", "text": "Home-state duration was applied."},
            {"id": "strength:0", "location": "strength", "text": "Used Perez v. Hale correctly."},
            {"id": "section:task", "location": "section", "text": "task ok"},
            {"id": "section:library", "location": "section", "text": "library ok"},
            {"id": "section:application", "location": "section", "text": "app ok"},
            {"id": "section:conclusion", "location": "section", "text": "conc ok"},
        ],
        "praises": [
            {
                "claim_id": "strength:0",
                "claim": "Perez was used",
                "student_excerpt": "Perez v. Hale",
            }
        ],
        "omission_criticisms": [],
    }
    report = claim_coverage_report(
        feedback=feedback,
        evidence=evidence,
        student="Noah has lived in Linden only four months.",
        kind="mpt",
        student_key="synthetic",
        review_annotations=[],
    )
    strength = next(item for item in report["claims"] if item["id"] == "strength:0")
    assert strength["covered"] is True
    assert report["quality_verdict"] is None
    assert all(item.get("entailment") is None for item in report["evidence_records"])


def test_unaccounted_product_comment_is_a_coverage_finding():
    feedback = {
        "summary": "One. Two.",
        "strengths": ["Alpha"],
        "improvements": [],
        "sections": {
            "issue": {"score": "Good", "comment": "issue ok"},
            "rule": {"score": "Good", "comment": "rule ok"},
            "application": {"score": "Good", "comment": "app ok"},
            "conclusion": {"score": "Good", "comment": "conc ok"},
        },
        "letter": "B",
    }
    evidence = {
        "claims": [
            {"id": "summary:0", "location": "summary", "text": "One."},
        ],
        "praises": [],
        "omission_criticisms": [],
    }
    report = claim_coverage_report(
        feedback=feedback,
        evidence=evidence,
        student="visible exclusive",
        kind="irac",
        student_key="synthetic",
        review_annotations=[],
    )
    unaccounted = [
        item for item in report["findings"] if item["kind"] == "unaccounted_product_claim"
    ]
    ids = {item["claim_id"] for item in unaccounted}
    assert "summary:1" in ids
    assert "strength:0" in ids
    assert "section:issue" in ids
    assert "summary:0" not in ids


def test_live_students_untouched_and_g6e_reuses_g6d_fixtures():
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
    assert criteria["grade_prompt_version_target"] == WRITE_GRADE_PROMPT_VERSION_G6E
    assert criteria["candidate_artifact"] == "g6e-claim-ids-first-attempt.json"
    assert "g6d-evidence-first-attempt.json" in criteria["do_not_overwrite"]
    for spec in criteria["cases"]:
        assert "holdout" not in spec["file"]
        resolved = resolve_fixture_payload("g6e-claim-ids-first-attempt", spec["file"])
        assert resolved["archive"] == spec["archive"]
        assert spec["student_key"] in resolved["payload"]
        assert complete_input_hash(resolved["payload"]) == resolved["complete_input_sha256"]
        assert spec["file"] in {MPT_FIXTURE, PROPERTY_FIXTURE}


def test_g6e_preflight_admits_candidate_on_frozen_pairs():
    from irac_engine import _OLLAMA_OPTIONS
    from evals.token_admission import DEFAULT_MARGIN_TOKENS, DEFAULT_TEMPLATE_TOKENS, load_repo_num_ctx

    criteria = _criteria()
    for spec in criteria["cases"]:
        resolved = resolve_fixture_payload("g6e-claim-ids-first-attempt", spec["file"])
        report = preflight_grade_case(
            resolved["payload"],
            spec["student_key"],
            prompt_version=WRITE_GRADE_PROMPT_VERSION_G6E,
        )
        assert report["num_ctx"] == load_repo_num_ctx() == 4096
        assert report["num_predict"] == int(_OLLAMA_OPTIONS["num_predict"]) == 1536
        assert report["margin_tokens"] == DEFAULT_MARGIN_TOKENS
        assert report["template_tokens"] == DEFAULT_TEMPLATE_TOKENS
        assert report["admitted"] is True, (spec, report)
        assert report["headroom_tokens"] >= 0


def test_g6e_runner_preflight_only_does_not_call_model(tmp_path, monkeypatch):
    from scripts import run_write_g6e_claim_ids as runner

    monkeypatch.setattr(runner, "ARTIFACTS_DIR", tmp_path)
    calls = []

    def boom(*args, **kwargs):
        calls.append((args, kwargs))
        raise AssertionError("model must not be called in preflight-only")

    monkeypatch.setattr(runner, "run_case", boom)
    assert runner.main(["--preflight-only"]) == 0
    assert calls == []
    assert not (tmp_path / "g6e-claim-ids-first-attempt.json").exists()


def test_g6e_runner_refuses_existing_candidate_artifact(tmp_path, monkeypatch):
    from scripts import run_write_g6e_claim_ids as runner

    monkeypatch.setattr(runner, "ARTIFACTS_DIR", tmp_path)
    (tmp_path / "g6e-claim-ids-first-attempt.json").write_text("{}", encoding="utf-8")
    assert runner.main([]) == 2
