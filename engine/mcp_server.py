"""Optional MCP server exposing Legaldoomscrolling Write practice tools to Cursor/Codex agents.

Runs over stdio by default. It reuses core.py with the privacy-first
outline_source="none" default, so raw commercial outlines never leave the
local machine.

Privacy note: in MCP mode the host agent (Cursor, Codex, etc.) can
see the fact patterns, student answers, and generated responses you send to it.
Only facts and answers explicitly passed to a tool are visible; outlines are
not injected by default.

To connect from Cursor / Codex:
    python mcp_server.py
"""

from __future__ import annotations

import json

try:
    from mcp.server.fastmcp import FastMCP
except ModuleNotFoundError:
    try:
        from mcp.server.mcpserver import MCPServer as FastMCP
    except ImportError as _import_err:  # pragma: no cover - tested indirectly
        raise ImportError(
            "MCP dependency missing. Install it with: pip install 'mcp>=1.0.0'"
        ) from _import_err

import core

mcp = FastMCP("lds-write")


@mcp.tool(name="irac_generate")
def irac_generate(facts: str, area: str = "Contracts", format_mode: str = "IRREAC") -> str:
    """Generate a model IRAC/CRAC/CREAC/IRREAC analysis for a fact pattern.

    Privacy: the host agent can see `facts` and the generated analysis.
    Commercial outlines are not injected by default.

    Args:
        facts: The legal fact pattern to analyze.
        area: Area of law (e.g. Contracts, Torts, Constitutional Law).
        format_mode: IRAC | CRAC | CREAC | IRREAC (default).
    """
    return json.dumps(core.generate(facts, area, format_mode).model_dump())


@mcp.tool(name="irac_grade")
def irac_grade(facts: str, area: str, student_answer: str, format_mode: str = "IRREAC") -> str:
    """Grade a student's IRAC/essay answer against a fresh model answer.

    Privacy: the host agent can see `facts`, `student_answer`, and the
    generated feedback. Commercial outlines are not injected by default.

    Args:
        facts: The fact pattern both answers should address.
        area: Area of law.
        student_answer: The student's complete IRAC or essay text.
        format_mode: IRAC | CRAC | CREAC | IRREAC (default).
    """
    return json.dumps(core.grade(facts, area, student_answer, format_mode).model_dump())


@mcp.tool(name="irac_grade_essay")
def irac_grade_essay(facts: str, area: str, essay: str) -> str:
    """Grade a multi-issue bar-exam-style essay.

    Privacy: the host agent can see `facts`, `essay`, and the generated
    feedback. Commercial outlines are not injected by default.

    Args:
        facts: The fact pattern.
        area: Area of law.
        essay: The student's full multi-issue essay.
    """
    return json.dumps(core.grade_essay_core(facts, area, essay).model_dump())


@mcp.tool(name="irac_issue_spot")
def irac_issue_spot(facts: str, area: str, student_issues: str) -> str:
    """Score a student's issue-spotting list against a fact pattern.

    Privacy: the host agent can see `facts`, `student_issues`, and the
    generated coverage report. Commercial outlines are not injected by default.

    Args:
        facts: The fact pattern.
        area: Area of law.
        student_issues: List of issues the student spotted (one per line is best).
    """
    return json.dumps(core.issue_spot(facts, area, student_issues).model_dump())


@mcp.tool(name="irac_hypo")
def irac_hypo(
    area: str = "Contracts",
    complexity: str = "Multi-issue",
    topic: str = "",
    include_call: bool = True,
) -> str:
    """Generate a fresh MEE-style legal fact pattern.

    Privacy: the host agent can see the generated fact pattern. No student
    data or outlines are used.

    Args:
        area: Area of law.
        complexity: Single issue | Multi-issue | Comprehensive.
        topic: Optional sub-topic to anchor the fact pattern.
        include_call: If True, append an open-ended **Question:** paragraph.
    """
    return core.hypo(area, complexity, topic, include_call)


@mcp.tool(name="irac_mbe")
def irac_mbe(area: str = "Contracts", difficulty: str = "Medium") -> str:
    """Generate one fresh MBE-style multiple-choice question.

    Privacy: the host agent can see the generated question and explanations.
    No student data or outlines are used.

    Args:
        area: Area of law.
        difficulty: Easy | Medium | Hard.
    """
    return json.dumps(core.mbe(area, difficulty).model_dump())


@mcp.tool(name="irac_outline_summary")
def irac_outline_summary(area: str) -> str:
    """Return a structural summary of the built-in outline for an area.

    Privacy: this tool returns only metadata (topics, word count,
    AI-generated disclosure). It does NOT return the full outline text,
    so private/commercial outlines uploaded by the user are never exposed.

    Args:
        area: Area of law.
    """
    return json.dumps(core.outline_summary(area))


if __name__ == "__main__":
    mcp.run(transport="stdio")
