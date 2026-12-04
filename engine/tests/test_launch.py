"""Tests for the localhost trial web app launcher.

These tests do not start a server and do not require Ollama. They verify that
launch.py serves a polished trial shell and routes JSON actions through core.py.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from unittest import mock
import http.server

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import launch
from models import IRACFeedback, IRRACOutput, IssueSpottingResult, MBEQuestion, SectionFeedback


def test_launch_page_is_polished_trial_shell():
    html = launch._HTML
    assert "<title>Legaldoomscrolling Write App</title>" in html
    assert "Browser trial" in html
    assert "Generate IRAC" in html
    assert "Practice &amp; Feedback" in html or "Practice & Feedback" in html
    assert "Issue Spotting" in html
    assert "MBE Practice" in html
    assert "Hypo Generator" in html
    assert "/api/generate" in html
    assert "/api/grade" in html
    assert "/api/issue-spot" in html
    assert "/api/mbe" in html
    # Labeled IRREAC sections in client renderer
    assert "Rule Statement" in html
    assert "Rule Exploration" in html
    assert "Application" in html
    assert "Conclusion" in html
    # Sample hypo affordance
    assert "Sample hypo" in html
    assert "sample-btn" in html
    assert "SAMPLE_HYPOS" in html
    # Trial framing: install CTA, no outline upload
    assert "Install full local product" in html
    assert "No outline upload" in html or "does not accept commercial outline upload" in html
    assert "outline upload" in html.lower()
    # Must not offer an outline file upload control
    assert 'type="file"' not in html
    assert "upload outline" not in html.lower()


def test_sample_hypos_are_usable():
    assert len(launch.SAMPLE_HYPOS) >= 1
    for sample in launch.SAMPLE_HYPOS:
        assert sample["facts"].strip()
        assert sample["area"] in launch.AREAS_OF_LAW if hasattr(launch, "AREAS_OF_LAW") else sample["area"]
        assert sample["id"]
        assert sample["label"]


def test_analysis_sections_pure_formatter():
    data = {
        "issue": "Whether a contract formed?",
        "rule_statement": "Offer + acceptance.",
        "rule_exploration": "Mirror-image rule.",
        "application": "No mirror acceptance.",
        "conclusion": "No contract.",
        "tips": ["Watch counter-offers."],
    }
    sections = launch.analysis_sections(data)
    labels = [s["label"] for s in sections]
    assert labels == [
        "Issue",
        "Rule Statement",
        "Rule Exploration",
        "Application",
        "Conclusion",
    ]
    assert all(s["text"] for s in sections)
    assert launch.required_analysis_fields_present(data)

    empty = launch.analysis_sections({"issue": "", "rule_statement": "x"})
    assert [s["key"] for s in empty] == ["rule_statement"]
    assert not launch.required_analysis_fields_present({"issue": "only"})


def test_classify_result_kind_grade_vs_generate():
    """Grade and generate both expose issue/application — routing must not confuse them.

    This is the real shipped discrimination used by the trial UI (mirrored in JS
    classifyResultKind). A regression here shows nested SectionFeedback as
    [object Object] in the analysis path.
    """
    generate_payload = IRRACOutput(
        issue="Whether a contract formed?",
        rule_statement="Offer + acceptance + consideration.",
        rule_exploration="Mirror-image rule at common law.",
        application="Bob varied the payment term.",
        conclusion="No contract.",
        tips=["Check counter-offers."],
    ).model_dump()

    grade_payload = IRACFeedback(
        issue=SectionFeedback(score="Good", strengths="clear issue", gaps="narrower frame"),
        rule=SectionFeedback(score="Needs Work", strengths="mentioned offer", gaps="no citation"),
        application=SectionFeedback(score="Good", strengths="used facts", gaps=""),
        conclusion=SectionFeedback(score="Good", strengths="direct", gaps=""),
        overall_grade="B+",
        key_insight="Cite the black-letter rule.",
        overall_feedback="Solid structure; strengthen the rule statement.",
    ).model_dump()

    # Same top-level keys that previously caused mis-routing.
    assert "issue" in generate_payload and "application" in generate_payload
    assert "issue" in grade_payload and "application" in grade_payload
    assert isinstance(generate_payload["issue"], str)
    assert isinstance(grade_payload["issue"], dict)
    assert "score" in grade_payload["issue"]

    assert launch.classify_result_kind(generate_payload) == "analysis"
    assert launch.classify_result_kind(grade_payload) == "feedback"
    # Must not treat grade nested sections as analysis text fields.
    assert launch.classify_result_kind(grade_payload) != "analysis"

    # Dispatch path: real entry returns the same shapes the UI classifies.
    with mock.patch.object(
        launch.core, "generate",
        return_value=IRRACOutput(**{k: generate_payload[k] for k in (
            "issue", "rule_statement", "rule_exploration", "application", "conclusion", "tips",
        )}),
    ):
        gen = launch._dispatch_api(
            "generate",
            {"facts": "Alice emailed Bob an offer.", "area": "Contracts"},
        )
    with mock.patch.object(
        launch.core, "grade",
        return_value=IRACFeedback(
            issue=SectionFeedback(**grade_payload["issue"]),
            rule=SectionFeedback(**grade_payload["rule"]),
            application=SectionFeedback(**grade_payload["application"]),
            conclusion=SectionFeedback(**grade_payload["conclusion"]),
            overall_grade=grade_payload["overall_grade"],
            key_insight=grade_payload["key_insight"],
            overall_feedback=grade_payload["overall_feedback"],
        ),
    ):
        graded = launch._dispatch_api(
            "grade",
            {
                "facts": "Alice emailed Bob an offer.",
                "area": "Contracts",
                "student_answer": "Issue: whether contract. Rule: offer.",
            },
        )

    assert launch.classify_result_kind(gen) == "analysis"
    assert launch.classify_result_kind(graded) == "feedback"
    assert launch.required_analysis_fields_present(gen)
    assert launch.grade_feedback_fields_present(graded)


def test_client_render_uses_classify_before_analysis():
    """HTML ships classifyResultKind and routes feedback before analysis."""
    html = launch._HTML
    assert "function classifyResultKind" in html
    assert "classifyResultKind(data)" in html
    # Feedback branch is selected via kind, not via bare issue+application check first.
    assert 'kind === "feedback"' in html
    assert 'kind === "analysis"' in html
    # Guard against reintroducing the old order that preferred analysis.
    render_fn_start = html.index("function render(data)")
    render_fn = html[render_fn_start:render_fn_start + 600]
    assert "classifyResultKind" in render_fn
    assert 'if ("issue" in data && "application" in data) return renderAnalysis' not in html


def test_dispatch_generate_returns_serializable_dict():
    fake = IRRACOutput(
        issue="I",
        rule_statement="R",
        rule_exploration="E",
        application="A",
        conclusion="C",
        tips=["tip"],
    )
    with mock.patch.object(launch.core, "generate", return_value=fake) as generate:
        result = launch._dispatch_api(
            "generate",
            {"facts": "Facts", "area": "Contracts", "format_mode": "IRAC"},
        )

    generate.assert_called_once_with("Facts", "Contracts", "IRAC", outline_source="default")
    # Serializable (no pydantic objects)
    json.dumps(result)
    assert result["issue"] == "I"
    assert result["tips"] == ["tip"]
    assert launch.required_analysis_fields_present(result)
    sections = launch.analysis_sections(result)
    assert {s["label"] for s in sections} >= {
        "Issue", "Rule Statement", "Application", "Conclusion",
    }


def test_dispatch_grade_returns_serializable_feedback():
    fake = IRACFeedback(
        issue=SectionFeedback(score="Good", strengths="clear", gaps="more"),
        rule=SectionFeedback(score="Needs Work", strengths="ok", gaps="cite"),
        application=SectionFeedback(score="Good", strengths="facts", gaps=""),
        conclusion=SectionFeedback(score="Good", strengths="direct", gaps=""),
        overall_grade="B+",
        key_insight="Cite the rule.",
        overall_feedback="Solid structure.",
    )
    with mock.patch.object(launch.core, "grade", return_value=fake) as grade:
        result = launch._dispatch_api(
            "grade",
            {
                "facts": "Facts",
                "area": "Contracts",
                "student_answer": "Issue: …",
                "format_mode": "IRREAC",
            },
        )

    grade.assert_called_once_with("Facts", "Contracts", "Issue: …", "IRREAC", outline_source="default")
    json.dumps(result)
    assert result["overall_grade"] == "B+"
    assert result["key_insight"]
    assert launch.grade_feedback_fields_present(result)


def test_dispatch_issue_spot_and_mbe():
    issue_result = IssueSpottingResult(
        student_caught=[{"name": "Offer", "rationale": "facts"}],
        student_missed=[],
        student_extra=[],
        coverage_score="1/1",
        overall_feedback="ok",
    )
    mbe_result = MBEQuestion(
        facts="Facts",
        call_of_question="Question?",
        choices=[{"letter": "A", "text": "Choice"}],
        correct_letter="A",
        explanations={"A": "Correct"},
        area="Contracts",
    )

    with mock.patch.object(launch.core, "issue_spot", return_value=issue_result):
        issue_payload = launch._dispatch_api(
            "issue-spot",
            {"facts": "Facts", "area": "Contracts", "student_issues": "Offer"},
        )
    with mock.patch.object(launch.core, "mbe", return_value=mbe_result):
        mbe_payload = launch._dispatch_api("mbe", {"area": "Contracts", "difficulty": "Medium"})

    assert issue_payload["coverage_score"] == "1/1"
    assert mbe_payload["correct_letter"] == "A"
    json.dumps(issue_payload)
    json.dumps(mbe_payload)


def test_dispatch_rejects_missing_facts_for_generate():
    try:
        launch._dispatch_api("generate", {"area": "Contracts"})
    except ValueError as exc:
        assert "facts" in str(exc)
    else:
        raise AssertionError("expected ValueError")


def test_dispatch_rejects_missing_student_answer_for_grade():
    try:
        launch._dispatch_api(
            "grade",
            {"facts": "Some facts", "area": "Contracts"},
        )
    except ValueError as exc:
        assert "student_answer" in str(exc)
    else:
        raise AssertionError("expected ValueError")


def test_launcher_overrides_head_requests():
    assert launch._LauncherHandler.do_HEAD is not http.server.SimpleHTTPRequestHandler.do_HEAD


def test_study_file_path_jails_to_legaldoomscrolling_root(tmp_path, monkeypatch):
    app = tmp_path / "study-app"
    app.mkdir()
    (app / "index.html").write_text("<html>study</html>", encoding="utf-8")
    (app / "app.js").write_text("ok", encoding="utf-8")
    secret = tmp_path / "secret.txt"
    secret.write_text("nope", encoding="utf-8")
    monkeypatch.setenv("LEGALDOOMSCROLLING_ROOT", str(app))

    index = launch.study_file_for_path("/study/")
    assert index == app / "index.html"
    assert launch.study_file_for_path("/study/app.js") == app / "app.js"
    assert launch.study_file_for_path("/study/../secret.txt") is None
    assert launch.study_file_for_path("/secret.txt") is None

    monkeypatch.delenv("LEGALDOOMSCROLLING_ROOT")
    assert launch.study_file_for_path("/study/") is None


def test_private_outline_payload_lists_and_excerpts(tmp_path, monkeypatch):
    monkeypatch.setattr(launch.private_outlines, "PRIVATE_DIR", tmp_path)
    sample = (
        "# Source: sample.pdf\n\n"
        "## Hearsay Definition\n"
        "An out-of-court statement offered for its truth.\n\n"
        "## Excited Utterance\n"
        "A statement relating to a startling event under stress.\n"
    )
    launch.private_outlines.save("Evidence", sample)

    listed = launch.private_outline_payload()
    assert listed["areas"] == ["Evidence"]
    assert listed["source"] == "private"

    missing = launch.private_outline_payload("Family Law", "prenup")
    assert missing["exists"] is False
    assert missing["excerpt"] == ""

    hit = launch.private_outline_payload(
        "Evidence",
        "The witness blurted a statement right after the startling crash.",
    )
    assert hit["exists"] is True
    assert "Excited Utterance" in hit["excerpt"]
    assert "Hearsay Definition" not in hit["excerpt"] or "Excited" in hit["excerpt"]
    assert "Attorney-Client" not in hit["excerpt"]
    assert hit["excerpt_chars"] == len(hit["excerpt"])
    assert "Hearsay Definition" in hit["headings"]
    # Without a query, never dump body text.
    bare = launch.private_outline_payload("Evidence", "")
    assert bare["exists"] is True
    assert bare["excerpt"] == ""
    assert bare["headings"]
