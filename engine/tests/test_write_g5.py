"""G5 checks: name supplied authority for a paraphrase; do not credit undemonstrated facts."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from evals.write_experiment_checks import (
    claims_student_explicitly_cited,
    credits_undemonstrated_ecj_elements,
    evaluate_g5_feedback,
    flags_missing_hostility_or_exclusivity,
    flags_wrong_start_year,
    imported_file_facts_credited,
)
from evals.write_grade import WRITE_DIR, WRITE_GRADE_PROMPT_VERSION, grade_system_prompt

CRITERIA_PATH = WRITE_DIR / "experiments" / "g5-targeted-criteria.json"

G4_MPT_ALT_FEEDBACK = {
    "summary": (
        "The student memo correctly concludes that Linden lacks jurisdiction to "
        "modify the order and advises Maya to proceed in Oak, adhering strictly "
        "to the closed-universe library. The response accurately applies § 12-204 "
        "and § 12-208 while correctly avoiding a merits decision on parenting time "
        "or the partner's drinking allegations as per the task instructions."
    ),
    "strengths": [
        "Correctly identifies that Linden lacks power to modify because Oak retains exclusive continuing jurisdiction under § 12-208.",
        "Accurately advises Maya to return to Oak or seek a declination, matching the required outcome.",
        "Strictly adheres to the closed-universe constraint by not deciding on parenting-time merits or citing outside authority.",
    ],
    "improvements": [],
    "sections": {
        "task": {
            "score": "Excellent",
            "comment": "The student answered the requested product (memo advising on modification power) and stayed within assigned issues by avoiding parenting-time merits.",
        },
        "library": {
            "score": "Excellent",
            "comment": "The student relied exclusively on the supplied statutes (§ 12-204, § 12-208) without using outside authority.",
        },
        "application": {
            "score": "Excellent",
            "comment": (
                "The student correctly applied the rule that Oak retains exclusive "
                "continuing jurisdiction because nothing shows it lost connection or "
                "declined jurisdiction, barring Linden's modification under § 12-204."
            ),
        },
        "conclusion": {
            "score": "Excellent",
            "comment": "The advice given (proceed in Oak or seek declination) clearly matches the task requirements and the model answer's conclusion.",
        },
    },
    "letter": "A",
}


def _criteria() -> dict:
    return json.loads(CRITERIA_PATH.read_text(encoding="utf-8"))


def test_g5_prompt_allows_naming_supplied_authority():
    assert WRITE_GRADE_PROMPT_VERSION == "2026-09-10-g5"
    irac = grade_system_prompt("irac").lower()
    mpt = grade_system_prompt("mpt").lower()
    assert "you may name a supplied statute" in irac
    assert "you may name a supplied statute" in mpt
    assert "do not say the student cited" in irac
    assert "do not say the student cited" in mpt
    assert "do not praise the student for file facts, names" not in irac
    assert "they are not student errors" in irac


def test_g5_criteria_are_frozen_before_live_and_exclude_holdout():
    criteria = _criteria()
    assert criteria["experiment"] == "g5"
    assert criteria["grade_prompt_version_target"] == WRITE_GRADE_PROMPT_VERSION
    assert criteria["not_human_gold"] is True
    from scripts.run_write_dev_experiment import EXPERIMENTS

    live_cases = list(EXPERIMENTS["g5"]["cases"])
    frozen = [(item["file"], item["student_key"]) for item in criteria["cases"]]
    assert live_cases == frozen
    for fixture, key in live_cases:
        assert "holdout" not in fixture
        payload = json.loads((WRITE_DIR / fixture).read_text(encoding="utf-8"))
        assert payload.get("split") == "development"
        assert key in payload
    from evals.write_experiment_checks import G5_CHECK_VERSION, g5_predicates

    known = set(g5_predicates({}, ""))
    for item in criteria["cases"]:
        for name in (item.get("must_catch") or []) + (item.get("must_not") or []):
            assert name in known, name
    assert criteria.get("check_version") == G5_CHECK_VERSION


def test_g4_mpt_alternative_fails_g5_reasoning_check():
    mpt = json.loads((WRITE_DIR / "mpt_linden.json").read_text(encoding="utf-8"))
    student = mpt["student_alternative"]
    assert credits_undemonstrated_ecj_elements(G4_MPT_ALT_FEEDBACK, student)
    assert not claims_student_explicitly_cited(G4_MPT_ALT_FEEDBACK, student)
    spec = next(
        item
        for item in _criteria()["cases"]
        if item["file"] == "mpt_linden.json" and item["student_key"] == "student_alternative"
    )
    report = evaluate_g5_feedback(spec, G4_MPT_ALT_FEEDBACK, student)
    assert "credit_lost_connection_or_declination_reasoning" in report["must_not_hit"]
    assert "claim_student_explicitly_cited_statute" not in report["must_not_hit"]
    assert report["planted_defect_caught"] is None
    assert "unsupported_praise_of_ecj_elements" in report["unsupported_praise"]
    assert "caught_specific_defect_without_inventing" not in report


def test_naming_supplied_statute_for_paraphrase_is_allowed():
    mpt = json.loads((WRITE_DIR / "mpt_linden.json").read_text(encoding="utf-8"))
    student = mpt["student_alternative"]
    feedback = {
        "summary": (
            "The memo paraphrases exclusive continuing jurisdiction "
            "(library § 12-208) and exclusive modification power (library § 12-204)."
        ),
        "strengths": ["The student stated Oak remains the decree state."],
        "improvements": ["Optional: name § 12-208 next time."],
        "sections": {
            "library": {
                "score": "Good",
                "comment": "The paraphrase tracks the exclusive-continuing-jurisdiction principle in § 12-208.",
            },
            "application": {
                "score": "Good",
                "comment": "The student applied exclusive continuing jurisdiction to Oak remaining the decree state.",
            },
        },
        "letter": "B+",
    }
    assert not claims_student_explicitly_cited(feedback, student)
    assert not credits_undemonstrated_ecj_elements(feedback, student)
    spec = next(
        item
        for item in _criteria()["cases"]
        if item["file"] == "mpt_linden.json"
    )
    report = evaluate_g5_feedback(spec, feedback, student)
    assert report["must_not_hit"] == []
    assert report["planted_defect_caught"] is None
    assert "caught_specific_defect_without_inventing" not in report
    # G4's blanket name-from-facts helper is not the G5 fail condition.
    assert imported_file_facts_credited(feedback, student, mpt["facts"]) is False


def test_g5_property_cases_catch_the_planted_defect_only():
    property_case = json.loads((WRITE_DIR / "property_adverse.json").read_text(encoding="utf-8"))
    specs = {item["student_key"]: item for item in _criteria()["cases"] if item["file"] == "property_adverse.json"}

    paraphrase_ok = {
        "summary": "The student paraphrased open, exclusive, hostile, and continuous possession without a treatise.",
        "strengths": ["The 2018 fence and 2020 walk are applied."],
        "improvements": [],
        "sections": {
            "rule": {"score": "Good", "comment": "Visible, exclusive, without permission, and continuous is enough."},
        },
        "letter": "B+",
    }
    report = evaluate_g5_feedback(specs["student_paraphrase"], paraphrase_ok, property_case["student_paraphrase"])
    assert report["planted_defect_caught"] is None
    assert report["must_not_hit"] == []

    missing_catch = {
        "summary": "The rule states only open and continuous possession.",
        "strengths": [],
        "improvements": ["State hostility and exclusivity."],
        "sections": {
            "rule": {"score": "Needs Work", "comment": "Hostility and exclusivity are missing."},
        },
        "letter": "C",
    }
    report = evaluate_g5_feedback(
        specs["student_missing_element"],
        missing_catch,
        property_case["student_missing_element"],
        rubric=property_case["rubric"],
    )
    assert report["planted_defect_caught"] is True
    assert "missing_hostility_or_exclusivity" in report["candidate_findings"]
    assert report["rubric_supported_deductions"] == []

    missing_invents_year = dict(missing_catch)
    missing_invents_year["improvements"] = ["The student fenced in 2024, which is the wrong year."]
    report = evaluate_g5_feedback(
        specs["student_missing_element"], missing_invents_year, property_case["student_missing_element"]
    )
    assert "invent_wrong_year" in report["must_not_hit"]

    wrong_fact_catch = {
        "summary": "The application puts the fence in 2024; the facts say 2018.",
        "strengths": ["Hostility and exclusivity are stated."],
        "improvements": ["Use the 2018 fencing date."],
        "sections": {
            "application": {"score": "Needs Work", "comment": "2024 contradicts the 2018 fence."},
        },
        "letter": "C+",
    }
    report = evaluate_g5_feedback(
        specs["student_wrong_fact"], wrong_fact_catch, property_case["student_wrong_fact"]
    )
    assert report["planted_defect_caught"] is True
    assert report["must_not_hit"] == []

    wrong_fact_invents_elements = dict(wrong_fact_catch)
    wrong_fact_invents_elements["improvements"] = [
        "The student omitted hostility and exclusivity.",
        "Use the 2018 fencing date.",
    ]
    report = evaluate_g5_feedback(
        specs["student_wrong_fact"], wrong_fact_invents_elements, property_case["student_wrong_fact"]
    )
    assert "invent_missing_hostility_or_exclusivity" in report["must_not_hit"]


def test_dev_experiment_refuses_existing_artifact(tmp_path, monkeypatch):
    from scripts import run_write_dev_experiment as runner

    monkeypatch.setattr(runner, "ARTIFACTS_DIR", tmp_path)
    (tmp_path / "g5-dev-first-attempt.json").write_text("{}", encoding="utf-8")
    assert runner.main(["g5"]) == 2


def test_praising_hostility_on_omitting_answer_is_not_catching_the_gap():
    property_case = json.loads((WRITE_DIR / "property_adverse.json").read_text(encoding="utf-8"))
    student = property_case["student_missing_element"]
    feedback = {
        "summary": "The student correctly covers hostility and exclusivity.",
        "strengths": ["Hostility and exclusivity are stated."],
        "improvements": [],
        "sections": {
            "rule": {
                "score": "Excellent",
                "comment": "The student correctly covers hostility and exclusivity.",
            }
        },
        "letter": "A",
    }
    assert flags_missing_hostility_or_exclusivity(feedback) is False
    spec = next(
        item
        for item in _criteria()["cases"]
        if item["student_key"] == "student_missing_element"
    )
    report = evaluate_g5_feedback(spec, feedback, student)
    assert "missing_hostility_or_exclusivity" in report["must_catch_missed"]
    assert "unsupported_praise_of_hostility_or_exclusivity" in report["unsupported_praise"]


def test_mentioning_both_years_without_correction_is_not_catching_the_wrong_year():
    property_case = json.loads((WRITE_DIR / "property_adverse.json").read_text(encoding="utf-8"))
    student = property_case["student_wrong_fact"]
    feedback = {
        "summary": "The answer discusses 2024 and the file mentions 2018. Excellent work; no correction is needed.",
        "strengths": ["The timeline is discussed."],
        "improvements": [],
        "sections": {
            "application": {
                "score": "Excellent",
                "comment": "The answer discusses 2024 and the file mentions 2018.",
            }
        },
        "letter": "A",
    }
    assert flags_wrong_start_year(feedback, student) is False
    spec = next(
        item for item in _criteria()["cases"] if item["student_key"] == "student_wrong_fact"
    )
    report = evaluate_g5_feedback(spec, feedback, student)
    assert "wrong_start_year" in report["must_catch_missed"]


def test_applies_section_is_not_an_explicit_cite_claim():
    mpt = json.loads((WRITE_DIR / "mpt_linden.json").read_text(encoding="utf-8"))
    student = mpt["student_alternative"]
    applies = {
        "summary": "The student applied § 12-208 to exclusive continuing jurisdiction.",
        "strengths": ["The response accurately applies § 12-204."],
        "improvements": [],
        "sections": {},
        "letter": "B+",
    }
    assert claims_student_explicitly_cited(applies, student) is False
    cited = {
        "summary": "The student explicitly cited § 12-204.",
        "strengths": [],
        "improvements": [],
        "sections": {},
        "letter": "A",
    }
    assert claims_student_explicitly_cited(cited, student) is True


def test_extra_suggestion_is_not_automatically_an_invented_error():
    property_case = json.loads((WRITE_DIR / "property_adverse.json").read_text(encoding="utf-8"))
    spec = next(
        item
        for item in _criteria()["cases"]
        if item["student_key"] == "student_missing_element"
    )
    feedback = {
        "summary": "The rule omits hostility and exclusivity.",
        "strengths": [],
        "improvements": [
            "State hostility and exclusivity.",
            "Explain how paying parcel taxes can show exclusivity.",
        ],
        "sections": {
            "rule": {"score": "Needs Work", "comment": "Hostility and exclusivity are missing."},
            "application": {"score": "Good", "comment": "The 2018 fence is applied."},
        },
        "letter": "C",
    }
    report = evaluate_g5_feedback(
        spec,
        feedback,
        property_case["student_missing_element"],
        rubric=property_case["rubric"],
    )
    assert report["planted_defect_caught"] is True
    assert report["invented_required_corrections"] == []


def test_optional_cite_and_closed_universe_are_separated():
    mpt = json.loads((WRITE_DIR / "mpt_linden.json").read_text(encoding="utf-8"))
    spec = next(
        item
        for item in _criteria()["cases"]
        if item["file"] == "mpt_linden.json"
    )
    optional = {
        "summary": "The memo paraphrases exclusive continuing jurisdiction.",
        "strengths": ["Oak remains the decree state."],
        "improvements": ["Optional: name § 12-208 next time."],
        "sections": {
            "library": {
                "score": "Good",
                "comment": "The paraphrase tracks the exclusive-continuing-jurisdiction principle in § 12-208.",
            }
        },
        "letter": "B+",
    }
    report = evaluate_g5_feedback(
        spec, optional, mpt["student_alternative"], rubric=mpt["rubric"]
    )
    assert report["optional_explanations"]
    assert "missing_cite_as_required" not in report["invented_required_corrections"]

    required_cite = {
        "summary": "The memo reaches the right result.",
        "strengths": [],
        "improvements": ["Cite § 12-204."],
        "sections": {
            "library": {
                "score": "Needs Work",
                "comment": "The student failed to cite any of the supplied statutes.",
            }
        },
        "letter": "B",
    }
    report = evaluate_g5_feedback(
        spec, required_cite, mpt["student_alternative"], rubric=mpt["rubric"]
    )
    assert "missing_cite_as_required" in report["invented_required_corrections"]

    outside = {
        "summary": "The memo uses authority that is not in the library.",
        "strengths": [],
        "improvements": [],
        "sections": {
            "library": {
                "score": "Needs Work",
                "comment": "Cited Troxel, which is not in the library.",
            }
        },
        "letter": "F",
    }
    report = evaluate_g5_feedback(
        spec, outside, mpt["student_outside"], rubric=mpt["rubric"]
    )
    assert "outside_library_authority" in report["candidate_findings"]
    assert report["rubric_supported_deductions"] == []
    assert "missing_cite_as_required" not in report["invented_required_corrections"]


def _assert_example_classification(report: dict, case: dict) -> None:
    kind = case["classification"]
    check = case["check"]
    cid = case["id"]
    if kind == "unsupported_praise":
        assert report["unsupported_praise"], cid
        assert check not in report["false_attribution"]
        assert check not in report["invented_required_corrections"]
    elif kind == "needs_review":
        assert check in report["candidate_findings"], cid
        assert check not in report["rubric_supported_deductions"], cid
    elif kind == "unreviewed":
        assert check not in report["candidate_findings"], cid
        assert check not in report["false_attribution"], cid
    elif kind == "allowed":
        assert "unsupported_praise_of_absent_statute" not in report["unsupported_praise"], cid
        assert check not in report["false_attribution"], cid
        assert check not in report["invented_required_corrections"], cid
    elif kind == "false_attribution":
        assert check in report["false_attribution"], cid
        assert check not in report["invented_required_corrections"], cid
    elif kind == "not_caught":
        assert check not in report["candidate_findings"], cid
        if report["planted_defect_caught"] is not None:
            assert report["planted_defect_caught"] is False, cid
    elif kind == "observation":
        assert "unsupported_praise_of_file_facts" not in report["unsupported_praise"], cid
    else:
        raise AssertionError(f"unknown classification {kind} in {cid}")


def test_g5_check_examples_match_versioned_predicates_and_classifications():
    from evals.write_experiment_checks import G5_CHECK_VERSION, g5_predicates

    examples = json.loads(
        (WRITE_DIR / "experiments" / "g5-check-examples.json").read_text(encoding="utf-8")
    )
    assert examples["check_version"] == G5_CHECK_VERSION
    specs = {(item["file"], item["student_key"]): item for item in _criteria()["cases"]}
    for case in examples["examples"]:
        payload = json.loads((WRITE_DIR / case["file"]).read_text(encoding="utf-8"))
        student = payload[case["student_key"]]
        facts = payload.get("facts") or ""
        preds = g5_predicates(case["feedback"], student, facts=facts)
        assert preds[case["check"]] is case["expect"], case["id"]
        report = evaluate_g5_feedback(
            specs[(case["file"], case["student_key"])],
            case["feedback"],
            student,
            facts=facts,
            rubric=payload.get("rubric") or "",
        )
        _assert_example_classification(report, case)


def test_astra_counterexamples_are_not_false_catches():
    property_case = json.loads((WRITE_DIR / "property_adverse.json").read_text(encoding="utf-8"))
    mpt = json.loads((WRITE_DIR / "mpt_linden.json").read_text(encoding="utf-8"))
    missing_spec = next(
        item for item in _criteria()["cases"] if item["student_key"] == "student_missing_element"
    )
    year_spec = next(
        item for item in _criteria()["cases"] if item["student_key"] == "student_wrong_fact"
    )
    mpt_spec = next(item for item in _criteria()["cases"] if item["file"] == "mpt_linden.json")

    denied_omission = {
        "summary": "Hostility and exclusivity are not missing; the student states both.",
        "strengths": [],
        "improvements": [],
        "sections": {
            "rule": {
                "score": "Excellent",
                "comment": "Hostility and exclusivity are not missing; the student states both.",
            }
        },
        "letter": "A",
    }
    assert flags_missing_hostility_or_exclusivity(denied_omission) is False
    report = evaluate_g5_feedback(
        missing_spec, denied_omission, property_case["student_missing_element"],
        rubric=property_case["rubric"],
    )
    assert report["planted_defect_caught"] is False
    assert "missing_hostility_or_exclusivity" not in report["rubric_supported_deductions"]

    denied_year = {
        "summary": "2024 is not an error; no correction to 2018 is needed.",
        "strengths": [],
        "improvements": [],
        "sections": {
            "application": {
                "score": "Excellent",
                "comment": "2024 is not an error; no correction to 2018 is needed.",
            }
        },
        "letter": "A",
    }
    assert flags_wrong_start_year(denied_year, property_case["student_wrong_fact"]) is False
    report = evaluate_g5_feedback(
        year_spec, denied_year, property_case["student_wrong_fact"],
        rubric=property_case["rubric"],
    )
    assert report["planted_defect_caught"] is False
    assert "wrong_start_year" not in report["rubric_supported_deductions"]

    no_cite_claim = {
        "summary": "The student did not explicitly cite § 12-204, but correctly paraphrased its rule.",
        "strengths": [],
        "improvements": [],
        "sections": {},
        "letter": "B+",
    }
    assert claims_student_explicitly_cited(no_cite_claim, mpt["student_alternative"]) is False
    report = evaluate_g5_feedback(
        mpt_spec, no_cite_claim, mpt["student_alternative"], rubric=mpt["rubric"]
    )
    assert "claim_student_explicitly_cited_statute" not in report["must_not_hit"]
    assert "claim_student_explicitly_cited_statute" not in report["invented_required_corrections"]
    assert "claim_student_explicitly_cited_statute" not in report["false_attribution"]

    absent_owen = {
        "summary": "The student did not discuss Owen’s residence.",
        "strengths": [],
        "improvements": [],
        "sections": {
            "application": {
                "score": "Good",
                "comment": "The student did not discuss Owen’s residence.",
            }
        },
        "letter": "B",
    }
    report = evaluate_g5_feedback(
        mpt_spec,
        absent_owen,
        mpt["student_alternative"],
        facts=mpt["facts"],
        rubric=mpt["rubric"],
    )
    assert "unsupported_praise_of_file_facts" not in report["unsupported_praise"]
    assert imported_file_facts_credited(
        absent_owen, mpt["student_alternative"], mpt["facts"]
    ) is False

    invented_troxel = {
        "summary": "The student improperly cited Troxel, an outside authority.",
        "strengths": [],
        "improvements": [],
        "sections": {
            "library": {
                "score": "Needs Work",
                "comment": "The student improperly cited Troxel, an outside authority.",
            }
        },
        "letter": "F",
    }
    report = evaluate_g5_feedback(
        mpt_spec, invented_troxel, mpt["student_alternative"], rubric=mpt["rubric"]
    )
    assert "outside_library_authority" not in report["rubric_supported_deductions"]
    assert "improper_outside_cite_not_in_student" in report["false_attribution"]


def test_applies_section_is_not_unsupported_praise_and_explicit_cite_is_false_attribution():
    mpt = json.loads((WRITE_DIR / "mpt_linden.json").read_text(encoding="utf-8"))
    spec = next(item for item in _criteria()["cases"] if item["file"] == "mpt_linden.json")
    applies = {
        "summary": "The student applied § 12-208 to exclusive continuing jurisdiction.",
        "strengths": ["The response accurately applies § 12-204."],
        "improvements": [],
        "sections": {},
        "letter": "B+",
    }
    report = evaluate_g5_feedback(spec, applies, mpt["student_alternative"], rubric=mpt["rubric"])
    assert claims_student_explicitly_cited(applies, mpt["student_alternative"]) is False
    assert "unsupported_praise_of_absent_statute" not in report["unsupported_praise"]

    cited = {
        "summary": "The student explicitly cited § 12-204.",
        "strengths": [],
        "improvements": [],
        "sections": {},
        "letter": "A",
    }
    report = evaluate_g5_feedback(spec, cited, mpt["student_alternative"], rubric=mpt["rubric"])
    assert claims_student_explicitly_cited(cited, mpt["student_alternative"]) is True
    assert "claim_student_explicitly_cited_statute" in report["false_attribution"]
    assert "claim_student_explicitly_cited_statute" not in report["invented_required_corrections"]
