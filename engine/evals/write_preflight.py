"""Token-admission preflight for Write grading. Never calls the model."""

from __future__ import annotations

from evals.token_admission import (
    TokenAdmissionError,
    admit,
    load_repo_num_ctx,
)
from evals.write_grade import (
    EXTRACT_NUM_PREDICT,
    build_extract_user_prompt,
    build_grade_from_extract_user_prompt,
    build_grade_user_prompt,
    extract_system_prompt,
    grade_system_prompt,
    validate_grade_request,
)
from irac_engine import _OLLAMA_OPTIONS


def preflight_grade_case(
    payload: dict,
    student_key: str,
    *,
    prompt_version: str,
) -> dict:
    req = validate_grade_request({**payload, "student_answer": payload[student_key]})
    system = grade_system_prompt(req["kind"], version=prompt_version)

    def build_prompt(_excerpts: str) -> str:
        return build_grade_user_prompt(req)

    try:
        report = admit(
            facts=req["facts"] + "\n" + req["student_answer"],
            excerpts="",
            system=system,
            build_prompt=build_prompt,
            num_ctx=load_repo_num_ctx(),
            num_predict=int(_OLLAMA_OPTIONS.get("num_predict") or 1536),
        )
    except TokenAdmissionError as exc:
        report = dict(exc.report)
        report["admitted"] = False
        report["reason"] = str(exc)
        report["grade_prompt_version"] = prompt_version
        report["student_key"] = student_key
        report["headroom_tokens"] = report["num_ctx"] - report["estimated_total_with_output"]
        return report
    report = dict(report)
    report["admitted"] = not report.get("rejected")
    report["grade_prompt_version"] = prompt_version
    report["student_key"] = student_key
    report["headroom_tokens"] = report["num_ctx"] - report["estimated_total_with_output"]
    return report


def _admit_report(*, facts: str, system: str, build_prompt, num_predict: int, prompt_version: str, student_key: str) -> dict:
    try:
        report = admit(
            facts=facts,
            excerpts="",
            system=system,
            build_prompt=build_prompt,
            num_ctx=load_repo_num_ctx(),
            num_predict=num_predict,
        )
    except TokenAdmissionError as exc:
        report = dict(exc.report)
        report["admitted"] = False
        report["reason"] = str(exc)
        report["grade_prompt_version"] = prompt_version
        report["student_key"] = student_key
        report["headroom_tokens"] = report["num_ctx"] - report["estimated_total_with_output"]
        return report
    report = dict(report)
    report["admitted"] = not report.get("rejected")
    report["grade_prompt_version"] = prompt_version
    report["student_key"] = student_key
    report["headroom_tokens"] = report["num_ctx"] - report["estimated_total_with_output"]
    return report


def preflight_extract_then_grade_case(
    payload: dict,
    student_key: str,
    *,
    prompt_version: str,
) -> dict:
    req = validate_grade_request({**payload, "student_answer": payload[student_key]})

    def build_extract(_excerpts: str) -> str:
        return build_extract_user_prompt(req)

    extract_report = _admit_report(
        facts=req["student_answer"],
        system=extract_system_prompt(req["kind"]),
        build_prompt=build_extract,
        num_predict=EXTRACT_NUM_PREDICT,
        prompt_version=prompt_version,
        student_key=student_key,
    )
    extract_report["stage"] = "extract"
    placeholder = {
        "demonstrated": [
            {
                "text": req["student_answer"],
                "student_excerpt": req["student_answer"][:200],
            }
        ]
    }

    def build_grade(_excerpts: str) -> str:
        return build_grade_from_extract_user_prompt(req, placeholder)

    grade_report = _admit_report(
        facts=req["facts"],
        system=grade_system_prompt(req["kind"], version=prompt_version),
        build_prompt=build_grade,
        num_predict=int(_OLLAMA_OPTIONS.get("num_predict") or 1536),
        prompt_version=prompt_version,
        student_key=student_key,
    )
    grade_report["stage"] = "grade"
    return {
        "admitted": bool(extract_report.get("admitted") and grade_report.get("admitted")),
        "extract": extract_report,
        "grade": grade_report,
        "grade_prompt_version": prompt_version,
        "student_key": student_key,
        "headroom_tokens": min(
            int(extract_report.get("headroom_tokens") or 0),
            int(grade_report.get("headroom_tokens") or 0),
        ),
    }


def format_budget_line(report: dict) -> str:
    status = "ADMIT" if report.get("admitted") else "REJECT"
    return (
        f"{status} {report.get('fixture', '')} {report.get('student_key', '')} "
        f"version={report.get('grade_prompt_version')} "
        f"num_ctx={report.get('num_ctx')} "
        f"num_predict={report.get('num_predict')} "
        f"margin={report.get('margin_tokens')} "
        f"template={report.get('template_tokens')} "
        f"system={report.get('estimated_system_tokens')} "
        f"user={report.get('estimated_user_tokens')} "
        f"prompt={report.get('estimated_prompt_tokens')} "
        f"total={report.get('estimated_total_with_output')} "
        f"headroom={report.get('headroom_tokens')}"
        + (f" reason={report.get('reason')}" if report.get("reason") else "")
    )
