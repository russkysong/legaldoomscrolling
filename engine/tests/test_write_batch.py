"""Batch-1 Write cases: hashes, split, and holdout isolation."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from evals.write_grade import WRITE_DIR

HASHES_PATH = WRITE_DIR / "student_hashes.json"


def _student_fields(payload: dict) -> dict[str, str]:
    return {
        key: payload[key]
        for key in sorted(payload)
        if key.startswith("student_") and isinstance(payload[key], str)
    }


def test_frozen_student_hashes_have_not_changed():
    expected = json.loads(HASHES_PATH.read_text(encoding="utf-8"))
    for rel, keys in expected.items():
        payload = json.loads((WRITE_DIR / rel).read_text(encoding="utf-8"))
        for key, digest in keys.items():
            actual = hashlib.sha256(payload[key].encode()).hexdigest()
            assert actual == digest, rel + " " + key


def test_manifest_batch1_counts_and_splits():
    manifest = json.loads((WRITE_DIR / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["target"]["total"] == 60
    assert manifest["target"]["development"] == 36
    assert manifest["target"]["holdout"] == 24
    splits = {item["file"]: item["split"] for item in manifest["cases"]}
    assert splits["holdout/contracts_consideration.json"] == "holdout"
    assert splits["family_layers.json"] == "development"
    for item in manifest["cases"]:
        path = WRITE_DIR / item["file"]
        assert path.exists(), item["file"]
        payload = json.loads(path.read_text(encoding="utf-8"))
        if item["split"] == "holdout":
            assert payload.get("split") == "holdout"


def test_mailbox_v2_prompt_matches_same_day_facts():
    payload = json.loads((WRITE_DIR / "contracts_mailbox.json").read_text(encoding="utf-8"))
    assert payload.get("fixture_version") == "2026-09-10-v2"
    assert "day before" not in payload["prompt"].lower()
    facts = payload["facts"].lower()
    assert facts.count("tuesday") >= 2
    assert "wednesday" in facts
    archive = json.loads(
        (WRITE_DIR / "archive" / "contracts_mailbox.v1.json").read_text(encoding="utf-8")
    )
    assert "day before" in archive["prompt"].lower()
    for key in ("student_weak", "student_strong", "student_alternative"):
        assert payload[key] == archive[key]


def test_mailbox_paraphrase_has_no_restatement_cite():
    payload = json.loads((WRITE_DIR / "contracts_mailbox.json").read_text(encoding="utf-8"))
    assert "Restatement" not in payload["student_strong"]
    assert "Restatement" not in payload["student_alternative"]
    assert "dispatch" in payload["student_strong"].lower() or "mailed" in payload["student_strong"].lower()


def test_property_adverse_v3_keeps_duration_requirement_and_frozen_students():
    payload = json.loads((WRITE_DIR / "property_adverse.json").read_text(encoding="utf-8"))
    assert payload.get("fixture_version") == "2026-09-10-g5-v3"
    reference = payload["reference"].lower()
    rubric = payload["rubric"].lower()
    assert "statutory period" in reference
    assert "governing jurisdiction" in reference
    assert "neither the governing period" in reference
    assert "for the limitations period" not in reference
    assert "no years statute is required to state those elements" not in reference
    assert "do not demand a statute citation" in rubric
    assert "unconditional title conclusion" in rubric
    assert "paraphrase-recognition test" in rubric
    g5 = json.loads(
        (WRITE_DIR / "archive" / "property_adverse.g5.json").read_text(encoding="utf-8")
    )
    v2 = json.loads(
        (WRITE_DIR / "archive" / "property_adverse.g5-v2.json").read_text(encoding="utf-8")
    )
    assert "for the limitations period" in g5["reference"].lower()
    assert "no years statute is required to state those elements" in v2["reference"].lower()
    for key in ("student_paraphrase", "student_missing_element", "student_wrong_fact"):
        assert payload[key] == g5[key] == v2[key]


def test_mpt_g6_freeze_preserves_g5_students_and_is_versioned():
    live = json.loads((WRITE_DIR / "mpt_linden.json").read_text(encoding="utf-8"))
    g5 = json.loads((WRITE_DIR / "archive" / "mpt_linden.g5.json").read_text(encoding="utf-8"))
    g6 = json.loads((WRITE_DIR / "archive" / "mpt_linden.g6.json").read_text(encoding="utf-8"))
    assert live.get("fixture_version") == "2026-09-10-g6"
    assert g5.get("fixture_version") == "2026-09-10-g5"
    assert g6.get("fixture_version") == "2026-09-10-g6"
    for key in ("student_weak", "student_strong", "student_alternative", "student_outside"):
        assert live[key] == g5[key] == g6[key]
    for field in ("facts", "reference", "library", "rubric", "prompt"):
        assert live[field] == g5[field] == g6[field]


def test_development_cases_are_labeled_awaiting_human():
    for rel in (
        "family_layers.json",
        "mpt_linden.json",
        "contracts_mailbox.json",
        "torts_battery_long.json",
        "crim_larceny.json",
        "property_adverse.json",
    ):
        payload = json.loads((WRITE_DIR / rel).read_text(encoding="utf-8"))
        assert payload.get("split") == "development"
        assert payload.get("origin") == "ai_authored_awaiting_human"


def test_g1_cases_are_development_not_holdout():
    from scripts.run_write_g1_dev import G1_CASES

    for fixture, key in G1_CASES:
        assert "holdout" not in fixture
        payload = json.loads((WRITE_DIR / fixture).read_text(encoding="utf-8"))
        assert payload.get("split") == "development"
        assert key in payload
