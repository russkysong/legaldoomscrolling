"""Offline tests for versioned Write-grade rescoring."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from evals.write_claim_audit import EVALUATOR_VERSION
import scripts.rescore_write_grades as rescore


def test_rescore_does_not_overwrite_source(tmp_path):
    src = tmp_path / "run.json"
    src.write_text(
        json.dumps(
            {
                "ok": True,
                "timestamp": "2026-01-01T00:00:00+00:00",
                "clean_completions": "1/1",
                "rows": [
                    {
                        "fixture": "family_layers.json",
                        "student_key": "student_weak",
                        "feedback": {
                            "summary": "The student admits bribing the judge.",
                            "strengths": [],
                            "improvements": [],
                            "sections": {},
                            "letter": "A",
                        },
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    dest = tmp_path / "scored.json"
    scored = rescore.rescore_file(src, dest)
    original = json.loads(src.read_text())
    assert original["rows"][0]["feedback"]["summary"].startswith("The student admits")
    assert scored["evaluator_version"] == EVALUATOR_VERSION
    assert scored["quality_verdict"] is None
    flags = scored["rows"][0]["claim_audit"]["regression_flags"]
    assert any(item["kind"] == "false_student_attribution" for item in flags)


def test_g5_rescore_binds_archived_complete_property_input(tmp_path):
    from evals.write_historical_inputs import complete_input_hash, load_bindings

    src = tmp_path / "g5-dev-first-attempt.json"
    src.write_text(
        json.dumps(
            {
                "ok": True,
                "timestamp": "2026-09-10T00:00:00+00:00",
                "clean_completions": "1/1",
                "rows": [
                    {
                        "fixture": "property_adverse.json",
                        "student_key": "student_paraphrase",
                        "feedback": {
                            "summary": "The student paraphrased the elements.",
                            "strengths": [],
                            "improvements": [],
                            "sections": {},
                            "letter": "B+",
                        },
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    dest = tmp_path / "scored.json"
    scored = rescore.rescore_file(src, dest)
    audit = scored["rows"][0]["claim_audit"]
    binding = next(
        item
        for item in load_bindings()["bindings"]
        if item["fixture"] == "property_adverse.json"
    )
    archive = json.loads(
        (ROOT / "evals" / "write" / "archive" / "property_adverse.g5.json").read_text(
            encoding="utf-8"
        )
    )
    live = json.loads((ROOT / "evals" / "write" / "property_adverse.json").read_text())
    assert archive["fixture_version"] == "2026-09-10-g5"
    assert live["fixture_version"] == "2026-09-10-g5-v3"
    assert complete_input_hash(archive) != complete_input_hash(live)
    assert audit["fixture_version"] == "2026-09-10-g5"
    assert audit["complete_input_sha256"] == binding["complete_input_sha256"]
    assert audit["complete_input_sha256"] == complete_input_hash(archive)
    assert audit["fixture_binding"] == "archive"
    assert "property_adverse.g5.json" in audit["fixture_source"]
    assert scored["historical_input_errors"] == []


def test_historical_hash_mismatch_fails_loudly(tmp_path, monkeypatch):
    from evals import write_historical_inputs as hist

    catalog = hist.load_bindings()
    catalog["bindings"][0]["complete_input_sha256"] = "0" * 64
    monkeypatch.setattr(hist, "load_bindings", lambda: catalog)
    src = tmp_path / "g5-dev-first-attempt.json"
    src.write_text(
        json.dumps(
            {
                "ok": True,
                "rows": [
                    {
                        "fixture": "property_adverse.json",
                        "student_key": "student_paraphrase",
                        "feedback": {
                            "summary": "ok",
                            "strengths": [],
                            "improvements": [],
                            "sections": {},
                            "letter": "B",
                        },
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    dest = tmp_path / "scored.json"
    scored = rescore.rescore_file(src, dest)
    assert scored["historical_input_errors"]
    assert "hash mismatch" in scored["rows"][0]["claim_audit"]["error"]
    monkeypatch.setattr(rescore, "SCORED_DIR", tmp_path)
    assert rescore.main([str(src)]) == 2


def test_g5_rescore_binds_archived_mpt_not_live(tmp_path):
    from evals.write_historical_inputs import complete_input_hash, load_bindings

    src = tmp_path / "g5-dev-first-attempt.json"
    src.write_text(
        json.dumps(
            {
                "ok": True,
                "rows": [
                    {
                        "fixture": "mpt_linden.json",
                        "student_key": "student_alternative",
                        "feedback": {
                            "summary": "The memo paraphrases exclusive continuing jurisdiction.",
                            "strengths": [],
                            "improvements": [],
                            "sections": {},
                            "letter": "B+",
                        },
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    dest = tmp_path / "scored.json"
    scored = rescore.rescore_file(src, dest)
    audit = scored["rows"][0]["claim_audit"]
    binding = next(
        item
        for item in load_bindings()["bindings"]
        if item["fixture"] == "mpt_linden.json" and "g5-dev-first-attempt" in item["artifact_stems"]
    )
    archive = json.loads((ROOT / "evals" / "write" / "archive" / "mpt_linden.g5.json").read_text())
    live = json.loads((ROOT / "evals" / "write" / "mpt_linden.json").read_text())
    assert live["fixture_version"] == "2026-09-10-g6"
    assert archive["fixture_version"] == "2026-09-10-g5"
    assert complete_input_hash(archive) != complete_input_hash(live)
    assert audit["fixture_version"] == "2026-09-10-g5"
    assert audit["complete_input_sha256"] == binding["complete_input_sha256"]
    assert "mpt_linden.g5.json" in audit["fixture_source"]
    assert scored["historical_input_errors"] == []


def test_missing_binding_on_strict_stem_fails_loudly(tmp_path):
    src = tmp_path / "g5-dev-first-attempt.json"
    src.write_text(
        json.dumps(
            {
                "ok": True,
                "rows": [
                    {
                        "fixture": "contracts_mailbox.json",
                        "student_key": "student_strong",
                        "feedback": {
                            "summary": "ok",
                            "strengths": [],
                            "improvements": [],
                            "sections": {},
                            "letter": "B",
                        },
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    dest = tmp_path / "scored.json"
    scored = rescore.rescore_file(src, dest)
    assert scored["historical_input_errors"]
    assert "missing historical binding" in scored["rows"][0]["claim_audit"]["error"]


def test_catalog_complete_input_hashes_match_archives():
    from evals.write_historical_inputs import complete_input_hash, load_bindings

    catalog = load_bindings()
    for item in catalog["bindings"]:
        payload = json.loads(
            (ROOT / "evals" / "write" / item["archive"]).read_text(encoding="utf-8")
        )
        assert payload.get("fixture_version") == item["fixture_version"]
        assert complete_input_hash(payload) == item["complete_input_sha256"]


def test_holdout_facts_are_not_in_grade_prompts():
    from evals.write_grade import IRAC_GRADE_SYSTEM, MPT_GRADE_SYSTEM

    holdout = (ROOT / "evals" / "write" / "holdout" / "contracts_consideration.json")
    if not holdout.exists():
        return
    facts = json.loads(holdout.read_text(encoding="utf-8"))["facts"]
    blob = f"{IRAC_GRADE_SYSTEM}\n{MPT_GRADE_SYSTEM}"
    assert facts[:40] not in blob
