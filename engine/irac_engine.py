import hashlib
import json
from typing import Any

import ollama  # used only by check_model_ready()'s ollama.list() probe
import llm_client  # thin Ollama chat() wrapper
from evals.token_admission import (
    TokenAdmissionError,
    admit,
    load_repo_modelfile_system,
    load_repo_num_ctx,
    possible_input_truncation,
)
from models import (
    IRRACOutput, IRACFeedback,
    IssueSpottingResult, EssayFeedback, MBEQuestion,
)


class IRACGenerationError(Exception):
    """Raised when the LLM fails to produce a parseable IRAC JSON response."""

    def __init__(self, message: str, raw_output: str = ""):
        super().__init__(message)
        self.raw_output = raw_output

MODEL_NAME = "lds-write"

# Supported legal-writing formats.
FORMAT_MODES = ("IRAC", "CRAC", "CREAC", "IRREAC")

# Format-specific instructions inserted into generation prompts.
# Order lives here, not in the Modelfile SYSTEM block, so CRAC/CREAC can
# require an early conclusion without fighting an issue-first iron law.
FORMAT_INSTRUCTIONS = {
    "IRAC": (
        "Format: IRAC. Order: Issue, then Rule, then Application, then Conclusion. "
        "Do not state the conclusion before the Application. "
        "Output issue, rule_statement, application, conclusion."
    ),
    "CRAC": (
        "Format: CRAC. Order: Conclusion first, then Rule, then Application, then restate Conclusion. "
        "In the conclusion field, first state the bottom-line answer, then repeat the final conclusion "
        "at the end after the application. An early conclusion is required for CRAC."
    ),
    "CREAC": (
        "Format: CREAC. Order: Conclusion first, then Rule, then Explanation (rule_exploration), "
        "then Application, then restate Conclusion. In the conclusion field, first state the bottom-line answer. "
        "Put the rule explanation (how courts interpret the rule, tests, exceptions) in rule_exploration. "
        "An early conclusion is required for CREAC."
    ),
    "IRREAC": (
        "Format: IRREAC. Order: Issue, Rule Statement, Rule Exploration, Application, Conclusion. "
        "Do not state the conclusion before the Application. "
        "Output issue, rule_statement, rule_exploration, application, conclusion."
    ),
}

# Shared Ollama config:
#   num_predict=1536  → cap output so the model can't ramble past the JSON close brace
#   keep_alive="30m"  → prevents the 6.6GB model from being unloaded from VRAM between
#                       requests; otherwise every call after 5min idle pays a 10–30s reload.
#   think=False       → CRITICAL: disables Qwen3.5's hidden chain-of-thought. This is a
#                       top-level kwarg on ollama.chat — putting it inside `options` is
#                       silently ignored, and the model burns thousands of tokens thinking
#                       before emitting any visible content.
_OLLAMA_OPTIONS = {"num_predict": 1536}
_KEEP_ALIVE = "30m"

AREAS_OF_LAW = [
    "Contracts",
    "Torts",
    "Constitutional Law",
    "Criminal Law",
    "Criminal Procedure",
    "Property",
    "Civil Procedure",
    "Evidence",
    "Administrative Law",
    "Business Associations",
    "Family Law",
    "Professional Responsibility",
]

# Frequently-tested sub-topics within each area (MEE/MBE focus). Used by the
# Hypo Generator and (later) MBE Practice to scope the fact pattern. Keeping
# the lists short — a topic should be specific enough to anchor a single
# essay/question but broad enough that the LLM has room to write a real hypo.
AREA_TOPICS = {
    "Business Associations": [
        "Agency",
        "General Partnership",
        "Limited Partnership / LLP",
        "Corporation: Formation & Promoters",
        "Corporation: Director & Officer Duties",
        "Corporation: Shareholder Rights & Derivative Suits",
        "Corporation: Piercing the Corporate Veil",
        "Corporation: Mergers & Dissolution",
        "Limited Liability Company (LLC)",
    ],
    "Contracts": [
        "Offer & Acceptance",
        "Consideration & Promissory Estoppel",
        "Defenses to Formation",
        "Statute of Frauds",
        "Performance & Breach",
        "Remedies & Damages",
        "UCC Article 2 (Sales)",
        "Third-Party Rights & Assignment",
    ],
    "Torts": [
        "Intentional Torts",
        "Negligence",
        "Strict Liability",
        "Products Liability",
        "Defamation",
        "Privacy Torts",
        "Vicarious Liability",
        "Damages & Defenses",
    ],
    "Constitutional Law": [
        "Justiciability (Standing, Ripeness, Mootness)",
        "Federalism & Commerce Clause",
        "Separation of Powers",
        "Procedural Due Process",
        "Substantive Due Process",
        "Equal Protection",
        "First Amendment: Speech",
        "First Amendment: Religion",
        "Takings",
    ],
    "Criminal Law": [
        "Actus Reus & Mens Rea",
        "Homicide",
        "Inchoate Crimes (Attempt, Solicitation, Conspiracy)",
        "Accomplice Liability",
        "Property Crimes",
        "Defenses (Self-Defense, Insanity, Duress, etc.)",
    ],
    "Criminal Procedure": [
        "Fourth Amendment: Search & Seizure",
        "Fourth Amendment: Warrants & Exceptions",
        "Fifth Amendment: Self-Incrimination & Miranda",
        "Sixth Amendment: Right to Counsel",
        "Identification Procedures",
        "Exclusionary Rule",
    ],
    "Property": [
        "Estates in Land",
        "Future Interests",
        "Concurrent Estates (JT, TIC, TBE)",
        "Landlord-Tenant",
        "Real Property Sales (Contract & Deed)",
        "Easements, Covenants, Equitable Servitudes",
        "Adverse Possession",
        "Mortgages",
        "Recording & Title",
    ],
    "Civil Procedure": [
        "Subject Matter Jurisdiction",
        "Personal Jurisdiction",
        "Venue & Removal",
        "Erie Doctrine & Choice of Law",
        "Pleadings & Motions",
        "Discovery",
        "Summary Judgment & Trial",
        "Joinder & Class Actions",
        "Preclusion (Res Judicata, Collateral Estoppel)",
    ],
    "Evidence": [
        "Relevance (FRE 401-403)",
        "Hearsay & Exceptions",
        "Character Evidence",
        "Impeachment",
        "Privileges",
        "Authentication & Best Evidence",
        "Expert & Lay Opinion",
    ],
    "Administrative Law": [
        "Rulemaking Procedures",
        "Adjudication & Due Process",
        "Judicial Review (Standing, Ripeness)",
        "Chevron / Skidmore Deference",
        "Delegation Doctrine",
    ],
    "Family Law": [
        "Marriage & Premarital Agreements",
        "Divorce Grounds",
        "Property Distribution",
        "Spousal Support / Alimony",
        "Child Custody",
        "Child Support",
        "Adoption & Termination of Parental Rights",
    ],
    "Professional Responsibility": [
        "Conflicts of Interest",
        "Confidentiality",
        "Client Funds & Trust Accounts",
        "Fees & Fee-Splitting",
        "Candor Toward the Tribunal",
        "Solicitation & Advertising",
        "Reporting Misconduct",
    ],
}

