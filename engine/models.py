from pydantic import BaseModel, Field
from typing import List


class IRRACOutput(BaseModel):
    """Base structured output for all supported legal-writing formats.

    The same schema is reused for IRAC, CRAC, CREAC, and IRREAC to keep
    downstream rendering and tests simple. Format-specific behavior is
    expressed through prompt instructions, not schema differences:

    - IRAC  : issue → rule_statement → application → conclusion
    - CRAC  : conclusion_first and final conclusion both live in
              `conclusion`; the prompt asks the model to state the
              bottom-line up front inside that single field.
    - CREAC : like CRAC but `rule_exploration` carries the explanation.
    - IRREAC: issue → rule_statement → rule_exploration → application → conclusion

    All fields default to empty so a partial response (truncated mid-output)
    still parses. UI layers render empty strings as placeholders rather than
    crashing — strictly better UX than ValidationError.
    """
    issue: str = Field(default="", description="Legal question framed as whether X given Y")
    rule_statement: str = Field(default="", description="Specific rule with statute/restatement citation")
    rule_exploration: str = Field(default="", description="Court interpretations, key cases, majority vs minority views")
    application: str = Field(default="", description="Element-by-element analysis of facts against each rule component")
    conclusion: str = Field(default="", description="Direct answer. For CRAC/CREAC, lead with the bottom-line conclusion, then restate it at the end.")
    tips: List[str] = Field(default_factory=list, description="Common mistakes students make on this type of issue")


class SectionFeedback(BaseModel):
    score: str = Field(description="Excellent | Good | Needs Work | Missing")
    strengths: str = Field(default="", description="What the student got right in this section")
    gaps: str = Field(default="", description="What was missing, imprecise, or incorrect")


class IRACFeedback(BaseModel):
    issue: SectionFeedback
    rule: SectionFeedback
    application: SectionFeedback
    conclusion: SectionFeedback
    overall_grade: str = Field(description="Letter grade: A, A-, B+, B, B-, C+, C, C-, D, F")
    key_insight: str = Field(description="The single most important thing the student should improve")
    overall_feedback: str = Field(description="2-3 sentence holistic assessment")


class SpottedIssue(BaseModel):
    """A single issue identified during Issue Spotting grading."""
    name: str = Field(description="Short name for the issue, e.g. 'Mirror image rule' or 'Promissory estoppel'")
    rationale: str = Field(default="", description="One-sentence reason why this issue arises in the facts")


class IssueSpottingResult(BaseModel):
    """Result of grading a student's issue-spotting drill.

    The grader categorizes every issue into one of three buckets and gives
    a coverage score. We accept defaults so a partially-emitted JSON still
    renders rather than crashing.
    """
    student_caught: List[SpottedIssue] = Field(
        default_factory=list,
        description="Real issues the student correctly identified",
    )
    student_missed: List[SpottedIssue] = Field(
        default_factory=list,
        description="Real issues the student did not list",
    )
    student_extra: List[str] = Field(
        default_factory=list,
        description="Items on the student's list that aren't real issues here",
    )
    coverage_score: str = Field(
        default="",
        description="Fraction string, e.g. '4/6' (caught / total real issues)",
    )
    overall_feedback: str = Field(
        default="",
        description="2-3 sentence holistic note for the student",
    )


class EssayIssueFeedback(BaseModel):
    """Per-issue grade inside a multi-issue essay."""
    issue_name: str = Field(default="", description="Short name for the issue")
    student_treatment: str = Field(
        default="",
        description="1-2 sentence summary of what the student wrote about this issue (or 'Not addressed')",
    )
    score: str = Field(default="Missing", description="Excellent | Good | Needs Work | Missing")
    strengths: str = Field(default="", description="What the student did well on this issue")
    gaps: str = Field(default="", description="What was missing or wrong")


# Reusable helper for robust JSON parsing of feedback outputs.
def _coerce_feedback_dict(data: dict) -> dict:
    """Ensure all string fields in a feedback structure are strings, never None."""
    if not isinstance(data, dict):
        return data
    for key, value in list(data.items()):
        if isinstance(value, dict):
            _coerce_feedback_dict(value)
        elif value is None:
            data[key] = ""
    return data


class EssayFeedback(BaseModel):
    """Result of grading a multi-issue (bar-exam-style) essay."""
    issues: List[EssayIssueFeedback] = Field(default_factory=list)
    coverage_note: str = Field(
        default="",
        description="Sentence about how many real issues were addressed, e.g. 'Addressed 4 of 6 issues'",
    )
    overall_grade: str = Field(default="", description="Letter grade")
    overall_feedback: str = Field(default="", description="2-3 sentence holistic note")
    key_insight: str = Field(default="", description="The single most important fix")


class MBEChoice(BaseModel):
    """One of the four answer choices on an MBE-style question."""
    letter: str = Field(default="", description="A, B, C, or D")
    text: str = Field(default="", description="The choice text")


class MBEQuestion(BaseModel):
    """An MBE-style multiple-choice question with explanations for every choice."""
    facts: str = Field(default="", description="Fact pattern (75-150 words)")
    call_of_question: str = Field(default="", description="The 'call' — what the question asks")
    choices: List[MBEChoice] = Field(default_factory=list)
    correct_letter: str = Field(default="", description="A | B | C | D")
    explanations: dict = Field(
        default_factory=dict,
        description='Per-choice explanation, keyed by letter: {"A": "...", "B": "..."}',
    )
    area: str = Field(default="", description="Area of law")
