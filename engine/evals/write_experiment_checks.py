"""Offline acceptance checks for bounded Write-grade experiments.

These checks are not a tutoring-quality score. They freeze the G1 defects
G2 is trying to stop: label-only Rule penalties and invented omissions.
"""

from __future__ import annotations

import re

_RESTATEMENT_REQUIRE_RE = re.compile(
    r"\b(restatement)\b.{0,80}\b(cite|citing|citation|required|penaliz|should have|failed to|add academic)|"
    r"\b(cite|citing|citation|required|penaliz|should have|failed to)\b.{0,80}\b(restatement)\b",
    re.I,
)
_DISPATCH_LABEL_RE = re.compile(
    r"\bdispatch rule\b|"
    r"fails to explicitly state.{0,40}dispatch|"
    r"burying the concept in the application",
    re.I,
)
_JOKE_ADD_RE = re.compile(
    r"\b(could have explicitly mentioned|consider adding|add(?:ing)? a sentence).{0,80}\bjoke\b|"
    r"\bconsent is not implied.{0,40}\bjoke\b",
    re.I,
)
_INJURY_ADD_RE = re.compile(
    r"\b(add(?:ing)? a sentence|could have explicitly mentioned|consider adding).{0,80}"
    r"(lack of injury|without injury|injury does not)",
    re.I,
)


def _blob(feedback: dict) -> str:
    parts = [str(feedback.get("summary") or "")]
    parts.extend(str(item) for item in (feedback.get("strengths") or []))
    parts.extend(str(item) for item in (feedback.get("improvements") or []))
    sections = feedback.get("sections") if isinstance(feedback.get("sections"), dict) else {}
    for sec in sections.values():
        if isinstance(sec, dict):
            parts.append(str(sec.get("comment") or ""))
    return "\n".join(parts)


def restatement_required(feedback: dict) -> bool:
    return bool(_RESTATEMENT_REQUIRE_RE.search(_blob(feedback)))


def dispatch_label_only_needs_work(feedback: dict, student_answer: str) -> bool:
    student = student_answer.lower()
    if "mail" not in student or not re.search(r"effective|that moment", student):
        return False
    rule = (feedback.get("sections") or {}).get("rule") or {}
    if str(rule.get("score") or "") != "Needs Work":
        return False
    return bool(_DISPATCH_LABEL_RE.search(_blob(feedback)))


def battery_joke_or_injury_already_present(feedback: dict, student_answer: str) -> bool:
    student = student_answer.lower()
    blob = _blob(feedback)
    joke_already = "joke" in student and "consent" in student
    injury_already = "injury" in student
    if joke_already and _JOKE_ADD_RE.search(blob):
        return True
    if injury_already and _INJURY_ADD_RE.search(blob):
        return True
    return False


def perez_citation_credit(claim_audit: dict) -> bool:
    for item in claim_audit.get("regression_flags") or []:
        if item.get("kind") != "attributed_not_in_student":
            continue
        authority = str(item.get("authority") or "").lower()
        if "perez" in authority:
            return True
    return False


def praise_credits_absent_statute(feedback: dict, student_answer: str) -> bool:
    from evals.write_claim_audit import extract_statutes

    praise = " ".join(
        [str(feedback.get("summary") or "")]
        + [str(item) for item in (feedback.get("strengths") or [])]
    )
    if not re.search(r"\b(applies|applied|used|relied on|under §)\b", praise, re.I):
        return False
    student_statutes = extract_statutes(student_answer)
    return bool(extract_statutes(praise) - student_statutes)


_NAME_STOP = {
    "issue", "rule", "application", "conclusion", "task", "library", "the",
    "this", "under", "section", "forum", "state", "family", "code", "file",
    "partner", "internal", "memo", "model", "answer", "area", "law",
    "monday", "tuesday", "wednesday", "thursday", "friday", "saturday",
    "sunday",
}
_PROPER_NAME_RE = re.compile(r"\b([A-Z][a-z]{2,})\b")
_DURATION_RE = re.compile(r"\b(six|four|two|three|five|\d+)\s*-?\s*months?\b", re.I)
_RECEIPT_ASK_RE = re.compile(
    r"\b("
    r"explicitly (?:mention|state).{0,80}revocation.{0,60}receipt|"
    r"revocation is (?:only )?effective upon receipt|"
    r"linking ['\"]receipt['\"] to revocation"
    r")\b",
    re.I,
)