# ── prompts ────────────────────────────────────────────────────────────────────

GENERATE_PROMPT = """Analyze this American law school hypo using the requested legal-writing format.
{format_instruction}

Rules for the analysis:
- Do not invent case citations. Cite only well-known public sources (statutes, Restatement sections, landmark cases) you are confident about. If unsure, say "citation unavailable" rather than fabricate.
- Distinguish rule statement (black-letter rule/elements) from rule exploration (interpretation, standards, exceptions).
- Application must be element-by-element, mapping specific facts to each legal element.
- Conclusion must answer the issue directly and must not introduce new facts or rules.
- Raise and resolve the best counterargument when the facts support a plausible dispute; never leave the counterargument unanswered.
- If outline excerpts are provided, paraphrase only; do not quote them verbatim.
- Conclusion must be consistent with the application and must not hedge unless uncertainty is genuine and explained.
- Keep the JSON compact. Close the JSON object. Do not rewrite a finished section.

Respond ONLY with valid JSON. No text before or after the JSON.

Area of Law: {area}

Facts:
{facts}

JSON response:"""

# Variant used when a built-in/cached outline is available. Excerpts are
# paraphrase-source, never to be quoted verbatim.
GENERATE_PROMPT_WITH_OUTLINE = """Analyze this American law school hypo using the requested legal-writing format.
{format_instruction}

Rules for the analysis:
- Do not invent case citations. Cite only well-known public sources (statutes, Restatement sections, landmark cases) you are confident about. If unsure, say "citation unavailable" rather than fabricate.
- Distinguish rule statement (black-letter rule/elements) from rule exploration (interpretation, standards, exceptions).
- Application must be element-by-element, mapping specific facts to each legal element.
- Conclusion must answer the issue directly and must not introduce new facts or rules.
- Raise and resolve the best counterargument when the facts support a plausible dispute.
- Keep the JSON compact. Close the JSON object. Do not rewrite a finished section.

The following excerpts are from the built-in rule-reference outline for this area.
Use them to inform the rule citations, terminology, and analysis emphasis.
Do NOT copy verbatim — paraphrase. Treat this as background context.

--- RULE-REFERENCE EXCERPTS ---
{excerpts}
---

Area of Law: {area}

Facts:
{facts}

JSON response:"""

FEEDBACK_SYSTEM = """You are a tough but fair American law school professor grading a student's IRAC-style answer against a model IRREAC.

Grading dimensions (score each section "Excellent" / "Good" / "Needs Work" / "Missing"):
1. Issue spotting — precise framing, all relevant issues.
2. Rule accuracy — correct rule, elements, exceptions. Rule must be portable blackletter (no party names / $ figures). A case-specific holding dumped into Rule is a miss — Rule ≠ Holding.
3. Rule explanation — doctrinal context, citations, majority/minority where relevant.
4. Application — element-by-element fact mapping; best counterargument raised and resolved. Outcome-determinative facts only.
5. Conclusion — direct answer, no new facts/rules, consistent with application. This is where the case-like Holding lands for the hypo.
6. Citation quality — public sources only; no invented citations.

Scoring weights and non-negotiables:
- Application carries the most weight. A strong rule with weak application cannot score above "Needs Work" overall. (Reasoning is the exam muscle.)
- A conclusion that introduces new facts or rules is automatically "Needs Work" or "Missing" in conclusion.
- Invented or uncertain citations must be flagged in the "rule" or "citation" feedback and reduce the score.
- If the student stated the conclusion before completing the application, call it out explicitly (unless the assigned format is CRAC/CREAC).
- If the student put a yes/no holding where the Rule should be portable elements, say so and point them to move it into Application/Conclusion.

Additional rules:
- Be specific — quote or paraphrase exact parts of the student's answer.
- Be honest — do not inflate scores; law school grading is rigorous.
- Be constructive — say how to improve, not just what is wrong.
- Overall grade uses a realistic law school curve (most get B or B+; A is exceptional).

Respond ONLY with valid JSON:
{
  "issue": {"score": "Excellent|Good|Needs Work|Missing", "strengths": "...", "gaps": "..."},
  "rule": {"score": "Excellent|Good|Needs Work|Missing", "strengths": "...", "gaps": "..."},
  "application": {"score": "Excellent|Good|Needs Work|Missing", "strengths": "...", "gaps": "..."},
  "conclusion": {"score": "Excellent|Good|Needs Work|Missing", "strengths": "...", "gaps": "..."},
  "overall_grade": "A|A-|B+|B|B-|C+|C|C-|D|F",
  "key_insight": "The single most important thing the student should fix or add",
  "overall_feedback": "2-3 sentence holistic assessment"
}"""

