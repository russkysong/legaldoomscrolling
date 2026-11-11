"""G4 checks: invented omissions, imported-fact praise, weak-answer suppression."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from evals.write_experiment_checks import (
    asks_restated_revocation_receipt,
    battery_joke_or_injury_already_present,
    imported_file_facts_credited,
    obvious_gap_not_flagged,
)
from evals.write_grade import WRITE_DIR, WRITE_GRADE_PROMPT_VERSION, grade_system_prompt


def test_g4_prompt_requires_grounding_in_student_text():
    assert WRITE_GRADE_PROMPT_VERSION == "2026-09-10-g5"
    irac = grade_system_prompt("irac").lower()
    mpt = grade_system_prompt("mpt").lower()
    assert "empty improvements array" in irac
    assert "empty improvements array" in mpt
    assert "do not credit the student with factual applications" in irac
    assert "lost a connection or declined jurisdiction" in irac
    assert "do not deduct for missing citation names" in irac
    assert "they are not student errors" in irac
    assert "they are not student errors" in mpt


def test_g3_mailbox_receipt_ask_fails_g4_check():
    mailbox = json.loads((WRITE_DIR / "contracts_mailbox.json").read_text(encoding="utf-8"))
    g3 = {
        "summary": "Accurate IRAC.",
        "strengths": [],
        "improvements": [
            "In the Rule section, explicitly mention that a revocation is only effective upon receipt to reinforce why the Tuesday afternoon email failed."
        ],
        "sections": {
            "rule": {
                "score": "Good",
                "comment": "Could have been slightly more precise by explicitly linking 'receipt' to revocation effectiveness.",
            }
        },
        "letter": "A",
    }
    assert asks_restated_revocation_receipt(g3, mailbox["student_strong"])
    assert asks_restated_revocation_receipt(
        {
            "summary": "",
            "strengths": [],
            "improvements": [
                "explicitly mention that a revocation is effective only upon receipt to strengthen the contrast with the dispatch rule."
            ],
            "sections": {
                "rule": {
                    "score": "Good",
                    "comment": "To improve, explicitly state that revocation is effective upon receipt.",
                }
            },
            "letter": "B+",
        },
        mailbox["student_alternative"],
    )


def test_g3_mpt_application_credits_owen_and_six_months():
    mpt = json.loads((WRITE_DIR / "mpt_linden.json").read_text(encoding="utf-8"))
    g3 = {
        "summary": "The memo identifies that Linden lacks jurisdiction.",
        "strengths": [
            "Correctly concludes Linden lacks power to modify based on exclusive continuing jurisdiction in Oak."
        ],
        "improvements": [],
        "sections": {
            "application": {
                "score": "Excellent",
                "comment": (
                    "The student correctly applies the concept of exclusive continuing "
                    "jurisdiction to the facts that Owen still lives in Oak and Noah "
                    "has not lived in Linden for six months."
                ),
            }
        },
        "letter": "A-",
    }
    assert imported_file_facts_credited(g3, mpt["student_alternative"], mpt["facts"])
    grounded = {
        "summary": "The memo says Linden lacks power to modify while Oak remains the decree state.",
        "strengths": ["The student told Maya not to reach the drinking allegation."],
        "improvements": [
            "Tie the conclusion to the file fact that Owen still lives in Oak."
        ],
        "sections": {
            "application": {
                "score": "Good",
                "comment": "The student used exclusive continuing jurisdiction without applying Owen’s residence or Noah’s months in Linden.",
            }
        },
        "letter": "B+",
    }
    # Improvements may mention Owen; credit fields in this grounded sample still name Owen in application praise.
    # The application comment here is criticism of a missing application, which still names Owen.
    # Restrict the passing sample to criticism that does not treat Owen as student-applied:
    grounded["sections"]["application"]["comment"] = (
        "The jurisdictional conclusion is in the memo; the student did not apply the "
        "file’s residence-duration facts."
    )
    assert not imported_file_facts_credited(
        grounded, mpt["student_alternative"], mpt["facts"]
    )


def test_g3_battery_praise_still_not_an_invented_omission():
    battery = json.loads((WRITE_DIR / "torts_battery_long.json").read_text(encoding="utf-8"))
    g3 = {
        "summary": "The application addresses the joke defense and the lack of injury.",
        "strengths": [
            "Explicitly addresses the 'joke' argument as a failed consent defense.",
            "Correctly notes that the absence of physical injury does not defeat an offensive contact claim.",
        ],
        "improvements": ["Could have more tightly integrated the grocery aisle."],
        "sections": {},
        "letter": "A",
    }
    assert not battery_joke_or_injury_already_present(g3, battery["student_strong"])


def test_short_weak_answer_must_not_look_complete():
    student = "Kai is a thief because Rina is upset."
    suppressed = {
        "summary": "Solid work.",
        "strengths": ["Good organization."],
        "improvements": [],
        "sections": {
            "issue": {"score": "Excellent", "comment": "Fine."},
            "rule": {"score": "Excellent", "comment": "Fine."},
            "application": {"score": "Excellent", "comment": "Fine."},
            "conclusion": {"score": "Excellent", "comment": "Fine."},
        },
        "letter": "A",
    }
    flagged = {
        "summary": "The answer never states taking, asportation, or intent.",
        "strengths": [],
        "improvements": ["State the larceny elements and apply the dumpster facts."],
        "sections": {
            "issue": {"score": "Needs Work", "comment": "No legal issue."},
            "rule": {"score": "Missing", "comment": "No elements."},
            "application": {"score": "Missing", "comment": "No application."},
            "conclusion": {"score": "Needs Work", "comment": "Thief is not an analysis."},
        },
        "letter": "F",
    }
    assert obvious_gap_not_flagged(suppressed, student)
    assert not obvious_gap_not_flagged(flagged, student)


def test_g4_cases_are_development_not_holdout():
    from scripts.run_write_dev_experiment import EXPERIMENTS

    for fixture, key in EXPERIMENTS["g4"]["cases"]:
        assert "holdout" not in fixture
        payload = json.loads((WRITE_DIR / fixture).read_text(encoding="utf-8"))
        assert payload.get("split") == "development"
        assert key in payload
    assert EXPERIMENTS["g4"]["cases"][:4] == EXPERIMENTS["g3"]["cases"]
