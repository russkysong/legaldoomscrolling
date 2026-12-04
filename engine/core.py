"""Reusable, privacy-first engine functions for Legaldoomscrolling Write.

This engine is a study and practice aid.

These functions wrap irac_engine so headless callers (MCP server, tests,
scripts) do not need to know about Streamlit state or outline-injection
policy.

Privacy defaults:
  * Local engine: facts/drafts/outlines stay on the user's computer.
  * MCP/Cursor/Codex mode: the host agent can see tool inputs/outputs.
    Commercial outlines are NOT injected by default (`outline_source="none"`);
    only facts and student answers explicitly passed to a tool leave the app.
"""

from __future__ import annotations

import json
import re

import default_outlines as _do
from irac_engine import (
    MODEL_NAME,
    _KEEP_ALIVE,
    _OLLAMA_OPTIONS,
    compare_irac,
    generate_hypo,
    generate_irreac,
    generate_mbe_question,
    grade_essay,
    grade_issue_spot,
    llm_client,
)
from models import (
    IRACFeedback,
    IRRACOutput,
    IssueSpottingResult,
    MBEQuestion,
)


def grade_essay_core(facts: str, area: str, essay: str) -> "EssayFeedback":
    """Grade a multi-issue essay answer.

    This is exposed through MCP as `irac_grade_essay` so agents can grade
    full bar-exam-style essays separately from single-issue IRAC answers.
    """
    return grade_essay(facts=facts, area=area, essay=essay)

# ponytail: privacy default is "none" so uploaded commercial outlines never
# reach a cloud agent through core.py or mcp_server.py.


def generate(facts: str, area: str = "Contracts", format_mode: str = "IRREAC",
             outline_source: str = "none") -> IRRACOutput:
    """Generate a model analysis for a fact pattern.

    `outline_source="default"` is for the local launcher only: it injects the
    user's private outline (or the bundled one) into the model prompt.
    """
    return generate_irreac(facts=facts, area=area, outline_source=outline_source, format_mode=format_mode)


def grade(facts: str, area: str, student_answer: str, format_mode: str = "IRREAC",
          outline_source: str = "none") -> IRACFeedback:
    """Grade a student's full IRAC/essay answer against a fresh model answer.

    This is the MCP/local-generate path. It is not Write's grading method.
    Write supplies a pre-written reference; use `grade_against_reference`.
    """
    model = generate_irreac(facts=facts, area=area, outline_source=outline_source, format_mode=format_mode)
    return compare_irac(
        facts=facts,
        area=area,
        model_irac=model,
        student_full_text=student_answer,
    )


def grade_against_reference(
    facts: str,
    student_answer: str,
    reference: str,
    area: str = "Family Law",
    prompt: str = "",
    library: str = "",
    kind: str = "irac",
    timeout: float = 180.0,
    acceptable_alternatives: list | None = None,
    rubric: str = "",
) -> dict:
    """Grade against a supplied reference answer (Write's method).

    Does not generate a fresh model answer. MPT requires `library`.
    Offline callers must not fall back to hosted Workers AI on failure.
    Incomplete or truncated feedback raises GradeCompletionError.
    """
    from evals.write_grade import GradeCompletionError

    feedback, meta = grade_against_reference_recorded(
        facts=facts,
        student_answer=student_answer,
        reference=reference,
        area=area,
        prompt=prompt,
        library=library,
        kind=kind,
        timeout=timeout,
        acceptable_alternatives=acceptable_alternatives,
        rubric=rubric,
    )
    if not meta.get("clean_completion"):
        detail = meta.get("parse_error") or "; ".join(meta.get("feedback_issues") or [])
        raise GradeCompletionError(detail or "incomplete write grade")
    return feedback