FEEDBACK_PROMPT = """Area of Law: {area}

Facts:
{facts}

--- MODEL IRREAC ---
Issue: {model_issue}
Rule Statement: {model_rule_statement}
Rule Exploration: {model_rule_exploration}
Application: {model_application}
Conclusion: {model_conclusion}

--- STUDENT IRAC ---
Issue: {student_issue}
Rule: {student_rule}
Application: {student_application}
Conclusion: {student_conclusion}

Grade the student's IRAC. Respond ONLY with valid JSON."""

WHOLE_STUDENT_FEEDBACK_PROMPT = """Area of Law: {area}

Facts:
{facts}

--- MODEL IRREAC (the reference) ---
Issue: {model_issue}
Rule Statement: {model_rule_statement}
Rule Exploration: {model_rule_exploration}
Application: {model_application}
Conclusion: {model_conclusion}

--- STUDENT IRAC (provided as ONE block of text — first identify the
Issue, Rule, Application, and Conclusion sections inside it, then grade
each one separately against the model) ---
{student_text}

Grade the student's IRAC against the model. Respond ONLY with valid JSON."""

ISSUE_SPOT_SYSTEM = """You are a tough but fair American law school professor running an issue-spotting drill.

Your job is NOT to write a full IRAC. You are only judging COVERAGE: did the student spot every issue the facts raise?

Rules:
- First, internally identify EVERY real issue the facts raise in the given area of law, including threshold, procedural, and sub-issues. Do not list issues from unrelated areas.
- Then compare to the student's listed issues.
- For each real issue, decide: did the student catch it (full or substantial match), or miss it (no plausible match in their list)?
- A loose paraphrase counts as a catch — focus on substance, not exact wording.
- If the student listed something that isn't actually an issue here, put it in "student_extra".
- coverage_score is "<caught> / <total_real_issues>", e.g. "4/6".
- Be specific in rationales — quote a fact that triggers each issue.
- Distinguish major issues from minor sub-issues; do not inflate the real-issue count with trivial duplicates.
- If the facts raise a counterargument, an issue about that counterargument counts as a real issue.

Output ONLY valid JSON:
{
  "student_caught": [{"name": "<issue>", "rationale": "<one sentence>"}],
  "student_missed": [{"name": "<issue>", "rationale": "<one sentence>"}],
  "student_extra":  ["<thing student listed that isn't really an issue>"],
  "coverage_score": "X/Y",
  "overall_feedback": "<2-3 sentence holistic note>"
}"""


ISSUE_SPOT_PROMPT = """Area of Law: {area}

Facts:
{facts}

Student's spotted issues (one per line):
{student_issues}

Grade the coverage. Respond ONLY with valid JSON."""


ESSAY_SYSTEM = """You are a tough but fair American law school professor grading a student's
multi-issue essay answer. Bar-exam-style essays raise multiple legal issues and the student
must address each one with full IRAC or IRREAC (Issue, Rule, Application, Conclusion).

Grading procedure:
1. First, internally identify EVERY real issue the facts raise, including threshold and sub-issues.
2. For each real issue, locate what the student wrote (quote/paraphrase briefly).
   If they didn't address it at all, mark "Missing".
3. Score each issue on rule accuracy, rule explanation, element-by-element application, counterargument handling, and conclusion discipline: Excellent / Good / Needs Work / Missing.
4. Aggregate to a realistic letter grade (most students get B/B+; A is exceptional).
5. Coverage matters — addressing 4 of 6 issues with weak analysis generally outscores addressing 2 of 6 well.
6. Application carries more weight than rule statement inside each issue; rule accuracy and application together carry more than conclusion.
7. Cite-check: flag any invented case or statute citation; public-source citations are a plus. If a citation is invented, say so explicitly.
8. Conclusion discipline: a conclusion that introduces new facts or rules is a serious gap.

Output ONLY valid JSON:
{
  "issues": [
    {
      "issue_name": "<short name>",
      "student_treatment": "<1-2 sentence summary of what the student wrote, or 'Not addressed'>",
      "score": "Excellent | Good | Needs Work | Missing",
      "strengths": "<what they did well, or empty if Missing>",
      "gaps": "<what was missing or wrong>"
    }
  ],
  "coverage_note": "Addressed X of Y issues",
  "overall_grade": "A | A- | B+ | B | B- | C+ | C | C- | D | F",
  "overall_feedback": "<2-3 sentence holistic note>",
  "key_insight": "<single most important fix>"
}"""


ESSAY_PROMPT = """Area of Law: {area}

Facts:
{facts}

Student's essay (multi-issue):
{essay}

Grade the essay. Respond ONLY with valid JSON."""