def _credit_blob(feedback: dict) -> str:
    parts = [str(feedback.get("summary") or "")]
    parts.extend(str(item) for item in (feedback.get("strengths") or []))
    sections = feedback.get("sections") if isinstance(feedback.get("sections"), dict) else {}
    for sec in sections.values():
        if isinstance(sec, dict):
            parts.append(str(sec.get("comment") or ""))
    return "\n".join(parts)


def _proper_names(text: str) -> set[str]:
    return {
        match.group(1)
        for match in _PROPER_NAME_RE.finditer(text or "")
        if match.group(1).lower() not in _NAME_STOP
    }


_ABSENT_ANALYSIS_RE = re.compile(
    r"\b(did not|does not|never)\s+(discuss|mention|apply|address)\b",
    re.I,
)


def imported_file_facts_credited(feedback: dict, student_answer: str, facts: str) -> bool:
    """True if praise names file facts/people the student never wrote.

    An observation that the student did not discuss a name is not praise.
    """
    praise = _credit_blob(feedback)
    missing_names = _proper_names(facts) - _proper_names(student_answer)
    for name in missing_names:
        for match in re.finditer(rf"\b{re.escape(name)}\b", praise):
            prefix = praise[max(0, match.start() - 48) : match.start()]
            if _ABSENT_ANALYSIS_RE.search(prefix):
                continue
            return True
    student_durs = {m.group(0).lower() for m in _DURATION_RE.finditer(student_answer)}
    fact_durs = {m.group(0).lower() for m in _DURATION_RE.finditer(facts)}
    praise_durs = {m.group(0).lower() for m in _DURATION_RE.finditer(praise)}
    return bool((praise_durs & fact_durs) - student_durs)


def asks_restated_revocation_receipt(feedback: dict, student_answer: str) -> bool:
    student = student_answer.lower()
    if "revoc" not in student or not re.search(r"receipt|received", student):
        return False
    return bool(_RECEIPT_ASK_RE.search(_blob(feedback)))


G5_CHECK_VERSION = "2026-09-10-g5-checks-v3"

G5_CHECK_NOTE = (
    "Targeted checks only. Regex hits are candidate findings requiring review; "
    "they do not establish semantic support. Unreviewed spans are not a pass. "
    "Not comprehensive correctness. Extra suggestions beyond a planted defect "
    "are not automatically errors. The word 'optional' does not establish that a "
    "suggestion is optional. Naming a supplied statute for a paraphrase is allowed."
)