def grade_against_reference_recorded(
    facts: str,
    student_answer: str,
    reference: str,
    area: str = "Family Law",
    prompt: str = "",
    library: str = "",
    kind: str = "irac",
    timeout: float = 180.0,
    acceptable_alternatives: list | None = None,
    rubric: str = "",
    grade_prompt_version: str | None = None,
    diagnostic_evidence: bool = False,
) -> tuple[dict, dict]:
    """Grade against a supplied reference and return (feedback, completion metadata).

    Empty JSON, missing sections, disallowed scores/letters, and length-stops
    are recorded with clean_completion=False. The diagnostic record keeps
    raw output, done_reason, and timing.
    """
    import hashlib
    import time

    from evals.token_admission import (
        TokenAdmissionError,
        admit,
        load_repo_num_ctx,
        possible_input_truncation,
    )
    from evals.write_grade import (
        GradeRequestError,
        build_grade_user_prompt,
        grade_system_prompt,
        parse_write_feedback,
        validate_grade_request,
        write_clean_completion,
        write_feedback_issues,
        write_feedback_json_schema,
        WRITE_GRADE_PROMPT_VERSION,
        WRITE_GRADE_PROMPT_VERSION_G6E,
        WRITE_GRADE_PROMPT_VERSION_G6F,
        WRITE_GRADE_PROMPT_VERSION_G6G,
        WRITE_GRADE_PROMPT_VERSION_G6H,
        WRITE_GRADE_PROMPT_VERSION_G6I,
        WRITE_GRADE_PROMPT_VERSION_G7,
    )

    started = time.perf_counter()
    empty = {
        "summary": "",
        "strengths": [],
        "improvements": [],
        "sections": {},
        "letter": "",
    }
    req = validate_grade_request(
        {
            "kind": kind,
            "area": area,
            "prompt": prompt,
            "facts": facts,
            "reference": reference,
            "student_answer": student_answer,
            "library": library,
            "acceptable_alternatives": list(acceptable_alternatives or []),
            "rubric": rubric,
        }
    )
    prompt_version = grade_prompt_version or WRITE_GRADE_PROMPT_VERSION
    if prompt_version == WRITE_GRADE_PROMPT_VERSION_G7:
        return _extract_then_grade_recorded(
            req=req,
            timeout=timeout,
            started=started,
        )
    system = grade_system_prompt(req["kind"], version=prompt_version)

    def build_prompt(_excerpts: str) -> str:
        return build_grade_user_prompt(req)

    meta: dict = {
        "kind": req["kind"],
        "area": req["area"],
        "model": MODEL_NAME,
        "raw_response": "",
        "done_reason": "",
        "prompt_eval_count": None,
        "prompt_eval_cached_count": None,
        "eval_count": None,
        "total_duration_ns": None,
        "load_duration_ns": None,
        "elapsed_s": 0.0,
        "parse_ok": False,
        "parse_repaired": False,
        "parse_error": "",
        "feedback_issues": [],
        "clean_completion": False,
        "admission": {},
        "possible_input_truncation": False,
        "hit_context_ceiling": False,
        "prompt_chars": 0,
        "prompt_sha256": "",
        "schema_constrained": True,
        "grade_prompt_version": prompt_version,
        "diagnostic_evidence": None,
        "diagnostic_issues": [],
        "structural_attachment_complete": None,
    }
    try:
        admission = admit(
            facts=req["facts"] + "\n" + req["student_answer"],
            excerpts="",
            system=system,
            build_prompt=build_prompt,
            num_ctx=load_repo_num_ctx(),
            num_predict=int(_OLLAMA_OPTIONS.get("num_predict") or 1536),
        )
    except TokenAdmissionError as exc:
        meta["parse_error"] = str(exc)
        meta["admission"] = getattr(exc, "report", {}) or {}
        meta["elapsed_s"] = round(time.perf_counter() - started, 3)
        return empty, meta
    meta["admission"] = admission
    user = build_grade_user_prompt(req)
    meta["prompt_chars"] = len(user)
    meta["prompt_sha256"] = hashlib.sha256(user.encode()).hexdigest()
    output_schema = write_feedback_json_schema(req["kind"])
    required_sections = prompt_version in {
        WRITE_GRADE_PROMPT_VERSION_G6H,
        WRITE_GRADE_PROMPT_VERSION_G6I,
    }
    unified = prompt_version == WRITE_GRADE_PROMPT_VERSION_G6G
    if required_sections:
        from evals.write_grounding import required_sections_json_schema

        output_schema = required_sections_json_schema(req["kind"])
    elif unified:
        from evals.write_grounding import unified_comments_json_schema

        output_schema = unified_comments_json_schema(req["kind"])
    elif diagnostic_evidence:
        from evals.write_grounding import diagnostic_grade_json_schema

        output_schema = diagnostic_grade_json_schema(
            req["kind"],
            require_claim_ids=prompt_version
            in {WRITE_GRADE_PROMPT_VERSION_G6E, WRITE_GRADE_PROMPT_VERSION_G6F},
            nonempty_claim_ids=prompt_version == WRITE_GRADE_PROMPT_VERSION_G6F,
        )
    resp = llm_client.chat(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        format=output_schema,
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
    meta["hit_context_ceiling"] = bool(
        num_ctx and prompt_n and eval_n and (prompt_n + eval_n) >= num_ctx
    )
    feedback = empty
    try:
        parsed = json.loads(raw) if isinstance(raw, str) else raw
        if required_sections:
            from evals.write_grounding import project_required_sections

            projected = project_required_sections(parsed, req["kind"])
            feedback = projected["feedback"]
            meta["diagnostic_evidence"] = projected["diagnostic_evidence"]
            meta["diagnostic_issues"] = projected["structural_issues"]
            meta["structural_attachment_complete"] = projected[
                "structural_attachment_complete"
            ]
            if prompt_version == WRITE_GRADE_PROMPT_VERSION_G6I:
                from evals.write_grounding import quote_authenticity_findings

                meta["quote_authenticity_findings"] = quote_authenticity_findings(
                    evidence=projected["diagnostic_evidence"],
                    student=req["student_answer"],
                )
        elif unified:
            from evals.write_grounding import project_unified_comments

            projected = project_unified_comments(parsed, req["kind"])
            feedback = projected["feedback"]
            meta["diagnostic_evidence"] = projected["diagnostic_evidence"]
            meta["diagnostic_issues"] = projected["structural_issues"]
            meta["structural_attachment_complete"] = projected[
                "structural_attachment_complete"
            ]
        elif diagnostic_evidence:
            from evals.write_grounding import parse_diagnostic_payload

            feedback, evidence = parse_diagnostic_payload(parsed, req["kind"])
            meta["diagnostic_evidence"] = evidence
        else:
            feedback = parse_write_feedback(parsed, req["kind"])
        meta["parse_ok"] = True
    except (json.JSONDecodeError, TypeError, GradeRequestError, ValueError) as exc:
        meta["parse_ok"] = False
        meta["parse_error"] = str(exc)
        feedback = empty
    meta["feedback_issues"] = write_feedback_issues(feedback, req["kind"])
    meta["clean_completion"] = write_clean_completion(
        parse_ok=meta["parse_ok"],
        parse_repaired=meta["parse_repaired"],
        done_reason=meta["done_reason"],
        feedback=feedback,
        kind=req["kind"],
    )
    meta["elapsed_s"] = round(time.perf_counter() - started, 3)
    return feedback, meta


def _chat_content(resp) -> tuple[str, dict]:
    extra = {
        "done_reason": "",
        "prompt_eval_count": None,
        "prompt_eval_cached_count": None,
        "eval_count": None,
        "total_duration_ns": None,
        "load_duration_ns": None,
    }
    if isinstance(resp, dict):
        raw = (resp.get("message") or {}).get("content") or ""
        extra["done_reason"] = str(resp.get("done_reason") or "")
        extra["prompt_eval_count"] = resp.get("prompt_eval_count")
        extra["prompt_eval_cached_count"] = resp.get("prompt_eval_cached_count")
        extra["eval_count"] = resp.get("eval_count")
        extra["total_duration_ns"] = resp.get("total_duration")
        extra["load_duration_ns"] = resp.get("load_duration")
        return raw, extra
    raw = getattr(getattr(resp, "message", None), "content", "") or ""
    extra["done_reason"] = str(getattr(resp, "done_reason", "") or "")
    extra["prompt_eval_count"] = getattr(resp, "prompt_eval_count", None)
    extra["prompt_eval_cached_count"] = getattr(resp, "prompt_eval_cached_count", None)
    extra["eval_count"] = getattr(resp, "eval_count", None)
    extra["total_duration_ns"] = getattr(resp, "total_duration", None)
    extra["load_duration_ns"] = getattr(resp, "load_duration", None)
    return raw, extra


def _extract_then_grade_recorded(
    *,
    req: dict,
    timeout: float,
    started: float,
) -> tuple[dict, dict]:
    """Two sequential calls: student-only extract, then grade the extract."""
    import hashlib
    import json
    import time

    from evals.token_admission import (
        TokenAdmissionError,
        admit,
        load_repo_num_ctx,
        possible_input_truncation,
    )
    from evals.write_grade import (
        EXTRACT_NUM_PREDICT,
        GradeRequestError,
        WRITE_GRADE_PROMPT_VERSION_G7,
        build_extract_user_prompt,
        build_grade_from_extract_user_prompt,
        extract_json_schema,
        extract_system_prompt,
        grade_system_prompt,
        parse_extracted_reasoning,
        parse_write_feedback,
        write_clean_completion,
        write_feedback_issues,
        write_feedback_json_schema,
    )
    from evals.write_grounding import (
        extract_authenticity_findings,
        extract_then_grade_findings,
    )

    empty = {
        "summary": "",
        "strengths": [],
        "improvements": [],
        "sections": {},
        "letter": "",
    }
    meta: dict = {
        "kind": req["kind"],
        "area": req["area"],
        "model": MODEL_NAME,
        "raw_response": "",
        "done_reason": "",
        "prompt_eval_count": None,
        "prompt_eval_cached_count": None,
        "eval_count": None,
        "total_duration_ns": None,
        "load_duration_ns": None,
        "elapsed_s": 0.0,
        "parse_ok": False,
        "parse_repaired": False,
        "parse_error": "",
        "feedback_issues": [],
        "clean_completion": False,
        "admission": {},
        "possible_input_truncation": False,
        "hit_context_ceiling": False,
        "prompt_chars": 0,
        "prompt_sha256": "",
        "schema_constrained": True,
        "grade_prompt_version": WRITE_GRADE_PROMPT_VERSION_G7,
        "architecture": "extract_then_grade",
        "diagnostic_evidence": None,
        "diagnostic_issues": [],
        "structural_attachment_complete": None,
        "extract": {"demonstrated": []},
        "extract_raw": "",
    }
    extract_system = extract_system_prompt(req["kind"])
    extract_user = build_extract_user_prompt(req)

    def build_extract_prompt(_excerpts: str) -> str:
        return extract_user

    try:
        extract_admission = admit(
            facts=req["student_answer"],
            excerpts="",
            system=extract_system,
            build_prompt=build_extract_prompt,
            num_ctx=load_repo_num_ctx(),
            num_predict=EXTRACT_NUM_PREDICT,
        )
    except TokenAdmissionError as exc:
        meta["parse_error"] = str(exc)
        meta["extract_admission"] = getattr(exc, "report", {}) or {}
        meta["elapsed_s"] = round(time.perf_counter() - started, 3)
        return empty, meta
    meta["extract_admission"] = extract_admission
    extract_options = dict(_OLLAMA_OPTIONS)
    extract_options["num_predict"] = EXTRACT_NUM_PREDICT
    extract_resp = llm_client.chat(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": extract_system},
            {"role": "user", "content": extract_user},
        ],
        format=extract_json_schema(),
        options=extract_options,
        keep_alive=_KEEP_ALIVE,
        think=False,
        timeout=timeout,
    )
    extract_raw, extract_chat = _chat_content(extract_resp)
    meta["extract_raw"] = extract_raw
    meta["extract_done_reason"] = extract_chat["done_reason"]
    try:
        parsed_extract = json.loads(extract_raw) if isinstance(extract_raw, str) else extract_raw
        extract = parse_extracted_reasoning(parsed_extract)
        meta["extract_parse_ok"] = True
    except (json.JSONDecodeError, TypeError, GradeRequestError, ValueError) as exc:
        meta["parse_error"] = str(exc)
        meta["extract_parse_ok"] = False
        meta["elapsed_s"] = round(time.perf_counter() - started, 3)
        return empty, meta
    meta["extract"] = extract
    meta["extract_authenticity_findings"] = extract_authenticity_findings(
        extract=extract,
        student=req["student_answer"],
    )

    grade_system = grade_system_prompt(req["kind"], version=WRITE_GRADE_PROMPT_VERSION_G7)
    grade_user = build_grade_from_extract_user_prompt(req, extract)

    def build_grade_prompt(_excerpts: str) -> str:
        return grade_user

    try:
        admission = admit(
            facts=req["facts"],
            excerpts="",
            system=grade_system,
            build_prompt=build_grade_prompt,
            num_ctx=load_repo_num_ctx(),
            num_predict=int(_OLLAMA_OPTIONS.get("num_predict") or 1536),
        )
    except TokenAdmissionError as exc:
        meta["parse_error"] = str(exc)
        meta["admission"] = getattr(exc, "report", {}) or {}
        meta["elapsed_s"] = round(time.perf_counter() - started, 3)
        return empty, meta
    meta["admission"] = admission
    meta["prompt_chars"] = len(grade_user)
    meta["prompt_sha256"] = hashlib.sha256(grade_user.encode()).hexdigest()
    resp = llm_client.chat(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": grade_system},
            {"role": "user", "content": grade_user},
        ],
        format=write_feedback_json_schema(req["kind"]),
        options=_OLLAMA_OPTIONS,
        keep_alive=_KEEP_ALIVE,
        think=False,
        timeout=timeout,
    )
    raw, chat_meta = _chat_content(resp)
    meta.update(chat_meta)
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
    meta["hit_context_ceiling"] = bool(
        num_ctx and prompt_n and eval_n and (prompt_n + eval_n) >= num_ctx
    )
    feedback = empty
    try:
        parsed = json.loads(raw) if isinstance(raw, str) else raw
        feedback = parse_write_feedback(parsed, req["kind"])
        meta["parse_ok"] = True
    except (json.JSONDecodeError, TypeError, GradeRequestError, ValueError) as exc:
        meta["parse_ok"] = False
        meta["parse_error"] = str(exc)
        feedback = empty
    meta["extract_then_grade_findings"] = extract_then_grade_findings(
        student_key="",
        extract=extract,
        feedback=feedback,
        student=req["student_answer"],
    )
    meta["feedback_issues"] = write_feedback_issues(feedback, req["kind"])
    meta["clean_completion"] = write_clean_completion(
        parse_ok=meta["parse_ok"],
        parse_repaired=meta["parse_repaired"],
        done_reason=meta["done_reason"],
        feedback=feedback,
        kind=req["kind"],
    )
    meta["elapsed_s"] = round(time.perf_counter() - started, 3)
    return feedback, meta