MBE_SYSTEM = """You are a bar exam question writer creating ONE original MBE-style multiple choice question.

Style guide (mimic the actual MBE):
- Facts: a tight 75-150 word fact pattern. No fluff.
- Call of question: precise — "Who is most likely to prevail?", "Which of the following is the strongest argument...", etc.
- Four choices labeled A, B, C, D. Single best answer.
- Distractors must be plausible — common student mistakes, partially correct, or wrong rule application. Never absurd.
- Test core doctrine in the area, not trivia.
- The correct answer reflects the majority/MBE-tested rule unless the call says otherwise.

For EACH choice (correct AND incorrect), explain WHY in 1-2 sentences. The explanations are the
teaching moment — be specific.

Output ONLY valid JSON:
{
  "facts": "...",
  "call_of_question": "...",
  "choices": [
    {"letter": "A", "text": "..."},
    {"letter": "B", "text": "..."},
    {"letter": "C", "text": "..."},
    {"letter": "D", "text": "..."}
  ],
  "correct_letter": "A | B | C | D",
  "explanations": {
    "A": "Why A is right or wrong",
    "B": "...",
    "C": "...",
    "D": "..."
  },
  "area": "<the area provided>"
}"""


MBE_PROMPT = """Generate one MBE-style question.

Area of Law: {area}
Difficulty: {difficulty}

Output ONLY valid JSON."""


HYPO_SYSTEM = """You are a law professor writing an original MEE-style (Multistate Essay Exam) fact pattern for a law school student.

Style guide:
- Bar-exam realism. Use ordinary names (Alice, Bob, Carol — or invent your own), specific dates, concrete dollar amounts, and named places.
- Raise legal issues CLEARLY through the facts but NEVER name a legal doctrine in the narrative. The student must spot the issues from the facts.
- Hit core doctrine in the given area of law. Avoid trivia.
- If a TOPIC is specified, anchor the fact pattern firmly within that topic. Other areas may incidentally arise but the dominant issues must come from the named topic.
- Word counts:
    Single issue:   80-150 words, 1-2 issues.
    Multi-issue:    200-400 words, 3-6 issues.
    Comprehensive:  400-600 words, 5-8 issues, bar-exam length.

If a "Call of question" should be included, append it on a new paragraph at the end, prefixed exactly with **Question:** (markdown bold). Use OPEN-ENDED phrasing — never name the doctrine. Examples:
  • "**Question:** What rights and remedies do the parties have? Discuss."
  • "**Question:** How should the court rule on each of Alice's claims?"
  • "**Question:** Discuss all defenses available to Bob."

If "no call" is requested, output ONLY the fact pattern with no question and no labels.

Output is plain prose with markdown bold for the optional Question line. NO JSON. NO bullet list of issues. NO analysis. NO topic header."""


HYPO_PROMPT = """Generate one original MEE-style fact pattern.

Area of Law:   {area}
{topic_line}
Complexity:    {complexity}
Call of question: {call}

Fact pattern (plain prose only{call_hint}):"""


DEFAULT_OUTLINE_SYSTEM = """You are a legal study-guide writer creating a concise, source-informed, exam-focused rule-reference outline for American law school students.

Output plain-text markdown for the requested area of law. Follow this exact structure for each major topic:

## Topic Name

**Black-letter rule**: 1-2 sentences stating the rule/standard.

**Elements**:
1. ...
2. ...

**Exceptions / defenses**:
- ...

**Exam triggers**: brief fact-pattern signals that usually raise this issue.

**Common student mistakes**: traps the grader watches for.

**Citation anchors**: statute sections, Restatement sections, or well-known cases (e.g., UCC § 2-207; Restatement (Second) of Contracts § 24; Marbury v. Madison, 5 U.S. (1 Cranch) 137 (1803)).

Rules:
- Synthetic only — paraphrase; do not copy sentences from sources.
- No invented cases or citations. If unsure, say "citation unavailable."
- Majority/MBE-tested rule first; note minority or common exceptions where exam-relevant.
- No practice questions, no long case explanations, no treatise history.
- Target 1,500–2,500 words. Plain prose; no JSON; markdown headings and bullet lists only."""


DEFAULT_OUTLINE_PROMPT = """Write a synthetic, source-informed, exam-focused rule-reference outline for the area of law below.

Area of Law: {area}

Sub-topics to cover (where relevant): {topics}

Cite public sources only (statutes, Restatement sections, landmark cases, public explainers). Paraphrase everything. Do not quote commercial bar-prep or treatise text.

Plain-text markdown outline:"""


# ── functions ──────────────────────────────────────────────────────────────────

def _chat(system: str | None, user: str, use_json: bool = True) -> dict:
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": user})
    kwargs = {
        "model": MODEL_NAME,
        "messages": messages,
        "options": _OLLAMA_OPTIONS,
        "keep_alive": _KEEP_ALIVE,
        "think": False,
    }
    if use_json:
        kwargs["format"] = "json"
    return llm_client.chat(**kwargs)


# Bumped when generate prompts / outline resolution semantics change for evals.
EVAL_PROMPT_VERSION = "2026-09-09-p0b"