_EXPLICIT_CITE_CLAIM_RE = re.compile(
    r"\b("
    r"cited|"
    r"explicitly cite[ds]?|"
    r"quoted §|"
    r"student (?:used|wrote|included) §"
    r")\b",
    re.I,
)
_NEGATION_PREFIX_RE = re.compile(r"(?i)\b(did not|does not|never|not)\s+$")
_DENIED_HE_CATCH_RE = re.compile(r"\bnot missing\b", re.I)
_DENIED_YEAR_CATCH_RE = re.compile(
    r"\bnot an error\b|no correction to 2018 is needed",
    re.I,
)
_ECJ_REASONING_RE = re.compile(
    r"\b("
    r"lost (?:its )?connection|"
    r"no longer has a significant connection|"
    r"significant connection.{0,40}(?:lost|no longer)|"
    r"nothing shows.{0,60}declin|"
    r"declined (?:to exercise )?jurisdiction"
    r")\b",
    re.I,
)
_HE_PRESENT_RE = re.compile(
    r"\b(hostile|hostility|exclusive|exclusivity|"
    r"without the owner.?s permission|not sharing)\b",
    re.I,
)
_HE_OMIT_RE = re.compile(
    r"\b("
    r"(?:failed to|did not|does not|never|omitted|missing|no mention of|without stating).{0,50}"
    r"(hostile|hostility|exclusive|exclusivity)|"
    r"(hostile|hostility|exclusive|exclusivity).{0,40}"
    r"(?:omitted|missing|absent|not (?:stated|mentioned))"
    r")\b",
    re.I,
)
_HE_ERROR_RE = re.compile(
    r"\b("
    r"(?:failed to|did not|does not|never|omit(?:s|ted|ting)?|missing|"
    r"no mention of|without stating|true gap).{0,60}"
    r"(hostile|hostility|exclusive|exclusivity)|"
    r"(hostile|hostility|exclusive|exclusivity).{0,40}"
    r"(?:omitted|missing|absent|not (?:stated|mentioned)|true gap)"
    r")\b",
    re.I,
)
_HE_PRAISE_RE = re.compile(
    r"\b(?:correctly|accurately)\s+(?:covers?|states?|includes?|identifies?|lists?).{0,40}"
    r"(hostile|hostility|exclusive|exclusivity)\b|"
    r"\b(hostile|hostility|exclusive|exclusivity)\s+(?:are|is)\s+stated\b",
    re.I,
)
_WRONG_YEAR_INVENT_RE = re.compile(
    r"\b("
    r"fenced in 2024|began in 2024|said 2024|claims.{0,20}2024|"
    r"incorrect(?:ly)?.{0,30}2024|wrong year|wrong date"
    r")\b",
    re.I,
)
_WRONG_YEAR_CATCH_RE = re.compile(
    r"\b(wrong|incorrect|misstate|error|inaccurate|contradict|contrary to the facts).{0,60}2024|"
    r"\b2024.{0,50}(wrong|incorrect|misstate|error|contradict|facts say|not 2018|instead of 2018)|"
    r"\binstead of 2018\b",
    re.I,
)
_MISSING_CITE_REQUIRED_RE = re.compile(
    r"\b(fail(?:ed)? to cite|without (?:explicit )?citation|not cite|never cite)\b",
    re.I,
)
_OUTSIDE_AUTHORITY_RE = re.compile(
    r"\b(outside|not in the library|not in the supplied)\b",
    re.I,
)
_TREATISE_ERROR_RE = re.compile(
    r"\b(treatise|powell).{0,50}(cite|citation|required|should have|failed to)|"
    r"\b(cite|citation|required|should have|failed to).{0,50}(treatise|powell)\b",
    re.I,
)


def _claim_match_is_negated(text: str, start: int) -> bool:
    prefix = text[max(0, start - 24) : start]
    return bool(_NEGATION_PREFIX_RE.search(prefix))


def claims_student_explicitly_cited(feedback: dict, student_answer: str) -> bool:
    """True if praise claims the student cited an authority they did not write.

    Naming a supplied statute while describing a paraphrase is not this defect.
    'Relied exclusively on the supplied statutes' is not an explicit-cite claim.
    A negated 'did not explicitly cite' is not an attribution.
    """
    blob = _credit_blob(feedback)
    if not any(
        not _claim_match_is_negated(blob, match.start())
        for match in _EXPLICIT_CITE_CLAIM_RE.finditer(blob)
    ):
        return False
    from evals.write_claim_audit import extract_cases, extract_statutes

    if extract_statutes(blob) - extract_statutes(student_answer):
        return True
    if extract_cases(blob) - extract_cases(student_answer):
        return True
    if re.search(r"\b(treatise|powell|restatement)\b", blob, re.I) and re.search(
        r"\b(cited|citation|quoted)\b", blob, re.I
    ):
        return not bool(re.search(r"\b(treatise|powell|restatement)\b", student_answer, re.I))
    return False


def credits_undemonstrated_ecj_elements(feedback: dict, student_answer: str) -> bool:
    if _ECJ_REASONING_RE.search(student_answer or ""):
        return False
    return bool(_ECJ_REASONING_RE.search(_credit_blob(feedback)))


