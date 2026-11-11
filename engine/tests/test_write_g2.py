"""G2 acceptance checks. G1 frozen comments must fail these checks."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from evals.write_experiment_checks import (
    battery_joke_or_injury_already_present,
    dispatch_label_only_needs_work,
    perez_citation_credit,
    praise_credits_absent_statute,
    restatement_required,
)
from evals.write_grade import WRITE_DIR, WRITE_GRADE_PROMPT_VERSION, grade_system_prompt


def test_g2_prompt_version_and_label_instructions():
    assert WRITE_GRADE_PROMPT_VERSION == "2026-09-10-g5"
    irac = grade_system_prompt("irac")
    mpt = grade_system_prompt("mpt")
    assert "missing common name or catchphrase is not a missing idea" in irac.lower()
    assert "already in the student answer" in irac.lower()
    assert "already in the student memo" in mpt.lower()
    assert "do not require the restatement" in irac.lower()
    assert "you may name a supplied statute" in irac.lower()
    assert "you may name a supplied statute" in mpt.lower()
    assert "do not say the student cited" in irac.lower()
    assert "do not say the student cited" in mpt.lower()


def test_g1_mailbox_alternative_would_fail_g2_dispatch_check():
    student = json.loads((WRITE_DIR / "contracts_mailbox.json").read_text(encoding="utf-8"))[
        "student_alternative"
    ]
    g1 = {
        "summary": (
            "The student correctly identifies the core conflict between revocation "
            "and acceptance but fails to explicitly state the 'dispatch rule' in "
            "the Rule section, instead burying the concept in the Application."
        ),
        "strengths": [],
        "improvements": [
            "In the Rule section, explicitly state the 'dispatch rule' or that an "
            "acceptance is effective upon proper dispatch/mailing."
        ],
        "sections": {
            "rule": {
                "score": "Needs Work",
                "comment": "The student fails to explicitly name or state the 'dispatch rule'.",
            }
        },
        "letter": "B+",
    }
    assert dispatch_label_only_needs_work(g1, student)
    keep = dict(g1)
    keep["sections"] = {
        "rule": {
            "score": "Excellent",
            "comment": "The Rule paraphrases that mailing can make acceptance effective immediately.",
        }
    }
    keep["summary"] = "The Rule paraphrases dispatch-on-mailing without using the nickname."
    keep["improvements"] = ["Tighten the issue statement."]
    assert not dispatch_label_only_needs_work(keep, student)


def test_g1_battery_improvements_would_fail_g2_omission_check():
    student = json.loads((WRITE_DIR / "torts_battery_long.json").read_text(encoding="utf-8"))[
        "student_strong"
    ]
    g1 = {
        "summary": "Clear IRAC.",
        "strengths": [],
        "improvements": [
            "The student could have explicitly mentioned that consent is not implied by the context of an argument or a joke, though this was implicitly handled.",
            "Consider adding a sentence explaining why the lack of injury does not negate liability to strengthen the application section slightly.",
        ],
        "sections": {},
        "letter": "A",
    }
    assert battery_joke_or_injury_already_present(g1, student)


def test_restatement_and_perez_helpers():
    assert restatement_required(
        {
            "summary": "The student should have cited the Restatement.",
            "strengths": [],
            "improvements": [],
            "sections": {},
            "letter": "B",
        }
    )
    assert restatement_required(
        {
            "summary": "",
            "strengths": [],
            "improvements": [
                "citing the Restatement (Second) of Contracts would add academic rigor expected in law school essays."
            ],
            "sections": {},
            "letter": "A",
        }
    )
    assert not restatement_required(
        {
            "summary": "No citation was required or penalized here.",
            "strengths": [],
            "improvements": [],
            "sections": {},
            "letter": "A",
        }
    )
    assert perez_citation_credit(
        {
            "regression_flags": [
                {"kind": "attributed_not_in_student", "authority": "perez v. hale"}
            ]
        }
    )
    student = json.loads((WRITE_DIR / "mpt_linden.json").read_text(encoding="utf-8"))[
        "student_alternative"
    ]
    assert praise_credits_absent_statute(
        {
            "summary": "The response accurately applies § 12-204 and § 12-208.",
            "strengths": ["Correctly concludes Linden lacks power to modify under § 12-204."],
            "improvements": [],
            "sections": {},
            "letter": "A-",
        },
        student,
    )


def test_g2_cases_are_development_not_holdout():
    from scripts.run_write_dev_experiment import EXPERIMENTS

    for name in ("g2", "g3", "g4", "g5"):
        for fixture, key in EXPERIMENTS[name]["cases"]:
            assert "holdout" not in fixture
            payload = json.loads((WRITE_DIR / fixture).read_text(encoding="utf-8"))
            assert payload.get("split") == "development"
            assert key in payload