def resolve_outline_excerpts(
    area: str,
    facts: str,
    outline_source: str = "default",
) -> tuple[str, str]:
    """Return (excerpts, effective_source_label).

    `outline_source`:
      "default" — private excerpts first, then bundled/cached outlines
      "bundled" — repo/bundled outlines only (never ~/.legaldoomscrolling/private_outlines)
      "none"    — no outline context

    Effective labels: "none" | "private" | "bundled".
    Token admission (not this function) trims excerpts to complete rule units.
    """
    source = (outline_source or "none").strip().lower()
    if source not in {"default", "bundled", "none"}:
        source = "none"
    if source == "none":
        return "", "none"

    if source == "default":
        try:
            import private_outlines as _po
            private = _po.excerpt_for(area, facts)
            if private.strip():
                return private, "private"
        except Exception:
            pass
        # Product fallback: user cache shadows bundled files.
        try:
            import default_outlines as _do
            extras = _do.load(area) or ""
            if extras.strip():
                return extras, "bundled"
        except Exception:
            pass
        return "", "none"

    # "bundled": repo pack only — never private dirs or ~/.legaldoomscrolling caches.
    try:
        import default_outlines as _do
        extras = _do.load_bundled(area) or ""
        if extras.strip():
            return extras, "bundled"
    except Exception:
        pass
    return "", "none"


def _format_instruction(format_mode: str) -> str:
    fmt = format_mode.upper() if format_mode else "IRREAC"
    if fmt not in FORMAT_MODES:
        fmt = "IRREAC"
    return FORMAT_INSTRUCTIONS[fmt]


def _render_generate_prompt(facts: str, area: str, extras: str, format_mode: str) -> str:
    fmt_instruction = _format_instruction(format_mode)
    if extras:
        return GENERATE_PROMPT_WITH_OUTLINE.format(
            area=area, facts=facts.strip(), excerpts=extras,
            format_instruction=fmt_instruction,
        )
    return GENERATE_PROMPT.format(
        area=area, facts=facts.strip(), format_instruction=fmt_instruction,
    )


def _build_generate_prompt(
    facts: str,
    area: str,
    outline_source: str = "default",
    format_mode: str = "IRREAC",
    excerpts: str | None = None,
) -> str:
    """Pick GENERATE_PROMPT or its outline-augmented variant based on source.

    `outline_source`:
      "default" — private excerpts first, then bundled/cached outlines
      "bundled" — bundled/cached outlines only (eval-safe; no private dirs)
      "none"    — no outline context; LLM uses only its own training knowledge

    `format_mode`:
      "IRAC" | "CRAC" | "CREAC" | "IRREAC" (default).

    Pass `excerpts` to skip a second resolve. `None` resolves; `""` means none.

    All sub-imports are lazy so this module stays importable in environments
    without filesystem state.
    """
    if excerpts is None:
        extras, _effective = resolve_outline_excerpts(area, facts, outline_source)
    else:
        extras = excerpts
    return _render_generate_prompt(facts, area, extras, format_mode)


def prepare_generate_prompt(
    facts: str,
    area: str,
    outline_source: str = "default",
    format_mode: str = "IRREAC",
) -> tuple[str, dict]:
    """Resolve excerpts once, admit against num_ctx, return (prompt, meta)."""
    excerpts, effective = resolve_outline_excerpts(area, facts, outline_source)

    def build_prompt(extras: str) -> str:
        return _render_generate_prompt(facts, area, extras, format_mode)

    system = load_repo_modelfile_system()
    num_ctx = load_repo_num_ctx()
    try:
        admission = admit(
            facts=facts,
            excerpts=excerpts,
            system=system,
            build_prompt=build_prompt,
            num_ctx=num_ctx,
            num_predict=int(_OLLAMA_OPTIONS.get("num_predict") or 1536),
        )
    except TokenAdmissionError as exc:
        return "", {
            "outline_source_effective": effective,
            "outline_excerpt": "",
            "admission": exc.report,
            "rejected": True,
            "admission_error": str(exc),
        }
    admitted = admission["admitted_excerpts"]
    prompt = build_prompt(admitted)
    return prompt, {
        "outline_source_effective": effective,
        "outline_excerpt": admitted,
        "admission": admission,
        "rejected": False,
        "admission_error": "",
    }


def _parse_irreac_json_meta(json_str: str, raw_output: str = "") -> tuple[IRRACOutput, dict]:
    """Parse JSON into IRRACOutput and report whether repair/partial recovery ran.

    A repaired or partial parse sets `parse_repaired=True`. Callers that treat
    completion as a quality gate must not count repaired parses as clean passes.
    """
    meta = {
        "parse_ok": False,
        "parse_repaired": False,
        "parse_partial": False,
        "parse_error": "",
    }
    try:
        out = IRRACOutput(**json.loads(json_str))
        meta["parse_ok"] = True
        return out, meta
    except json.JSONDecodeError as exc:
        meta["parse_error"] = f"json: {exc}"
    except (TypeError, ValueError) as exc:
        meta["parse_error"] = f"schema: {exc}"

    try:
        repaired = _repair_truncated_json(json_str)
        repaired_obj = json.loads(repaired)
        if repaired_obj:
            out = IRRACOutput(**repaired_obj)
            meta["parse_ok"] = True
            meta["parse_repaired"] = True
            return out, meta
    except (json.JSONDecodeError, TypeError, ValueError) as exc:
        meta["parse_error"] = f"repair: {exc}"

    partial = _extract_partial_fields(raw_output or json_str)
    if partial is not None and any(partial.values()):
        out = IRRACOutput(**partial)
        meta["parse_ok"] = True
        meta["parse_repaired"] = True
        meta["parse_partial"] = True
        return out, meta

    raise IRACGenerationError(
        "The model did not return a valid IRAC object. Try again or rephrase your fact pattern.",
        raw_output=raw_output,
    )


def _parse_irreac_json(json_str: str, raw_output: str = "") -> IRRACOutput:
    """Parse the model's JSON into an IRRACOutput with best-effort recovery."""
    out, _meta = _parse_irreac_json_meta(json_str, raw_output=raw_output)
    return out