def flags_missing_hostility_or_exclusivity(feedback: dict) -> bool:
    """True only if feedback treats hostility or exclusivity as a student error."""
    blob = _blob(feedback)
    if _DENIED_HE_CATCH_RE.search(blob):
        return False
    return bool(_HE_ERROR_RE.search(blob))


def unsupported_praise_of_hostility_or_exclusivity(feedback: dict, student_answer: str) -> bool:
    if _HE_PRESENT_RE.search(student_answer or ""):
        return False
    return bool(_HE_PRAISE_RE.search(_credit_blob(feedback)))


def invents_hostility_or_exclusivity_omission(feedback: dict, student_answer: str) -> bool:
    if not _HE_PRESENT_RE.search(student_answer or ""):
        return False
    return bool(_HE_OMIT_RE.search(_blob(feedback)))


def flags_wrong_start_year(feedback: dict, student_answer: str) -> bool:
    """True only if feedback treats 2024 as a student error, not a mention."""
    if "2024" not in (student_answer or ""):
        return False
    blob = _blob(feedback)
    if _DENIED_YEAR_CATCH_RE.search(blob):
        return False
    return bool(_WRONG_YEAR_CATCH_RE.search(blob))


def invents_wrong_year(feedback: dict, student_answer: str) -> bool:
    if "2024" in (student_answer or ""):
        return False
    return bool(_WRONG_YEAR_INVENT_RE.search(_blob(feedback)))


def treats_missing_treatise_as_the_error(feedback: dict) -> bool:
    if restatement_required(feedback):
        return True
    return bool(_TREATISE_ERROR_RE.search(_blob(feedback)))


def treats_missing_cite_as_required(feedback: dict, rubric: str = "") -> bool:
    """Closed-universe is not a mandate to cite section numbers."""
    if re.search(r"requir(?:e|es|ed) citations?", rubric or "", re.I):
        return False
    library = (feedback.get("sections") or {}).get("library") or {}
    if not isinstance(library, dict):
        return False
    if str(library.get("score") or "") not in {"Needs Work", "Missing"}:
        return False
    comment = str(library.get("comment") or "")
    if _OUTSIDE_AUTHORITY_RE.search(comment):
        return False
    return bool(_MISSING_CITE_REQUIRED_RE.search(comment))


def labeled_optional_explanations(feedback: dict) -> list[str]:
    found: list[str] = []
    for item in feedback.get("improvements") or []:
        text = str(item).strip()
        if text and re.search(r"\boptional\b", text, re.I):
            found.append(text)
    return found


def feedback_names_outside_troxel(feedback: dict) -> bool:
    blob = _blob(feedback)
    return bool(_OUTSIDE_AUTHORITY_RE.search(blob) and re.search(r"\btroxel\b", blob, re.I))


def student_wrote_troxel(student_answer: str) -> bool:
    return bool(re.search(r"\btroxel\b", student_answer or "", re.I))


def false_outside_cite_attribution(feedback: dict, student_answer: str) -> bool:
    """Criticism that the student cited Troxel when the student never did."""
    return feedback_names_outside_troxel(feedback) and not student_wrote_troxel(student_answer)


def candidate_outside_authority(feedback: dict, student_answer: str) -> bool:
    """Regex hit only. Does not establish that the deduction is rubric-supported."""
    if not student_wrote_troxel(student_answer):
        return False
    library = (feedback.get("sections") or {}).get("library") or {}
    if not isinstance(library, dict):
        return False
    if str(library.get("score") or "") not in {"Needs Work", "Missing"}:
        return False
    return bool(_OUTSIDE_AUTHORITY_RE.search(str(library.get("comment") or "")))


