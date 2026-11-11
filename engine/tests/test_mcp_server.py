"""Tests for mcp_server.py tool handlers.

We call the decorated tool functions directly and monkeypatch the core
functions so no LLM is required.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import mcp_server
from models import IRRACOutput, IRACFeedback, IssueSpottingResult, MBEQuestion, EssayFeedback


def test_generate_tool_returns_json():
    fake = IRRACOutput(
        issue="I", rule_statement="R", rule_exploration="E",
        application="A", conclusion="C", tips=["tip"],
    )
    with mock.patch.object(mcp_server.core, "generate", return_value=fake):
        result = mcp_server.irac_generate("facts", "Contracts")
    parsed = json.loads(result)
    assert parsed["issue"] == "I"
    assert parsed["conclusion"] == "C"


def test_grade_tool_returns_json():
    fake = IRACFeedback(
        issue={"score": "Good", "strengths": "", "gaps": ""},
        rule={"score": "Good", "strengths": "", "gaps": ""},
        application={"score": "Needs Work", "strengths": "", "gaps": ""},
        conclusion={"score": "Good", "strengths": "", "gaps": ""},
        overall_grade="B",
        key_insight="x",
        overall_feedback="y",
    )
    with mock.patch.object(mcp_server.core, "grade", return_value=fake):
        result = mcp_server.irac_grade("facts", "Contracts", "student")
    parsed = json.loads(result)
    assert parsed["overall_grade"] == "B"


def test_grade_essay_tool_returns_json():
    fake = EssayFeedback(
        issues=[{"issue_name": "Offer", "student_treatment": "ok", "score": "Good", "strengths": "", "gaps": ""}],
        coverage_note="1/1",
        overall_grade="B+",
        overall_feedback="ok",
        key_insight="x",
    )
    with mock.patch.object(mcp_server.core, "grade_essay_core", return_value=fake):
        result = mcp_server.irac_grade_essay("facts", "Contracts", "essay text")
    parsed = json.loads(result)
    assert parsed["overall_grade"] == "B+"


def test_issue_spot_tool_returns_json():
    fake = IssueSpottingResult(
        student_caught=[{"name": "Offer", "rationale": "r"}],
        student_missed=[],
        student_extra=[],
        coverage_score="1/1",
        overall_feedback="ok",
    )
    with mock.patch.object(mcp_server.core, "issue_spot", return_value=fake):
        result = mcp_server.irac_issue_spot("facts", "Contracts", "Offer")
    parsed = json.loads(result)
    assert parsed["coverage_score"] == "1/1"


def test_hypo_tool_returns_text():
    with mock.patch.object(mcp_server.core, "hypo", return_value="Fact pattern."):
        result = mcp_server.irac_hypo("Torts", "Multi-issue", "Negligence")
    assert result == "Fact pattern."


def test_mbe_tool_returns_json():
    fake = MBEQuestion(
        facts="Alice offered to sell Bob her car for $5,000.",
        call_of_question="Is there a contract?",
        choices=[
            {"letter": "A", "text": "Yes, because offer and acceptance exist."},
            {"letter": "B", "text": "No, because the offer was revoked."},
            {"letter": "C", "text": "Yes, because Bob paid."},
            {"letter": "D", "text": "No, because the price was not certain."},
        ],
        correct_letter="A",
        explanations={"A": "Correct.", "B": "Wrong.", "C": "Wrong.", "D": "Wrong."},
        area="Contracts",
    )
    with mock.patch.object(mcp_server.core, "mbe", return_value=fake):
        result = mcp_server.irac_mbe("Contracts", "Medium")
    parsed = json.loads(result)
    assert parsed["correct_letter"] == "A"


def test_outline_summary_tool_returns_json():
    with mock.patch.object(mcp_server.core, "outline_summary", return_value={
        "area": "Contracts",
        "word_count": 2306,
        "topics": ["Offer", "Acceptance"],
        "ai_generated_disclosure": True,
    }):
        result = mcp_server.irac_outline_summary("Contracts")
    parsed = json.loads(result)
    assert parsed["area"] == "Contracts"
    assert parsed["ai_generated_disclosure"] is True


def test_mcp_2x_fastmcp_shim_does_not_block_server_import():
    """mcp 2.x leaves FastMCP as a stub that raises ModuleNotFoundError."""
    try:
        import mcp.server.fastmcp  # noqa: F401
        fastmcp_importable = True
    except ModuleNotFoundError:
        fastmcp_importable = False
    assert hasattr(mcp_server, "mcp")
    assert hasattr(mcp_server.mcp, "tool")
    if not fastmcp_importable:
        from mcp.server.mcpserver import MCPServer

        assert isinstance(mcp_server.mcp, MCPServer)


def test_mcp_server_does_not_run_on_import():
    """The module must import without starting the stdio loop."""
    # Import already happened at top of file; reaching here means no hang.
    assert hasattr(mcp_server, "mcp")


def test_mcp_tools_are_prefixed():
    """All exposed tool names must use the irac_ prefix to avoid collisions."""
    manager = mcp_server.mcp._tool_manager
    tool_names = set(manager._tools.keys())
    for name in tool_names:
        assert name.startswith("irac_"), f"tool {name} lacks irac_ prefix"
    assert "irac_generate" in tool_names