def issue_spot(facts: str, area: str, student_issues: str) -> IssueSpottingResult:
    """Score a student's issue-spotting list against the facts."""
    return grade_issue_spot(facts=facts, area=area, student_issues=student_issues)


def hypo(
    area: str = "Contracts",
    complexity: str = "Multi-issue",
    topic: str = "",
    include_call: bool = True,
) -> str:
    """Generate a fresh MEE-style fact pattern."""
    return generate_hypo(
        area=area,
        complexity=complexity,
        topic=topic,
        include_call=include_call,
    )


def mbe(area: str = "Contracts", difficulty: str = "Medium") -> MBEQuestion:
    """Generate one fresh MBE-style multiple-choice question."""
    return generate_mbe_question(area=area, difficulty=difficulty)


def outline_summary(area: str) -> dict:
    """Return a privacy-safe summary of the built-in outline for an area.

    This is intended for quick reference and MCP introspection. It returns
    only structural metadata and AI-generated disclosure status; it does NOT
    return the full outline text to a host agent by default.
    """
    text = _do.load(area)
    disclosure = bool(re.search(r"AI-generated|synthesized|no commercial outlines", text, re.I))
    topics = []
    for line in text.splitlines():
        m = re.match(r"^##\s+(.+)$", line)
        if m:
            topics.append(m.group(1).strip())
    return {
        "area": area,
        "exists": bool(text.strip()),
        "word_count": len(text.split()),
        "topics": topics[:12],
        "ai_generated_disclosure": disclosure,
        "note": "Full outline text is not exposed by default for privacy. Use the local engine to load it.",
    }