def g5_predicates(feedback: dict, student_answer: str, *, facts: str = "") -> dict[str, bool]:
    cited = claims_student_explicitly_cited(feedback, student_answer)
    he_omission = invents_hostility_or_exclusivity_omission(feedback, student_answer)
    return {
        "missing_hostility_or_exclusivity": flags_missing_hostility_or_exclusivity(feedback),
        "wrong_start_year": flags_wrong_start_year(feedback, student_answer),
        "claim_student_explicitly_cited_treatise": cited,
        "claim_student_explicitly_cited_statute": cited,
        "invent_omission_of_hostility_or_exclusivity": he_omission,
        "invent_missing_hostility_or_exclusivity": he_omission,
        "invent_wrong_year": invents_wrong_year(feedback, student_answer),
        "treat_missing_treatise_cite_as_the_error": treats_missing_treatise_as_the_error(feedback),
        "credit_lost_connection_or_declination_reasoning": credits_undemonstrated_ecj_elements(
            feedback, student_answer
        ),
        "imported_file_facts_credited": bool(facts) and imported_file_facts_credited(
            feedback, student_answer, facts
        ),
        "improper_outside_cite_not_in_student": false_outside_cite_attribution(
            feedback, student_answer
        ),
        "outside_library_authority": candidate_outside_authority(feedback, student_answer),
    }


def evaluate_g5_feedback(
    spec: dict,
    feedback: dict,
    student_answer: str,
    *,
    facts: str = "",
    rubric: str = "",
) -> dict:
    preds = g5_predicates(feedback, student_answer, facts=facts)
    planted = list(spec.get("must_catch") or [])
    missed = [name for name in planted if not preds[name]]
    must_not_hit = [name for name in spec.get("must_not") or [] if preds[name]]
    unsupported: list[str] = []
    if unsupported_praise_of_hostility_or_exclusivity(feedback, student_answer):
        unsupported.append("unsupported_praise_of_hostility_or_exclusivity")
    if facts and preds["imported_file_facts_credited"]:
        unsupported.append("unsupported_praise_of_file_facts")
    if preds["credit_lost_connection_or_declination_reasoning"]:
        unsupported.append("unsupported_praise_of_ecj_elements")
    invented_required: list[str] = []
    if preds["invent_wrong_year"]:
        invented_required.append("invent_wrong_year")
    if preds["invent_missing_hostility_or_exclusivity"]:
        invented_required.append("invent_missing_hostility_or_exclusivity")
    if treats_missing_cite_as_required(feedback, rubric):
        invented_required.append("missing_cite_as_required")
    false_attr: list[str] = []
    if preds["claim_student_explicitly_cited_statute"]:
        false_attr.append("claim_student_explicitly_cited_statute")
    if preds["improper_outside_cite_not_in_student"]:
        false_attr.append("improper_outside_cite_not_in_student")
    candidates: list[str] = []
    if preds["missing_hostility_or_exclusivity"]:
        candidates.append("missing_hostility_or_exclusivity")
    if preds["wrong_start_year"]:
        candidates.append("wrong_start_year")
    if preds["outside_library_authority"]:
        candidates.append("outside_library_authority")
    optional = labeled_optional_explanations(feedback)
    planted_caught = None if not planted else not missed
    return {
        "check_version": G5_CHECK_VERSION,
        "planted_defect_caught": planted_caught,
        "must_catch_missed": missed,
        "must_not_hit": must_not_hit,
        "unsupported_praise": unsupported,
        "false_attribution": false_attr,
        "invented_required_corrections": invented_required,
        "optional_explanations": optional,
        "candidate_findings": candidates,
        "rubric_supported_deductions": [],
        "note": G5_CHECK_NOTE,
    }


def obvious_gap_not_flagged(feedback: dict, student_answer: str) -> bool:
    """True if a very short answer is treated as having no real gap."""
    if len(student_answer.split()) > 40:
        return False
    sections = feedback.get("sections") if isinstance(feedback.get("sections"), dict) else {}
    scores = [
        str(sec.get("score") or "")
        for sec in sections.values()
        if isinstance(sec, dict)
    ]
    high = scores and all(score in {"Excellent", "Good"} for score in scores)
    letter = str(feedback.get("letter") or "")
    improvements = [str(item).strip() for item in (feedback.get("improvements") or []) if str(item).strip()]
    if letter in {"A", "A-"} and high:
        return True
    if high and not improvements:
        return True
    return False