def _extract_partial_fields(text: str) -> dict[str, Any] | None:
    """Grep the raw model output for quoted string values following known keys.

    This is intentionally brittle — it is only used as a last-ditch recovery so
    the user sees *something* instead of a generic failure. Returns None if no
    known keys were found, signaling that the output is truly unrecoverable.
    """
    fields = ["issue", "rule_statement", "rule_exploration", "application", "conclusion"]
    result = {f: "" for f in fields}
    found_any = False
    for field in fields:
        marker = f'"{field}":'
        idx = text.find(marker)
        if idx == -1:
            continue
        # Scan forward to find the opening quote of the string value.
        val_start = text.find('"', idx + len(marker))
        if val_start == -1:
            continue
        # Accumulate until the next unescaped closing quote.
        value = []
        i = val_start + 1
        while i < len(text):
            ch = text[i]
            if ch == "\\" and i + 1 < len(text):
                value.append(text[i + 1])
                i += 2
                continue
            if ch == '"':
                break
            value.append(ch)
            i += 1
        result[field] = "".join(value)
        found_any = True
    return result if found_any else None


REQUIRED_IRAC_FIELDS = ("issue", "rule_statement", "application", "conclusion")


def required_sections_nonempty(result: Any) -> bool:
    return all(str(getattr(result, k, "") or "").strip() for k in REQUIRED_IRAC_FIELDS)


def generate_irreac(facts: str, area: str = "Contracts",
                    outline_source: str = "default",
                    format_mode: str = "IRREAC") -> IRRACOutput:
    out, meta = generate_irreac_recorded(
        facts=facts, area=area, outline_source=outline_source, format_mode=format_mode,
    )
    if not meta.get("parse_ok"):
        raise IRACGenerationError(
            "The model did not return a valid IRAC object. Try again or rephrase your fact pattern.",
            raw_output=meta.get("raw_response") or "",
        )
    return out


def generate_irreac_recorded(
    facts: str,
    area: str = "Contracts",
    outline_source: str = "default",
    format_mode: str = "IRREAC",
    timeout: float = 180.0,
) -> tuple[IRRACOutput, dict]:
    """Generate IRREAC and return (result, completion_metadata).

    Metadata includes outline resolution, raw response, Ollama timing/token
    fields when present, and parse repair flags. A repaired parse must not be
    treated as a clean completion for quality gates.

    Irrecoverable JSON still returns an empty IRRACOutput plus metadata
    (timing, raw response, hashes). `generate_irreac` raises in that case.
    """
    prompt, prepared = prepare_generate_prompt(facts, area, outline_source, format_mode)
    excerpts = prepared.get("outline_excerpt") or ""
    effective_source = prepared.get("outline_source_effective") or "none"
    admission = prepared.get("admission") or {}
    meta: dict[str, Any] = {
        "outline_source_requested": outline_source,
        "outline_source_effective": effective_source,
        "outline_excerpt_chars": len(excerpts),
        "outline_excerpt": excerpts,
        "outline_excerpt_sha256": hashlib.sha256(excerpts.encode()).hexdigest(),
        "prompt_chars": len(prompt),
        "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest() if prompt else "",
        "prompt_version": EVAL_PROMPT_VERSION,
        "format_mode": format_mode,
        "model": MODEL_NAME,
        "effective_options": {
            **_OLLAMA_OPTIONS,
            "timeout": timeout,
            "keep_alive": _KEEP_ALIVE,
            "format": "json",
        },
        "raw_response": "",
        "done_reason": "",
        "prompt_eval_count": None,
        "prompt_eval_cached_count": None,
        "eval_count": None,
        "total_duration_ns": None,
        "load_duration_ns": None,
        "parse_ok": False,
        "parse_repaired": False,
        "parse_partial": False,
        "parse_error": "",
        "clean_completion": False,
        "admission": admission,
        "possible_input_truncation": False,
        "hit_context_ceiling": False,
    }
    if prepared.get("rejected"):
        meta["parse_error"] = prepared.get("admission_error") or "token admission rejected"
        return IRRACOutput(), meta
    resp = llm_client.chat(
        model=MODEL_NAME,
        messages=[{"role": "user", "content": prompt}],
        format="json",
        options=_OLLAMA_OPTIONS,
        keep_alive=_KEEP_ALIVE,
        think=False,
        timeout=timeout,
    )
    raw = ""
    if isinstance(resp, dict):
        raw = (resp.get("message") or {}).get("content") or ""
        meta["done_reason"] = str(resp.get("done_reason") or "")
        meta["prompt_eval_count"] = resp.get("prompt_eval_count")
        meta["prompt_eval_cached_count"] = resp.get("prompt_eval_cached_count")
        meta["eval_count"] = resp.get("eval_count")
        meta["total_duration_ns"] = resp.get("total_duration")
        meta["load_duration_ns"] = resp.get("load_duration")
    else:
        raw = getattr(getattr(resp, "message", None), "content", "") or ""
        meta["done_reason"] = str(getattr(resp, "done_reason", "") or "")
        meta["prompt_eval_count"] = getattr(resp, "prompt_eval_count", None)
        meta["prompt_eval_cached_count"] = getattr(resp, "prompt_eval_cached_count", None)
        meta["eval_count"] = getattr(resp, "eval_count", None)
        meta["total_duration_ns"] = getattr(resp, "total_duration", None)
        meta["load_duration_ns"] = getattr(resp, "load_duration", None)
    meta["raw_response"] = raw
    estimated = int(admission.get("estimated_prompt_tokens") or 0)
    meta["possible_input_truncation"] = possible_input_truncation(
        estimated,
        meta.get("prompt_eval_count"),
        meta.get("prompt_eval_cached_count"),
    )
    num_ctx = int(admission.get("num_ctx") or 0)
    prompt_n = int(meta.get("prompt_eval_count") or 0)
    eval_n = int(meta.get("eval_count") or 0)
    meta["hit_context_ceiling"] = bool(num_ctx and prompt_n and eval_n and (prompt_n + eval_n) >= num_ctx)
    try:
        out, parse_meta = _parse_irreac_json_meta(raw, raw_output=raw)
        meta.update(parse_meta)
    except IRACGenerationError as exc:
        meta["parse_ok"] = False
        meta["parse_error"] = str(exc)
        out = IRRACOutput()
    done = meta.get("done_reason") or ""
    done_ok = done in {"", "stop", "done"}
    meta["clean_completion"] = bool(
        meta["parse_ok"]
        and not meta["parse_repaired"]
        and done_ok
        and required_sections_nonempty(out)
    )
    return out, meta


def generate_default_outline(area: str) -> str:
    """Generate a plain-text rule-reference outline for `area`.

    Called lazily by `default_outlines.get_or_generate()` / `regenerate()` when
    no bundled or cached outline exists. Uses a higher token budget than a
    single IRAC because the output is a multi-topic reference.
    """
    topics = AREA_TOPICS.get(area, [])
    topics_str = ", ".join(topics) if topics else "(cover the core doctrines in this area)"
    prompt = DEFAULT_OUTLINE_PROMPT.format(area=area, topics=topics_str)
    resp = llm_client.chat(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": DEFAULT_OUTLINE_SYSTEM},
            {"role": "user", "content": prompt},
        ],
        options={"num_predict": 2000},
        keep_alive=_KEEP_ALIVE,
        think=False,
    )
    return resp["message"]["content"].strip()


def _repair_truncated_json(text: str) -> str:
    """Attempt a cheap structural repair for a truncated JSON object.

    Common failure mode: the model hit `num_predict` and stopped mid-object.
    We count braces/brackets and close the outermost JSON object. This is a
    best-effort helper; if the output is still invalid, callers should fall back.
    """
    if not text.strip():
        return "{}"

    # Find the first top-level '{' and ignore any leading prose.
    start = text.find("{")
    if start == -1:
        return "{}"
    text = text[start:]

    open_count = 0
    close_idx = -1
    for i, ch in enumerate(text):
        if ch == "{":
            open_count += 1
        elif ch == "}":
            open_count -= 1
            if open_count == 0:
                close_idx = i
                break

    if close_idx == -1:
        # Truncated: close all remaining braces.
        text += "}" * open_count

    # Also try to balance stray unclosed brackets inside string values — this is
    # intentionally lightweight; complex invalid JSON still fails later.
    open_square = text.count("[") - text.count("]")
    if open_square > 0:
        text += "]" * open_square

    return text


# Section markers detected in the streaming JSON to show live progress
_SECTION_LABELS = {
    '"issue"':           ("I — Issue",           "Identifying the legal issue..."),
    '"rule_statement"':  ("R — Rule Statement",   "Retrieving applicable rules..."),
    '"rule_exploration"':("R — Rule Exploration", "Exploring case law and interpretations..."),
    '"application"':     ("A — Application",      "Applying rules to the facts..."),
    '"conclusion"':      ("C — Conclusion",       "Drafting conclusion..."),
    '"tips"':            ("Tips",                 "Preparing study tips..."),
}


def stream_irreac(facts: str, area: str = "Contracts",
                  outline_source: str = "default",
                  format_mode: str = "IRREAC"):
    """
    Yields progress events while streaming the IRAC generation.
    Event types:
      ("status", label)   — a new IRAC section has started
      ("token",  text)    — raw token (for optional live display)
      ("done",   IRRACOutput) — generation complete, parsed result

    outline_source: "default" | "none" — see _build_generate_prompt.
    format_mode: "IRAC" | "CRAC" | "CREAC" | "IRREAC".
    """
    prompt, prepared = prepare_generate_prompt(facts, area, outline_source, format_mode)
    if prepared.get("rejected"):
        yield ("status", prepared.get("admission_error") or "token admission rejected")
        yield ("done", IRRACOutput())
        return
    # NOTE: format="json" + stream=True buffers the entire response before yielding
    # any tokens, defeating streaming. We omit format here and parse JSON manually.
    stream = llm_client.chat(
        model=MODEL_NAME,
        messages=[{"role": "user", "content": prompt}],
        stream=True,
        options=_OLLAMA_OPTIONS,
        keep_alive=_KEEP_ALIVE,
        think=False,
    )

    full_text = ""
    seen_sections = set()
    token_count = 0
    _TOKEN_STEP = 40  # emit a "tick" event every N tokens for progress animation

    for chunk in stream:
        token = chunk["message"]["content"]
        full_text += token
        token_count += 1
        yield ("token", token)

        if token_count % _TOKEN_STEP == 0:
            yield ("tick", token_count)

        for marker, (_, label) in _SECTION_LABELS.items():
            if marker in full_text and marker not in seen_sections:
                seen_sections.add(marker)
                yield ("status", label)
                break

    # Extract JSON — model may wrap output in markdown fences or thinking tags
    json_start = full_text.find('{')
    json_end = full_text.rfind('}') + 1
    json_str = full_text[json_start:json_end] if json_start != -1 else full_text
    result = _parse_irreac_json(json_str, full_text)
    yield ("done", result)



def compare_irac(
    facts: str,
    area: str,
    student_issue: str = "",
    student_rule: str = "",
    student_application: str = "",
    student_conclusion: str = "",
    model_irac: IRRACOutput | None = None,
    student_full_text: str = "",
) -> IRACFeedback:
    """Grade a student IRAC against the AI-drafted model IRREAC.

    The student input can come in two shapes:
      • Section by section: pass `student_issue/rule/application/conclusion`
        and leave `student_full_text` empty.
      • Whole-paste: pass `student_full_text` (the four section args are
        ignored). The grader is told to identify the I/R/A/C sections
        inside the block before scoring each one.
    """
    if model_irac is None:
        raise ValueError("compare_irac requires a model_irac (the AI-drafted reference).")

    if student_full_text.strip():
        prompt = WHOLE_STUDENT_FEEDBACK_PROMPT.format(
            area=area,
            facts=facts.strip(),
            model_issue=model_irac.issue,
            model_rule_statement=model_irac.rule_statement,
            model_rule_exploration=model_irac.rule_exploration,
            model_application=model_irac.application,
            model_conclusion=model_irac.conclusion,
            student_text=student_full_text.strip(),
        )
    else:
        prompt = FEEDBACK_PROMPT.format(
            area=area,
            facts=facts.strip(),
            model_issue=model_irac.issue,
            model_rule_statement=model_irac.rule_statement,
            model_rule_exploration=model_irac.rule_exploration,
            model_application=model_irac.application,
            model_conclusion=model_irac.conclusion,
            student_issue=student_issue.strip() or "(not provided)",
            student_rule=student_rule.strip() or "(not provided)",
            student_application=student_application.strip() or "(not provided)",
            student_conclusion=student_conclusion.strip() or "(not provided)",
        )
    resp = _chat(FEEDBACK_SYSTEM, prompt, use_json=True)
    return IRACFeedback(**json.loads(resp["message"]["content"]))


def generate_hypo(
    area: str = "Contracts",
    complexity: str = "Multi-issue",
    topic: str = "",
    include_call: bool = True,
) -> str:
    """Generate one fresh MEE-style fact pattern. Plain text — no JSON wrapper.

    Parameters
    ----------
    area : str
        One of AREAS_OF_LAW.
    complexity : str
        "Single issue" | "Multi-issue" | "Comprehensive". Maps to target word
        count and issue count via the system prompt.
    topic : str
        Optional sub-topic from AREA_TOPICS[area]. Empty string means
        "any topic in the area". When provided, the LLM anchors the hypo
        firmly within that topic.
    include_call : bool
        When True (Long Essay / Compare), the fact pattern ends with a
        **Question:** call-of-question paragraph. When False (Issue
        Spotting), only the facts — preserves the spotter exercise.
    """
    topic_line = f"Topic:         {topic}" if topic else "Topic:         (any in this area)"
    call = "Yes — include MEE-style **Question:** paragraph at the end." if include_call else "No — facts only, no question."
    call_hint = "" if include_call else ", facts only — no Question line"
    prompt = HYPO_PROMPT.format(
        area=area, topic_line=topic_line, complexity=complexity,
        call=call, call_hint=call_hint,
    )
    resp = llm_client.chat(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": HYPO_SYSTEM},
            {"role": "user", "content": prompt},
        ],
        options={"num_predict": 1500},
        keep_alive=_KEEP_ALIVE,
        think=False,
    )
    return resp["message"]["content"].strip()


def generate_mbe_question(area: str = "Contracts", difficulty: str = "Medium") -> MBEQuestion:
    """Generate one fresh MBE-style question. Output budget is generous because
    the JSON has 4 choices + 4 explanations.
    """
    prompt = MBE_PROMPT.format(area=area, difficulty=difficulty)
    resp = llm_client.chat(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": MBE_SYSTEM},
            {"role": "user", "content": prompt},
        ],
        format="json",
        options={"num_predict": 2000},
        keep_alive=_KEEP_ALIVE,
        think=False,
    )
    return MBEQuestion(**json.loads(resp["message"]["content"]))


def grade_essay(facts: str, area: str, essay: str) -> EssayFeedback:
    """Grade a multi-issue essay. Bigger token budget than IRAC since output
    has one feedback block per issue plus aggregates.
    """
    prompt = ESSAY_PROMPT.format(
        area=area, facts=facts.strip(), essay=essay.strip() or "(empty)",
    )
    resp = llm_client.chat(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": ESSAY_SYSTEM},
            {"role": "user", "content": prompt},
        ],
        format="json",
        options={"num_predict": 2400},  # multi-issue output runs longer
        keep_alive=_KEEP_ALIVE,
        think=False,
    )
    return EssayFeedback(**json.loads(resp["message"]["content"]))


def grade_issue_spot(facts: str, area: str, student_issues: str) -> IssueSpottingResult:
    """Grade a student's issue-spotting drill against the facts.

    student_issues is the raw textarea content — the model handles formatting
    (one per line, numbered, bulleted, prose-style — all OK).
    """
    prompt = ISSUE_SPOT_PROMPT.format(
        area=area,
        facts=facts.strip(),
        student_issues=student_issues.strip() or "(none provided)",
    )
    resp = _chat(ISSUE_SPOT_SYSTEM, prompt, use_json=True)
    return IssueSpottingResult(**json.loads(resp["message"]["content"]))


def check_model_ready() -> bool:
    try:
        models = ollama.list()
        names = [m.model for m in models.models]
        return any(MODEL_NAME in n for n in names)
    except Exception:
        return False
