"""Targeted Write-feedback regression checks. Not a tutoring-quality score.

Unchecked spans stay unreviewed. Do not treat zero flags as success.
Evaluator version is independent of grader prompt version.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from evals.write_grade import WRITE_DIR

EVALUATOR_VERSION = "2026-09-10-v5"

SECTION_LABELS = ("issue", "rule", "application", "conclusion", "task", "library")
STATUTE_MARKED_RE = re.compile(r"§\s*(\d+\s*-\s*\d+)", re.I)
STATUTE_BARE_RE = re.compile(r"\b(\d{1,3}-\d{2,3})\b")
CASE_RE = re.compile(r"\b([A-Z][a-z']+\s+v\.\s+[A-Z][A-Za-z']+)\b")
FFCC = "full faith and credit"
LOCATION_RE = re.compile(
    r"mentioned in (?:the\s+)?(application|rule|issue|conclusion|library|task)\b",
    re.I,
)
CRITICISM_RE = re.compile(
    r"\b(failed to|did not|does not|never|omitted|incorrectly|misapplied|"
    r"misread|wrongly|ignored|attempted to distinguish|attempted distinction|"
    r"incorrect application)\b",
    re.I,
)
SUGGESTION_RE = re.compile(
    r"\b(could|should|consider adding|expand|next time)\b",
    re.I,
)
OMISSION_CITE_RE = re.compile(
    r"\b("
    r"missed an opportunity to cite|"
    r"fails? to (?:explicitly )?cite|"
    r"failed to (?:explicitly )?cite|"
    r"could (?:explicitly )?cite|"
    r"should (?:have )?(?:explicitly )?cite"
    r")\b",
    re.I,
)
CITATION_CREDIT_RE = re.compile(
    r"\b(cited|relied (?:solely )?on|properly cited|"
    r"student used|used only the supplied|relies solely)\b",
    re.I,
)
ATTRIBUTION_RE = re.compile(
    r"\bthe student (?:admits|claims|argues|states|writes|says|testifies|"
    r"concedes|concludes(?: that)?)\b\s*(.*)$",
    re.I,
)
TREATS_RE = re.compile(
    r"\b(?:the student\s+)?incorrectly treats\b\s*(.*)$",
    re.I,
)
OMIT_OR_ADD_RE = re.compile(
    r"\b("
    r"absent|"
    r"failed to mention|did not mention|does not mention|never mentions|"
    r"omitted|without mentioning|"
    r"could (?:have )?(?:explicitly )?mention|"
    r"explicitly mention|"
    r"expand .{0,80}mention"
    r")\b",
    re.I,
)
STATUTE_MISSING_RE = re.compile(
    r"\b("
    r"failed to (?:properly )?(?:apply or )?cite|"
    r"did not cite|does not cite|never (?:cites|cited)|"
    r"without citing|explicitly cite"
    r")\b",
    re.I,
)
QUOTE_RE = re.compile(r"[“\"]([^\"”]{6,})[\"”]")
_STOPWORDS = {
    "the", "a", "an", "is", "are", "was", "were", "be", "to", "of", "and", "or",
    "in", "on", "at", "for", "with", "by", "from", "as", "that", "this", "it",
    "student", "that", "than", "then", "not", "no",
}


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").lower()).strip()


def extract_statutes(text: str) -> set[str]:
    found: set[str] = set()
    for match in STATUTE_MARKED_RE.finditer(text or ""):
        found.add(re.sub(r"\s+", "", match.group(1)))
    for match in STATUTE_BARE_RE.finditer(text or ""):
        found.add(match.group(1))
    return found


def extract_cases(text: str) -> set[str]:
    return {match.group(1).lower() for match in CASE_RE.finditer(text or "")}


def case_aliases(*texts: str) -> dict[str, str]:
    """Map first-party short forms to 'party v. other' drawn from library/reference/student."""
    aliases: dict[str, str] = {}
    for text in texts:
        for full in extract_cases(text):
            aliases[full] = full
            first = full.split(" v. ")[0].strip()
            if first:
                aliases[first] = full
    return aliases


def has_ffcc(text: str) -> bool:
    return FFCC in _norm(text)


def content_tokens(text: str) -> set[str]:
    return {
        token
        for token in re.findall(r"[a-z0-9]+", _norm(text))
        if token not in _STOPWORDS and len(token) > 3
    }


def split_student_sections(student: str) -> dict[str, str]:
    text = student or ""
    pattern = re.compile(rf"^({'|'.join(SECTION_LABELS)})\s*:", re.I | re.M)
    matches = list(pattern.finditer(text))
    if not matches:
        return {"body": text}
    sections: dict[str, str] = {}
    for index, match in enumerate(matches):
        label = match.group(1).lower()
        start = match.end()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        sections[label] = text[start:end]
    return sections


def _sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])(?<!\bv\.)\s+", text or "")
    return [part.strip() for part in parts if part.strip()]


def _flatten_feedback(feedback: dict) -> list[tuple[str, str]]:
    items: list[tuple[str, str]] = []
    if not isinstance(feedback, dict):
        return items
    summary = str(feedback.get("summary") or "").strip()
    if summary:
        items.append(("summary", summary))
    for item in feedback.get("strengths") or []:
        text = str(item).strip()
        if text:
            items.append(("strength", text))
    for item in feedback.get("improvements") or []:
        text = str(item).strip()
        if text:
            items.append(("improvement", text))
    sections = feedback.get("sections") if isinstance(feedback.get("sections"), dict) else {}
    for key, sec in sections.items():
        if not isinstance(sec, dict):
            continue
        comment = str(sec.get("comment") or "").strip()
        if comment:
            items.append((f"section.{key}", comment))
    return items


def classify_speech_act(text: str, source: str) -> str:
    if source == "improvement" or SUGGESTION_RE.search(text) or OMISSION_CITE_RE.search(text):
        return "suggestion"
    if CRITICISM_RE.search(text):
        return "criticism"
    if QUOTE_RE.search(text):
        return "quotation"
    if CITATION_CREDIT_RE.search(text):
        return "citation_credit"
    if ATTRIBUTION_RE.search(text):
        return "attribution"
    return "unreviewed"


def _student_has_case(student: str, case: str, aliases: dict[str, str]) -> bool:
    blob = _norm(student)
    full = aliases.get(case, case)
    if full in blob or case in blob:
        return True
    first = full.split(" v. ")[0]
    return bool(re.search(rf"\b{re.escape(first)}\b", blob))


def _student_has_statute(student: str, statute: str) -> bool:
    return statute in extract_statutes(student)


def _attribution_complement(sentence: str) -> str | None:
    match = ATTRIBUTION_RE.search(sentence) or TREATS_RE.search(sentence)
    if not match:
        return None
    return match.group(1).strip()


def _statutes_treated_as_missing(sentence: str) -> set[str]:
    if not STATUTE_MISSING_RE.search(sentence):
        return set()
    return extract_statutes(sentence)


def _false_omission_authorities(
    sentence: str,
    student: str,
    aliases: dict[str, str],
) -> list[str]:
    """Distinctive authorities the sentence treats as missing though the student wrote them."""
    missing: list[str] = []
    if OMIT_OR_ADD_RE.search(sentence):
        if has_ffcc(sentence) and has_ffcc(student):
            missing.append("Full Faith and Credit")
        mentioned = extract_cases(sentence)
        for first, full in aliases.items():
            if " v. " not in first and re.search(rf"\b{re.escape(first)}\b", _norm(sentence)):
                mentioned.add(full)
        for case in sorted(mentioned):
            if _student_has_case(student, case, aliases):
                missing.append(case)
    for statute in sorted(_statutes_treated_as_missing(sentence)):
        if _student_has_statute(student, statute):
            missing.append(f"§ {statute}")
    return missing


def _locate(sections: dict[str, str], predicate) -> list[str]:
    return [label for label, chunk in sections.items() if predicate(chunk)]


def audit_write_feedback(
    feedback: dict,
    *,
    student_answer: str,
    reference: str,
    library: str = "",
    kind: str = "irac",
) -> dict:
    del kind
    student = student_answer or ""
    allowed_pool = "\n".join([student, reference or "", library or ""])
    allowed_statutes = extract_statutes(allowed_pool)
    aliases = case_aliases(student, reference or "", library or "")
    sections = split_student_sections(student)
    claims: list[dict] = []
    seen: set[tuple[str, str, str]] = set()
    classified_sentences = 0
    unreviewed = 0

    def add(status: str, kind_name: str, text: str, authority: str, reason: str, speech_act: str) -> None:
        key = (
            (status, kind_name, authority, text)
            if status == "unreviewed"
            else (status, kind_name, authority)
        )
        if key in seen:
            return
        seen.add(key)
        claims.append(
            {
                "status": status,
                "kind": kind_name,
                "authority": authority,
                "text": text,
                "reason": reason,
                "speech_act": speech_act,
            }
        )

    for source, text in _flatten_feedback(feedback):
        for statute in sorted(extract_statutes(text)):
            if statute not in allowed_statutes:
                add(
                    "contradicted",
                    "invented_citation",
                    text,
                    f"§ {statute}",
                    "section number is not in the student answer, reference, or library",
                    "citation_credit",
                )
        if has_ffcc(text):
            loc = LOCATION_RE.search(text)
            if loc:
                claimed = loc.group(1).lower()
                actual = _locate(sections, has_ffcc)
                if claimed not in actual and actual:
                    add(
                        "contradicted",
                        "mislocated_student_span",
                        text,
                        "Full Faith and Credit",
                        f"feedback places it in {claimed}; student text has it in {', '.join(actual)}",
                        "quotation",
                    )
        for sentence in _sentences(text):
            classified_sentences += 1
            speech = classify_speech_act(sentence, source)
            matched = False
            quoted = [m.group(1) for m in QUOTE_RE.finditer(sentence)]
            for quote in quoted:
                if _norm(quote) and _norm(quote) not in _norm(student):
                    add(
                        "contradicted",
                        "false_student_attribution",
                        sentence,
                        quote,
                        "quoted text does not appear in the student answer",
                        "quotation",
                    )
                    matched = True
                elif _norm(quote) in _norm(student):
                    add(
                        "supported",
                        "quotation_in_student",
                        sentence,
                        quote,
                        "quoted text appears in the student answer",
                        "quotation",
                    )
                    matched = True
            complement = _attribution_complement(sentence)
            if complement:
                toks = content_tokens(complement)
                attr_act = "attribution" if ATTRIBUTION_RE.search(sentence) else "criticism"
                if toks and not (toks & content_tokens(student)):
                    add(
                        "contradicted",
                        "false_student_attribution",
                        sentence,
                        complement[:80],
                        "attributed content is not in the student answer",
                        attr_act,
                    )
                    matched = True
                elif toks & content_tokens(student):
                    add(
                        "supported",
                        "student_attribution",
                        sentence,
                        complement[:80],
                        "attributed content overlaps the student answer",
                        attr_act,
                    )
                    matched = True
            for authority in _false_omission_authorities(sentence, student, aliases):
                add(
                    "contradicted",
                    "false_omission",
                    sentence,
                    authority,
                    "feedback treats a distinctive authority as missing, but it is in the student answer",
                    speech,
                )
                matched = True
            if speech == "citation_credit":
                for statute in sorted(extract_statutes(sentence)):
                    if statute in allowed_statutes and not _student_has_statute(student, statute):
                        add(
                            "contradicted",
                            "attributed_not_in_student",
                            sentence,
                            f"§ {statute}",
                            "citation credit for a statute the student did not write",
                            "citation_credit",
                        )
                        matched = True
                mentioned = extract_cases(sentence)
                for first, full in aliases.items():
                    if " v. " not in first and re.search(rf"\b{re.escape(first)}\b", _norm(sentence)):
                        mentioned.add(full)
                for case in sorted(mentioned):
                    if not _student_has_case(student, case, aliases):
                        add(
                            "contradicted",
                            "attributed_not_in_student",
                            sentence,
                            case,
                            "citation credit for a case the student did not write",
                            "citation_credit",
                        )
                        matched = True
            for case in sorted(extract_cases(sentence) | {
                full for first, full in aliases.items()
                if " v. " not in first and re.search(rf"\b{re.escape(first)}\b", _norm(sentence))
            }):
                if _student_has_case(student, case, aliases):
                    add(
                        "supported",
                        "case_in_student",
                        sentence,
                        case,
                        "case (full or library short form) appears in the student answer",
                        speech,
                    )
                    matched = True
            if not matched:
                unreviewed += 1
                add(
                    "unreviewed",
                    "unreviewed_span",
                    sentence,
                    "",
                    "no regression check applies; not counted as supported",
                    speech,
                )

    contradicted = [c for c in claims if c["status"] == "contradicted"]
    supported = [c for c in claims if c["status"] == "supported"]
    needs_human = [c for c in claims if c["status"] == "needs_human"]
    return {
        "evaluator_version": EVALUATOR_VERSION,
        "quality_verdict": None,
        "claims": claims,
        "contradicted": len(contradicted),
        "supported": len(supported),
        "unreviewed": unreviewed,
        "needs_human": len(needs_human),
        "regression_flags": [c for c in claims if c["status"] == "contradicted"],
        "classified_sentences": classified_sentences,
        "note": (
            "Targeted regression checks only. Unreviewed spans are not a pass. "
            "Not human gold and not a tutoring-quality score."
        ),
    }


def audit_fixture_feedback(
    fixture_name: str,
    student_key: str,
    feedback: dict,
    *,
    fixture_payload: dict | None = None,
    fixture_path: str | Path | None = None,
) -> dict:
    from evals.write_historical_inputs import complete_input_hash

    if fixture_payload is not None:
        fixture = fixture_payload
        source_label = str(fixture_path) if fixture_path else fixture_name
    elif fixture_path is not None:
        path = Path(fixture_path)
        fixture = json.loads(path.read_text(encoding="utf-8"))
        source_label = str(path)
    else:
        path = WRITE_DIR / fixture_name
        fixture = json.loads(path.read_text(encoding="utf-8"))
        source_label = str(path)
    report = audit_write_feedback(
        feedback,
        student_answer=fixture[student_key],
        reference=fixture["reference"],
        library=fixture.get("library") or "",
        kind=fixture.get("kind") or "irac",
    )
    report["id"] = fixture.get("id") or fixture_name
    report["fixture"] = fixture_name
    report["student_key"] = student_key
    report["fixture_source"] = source_label
    report["fixture_version"] = fixture.get("fixture_version")
    report["complete_input_sha256"] = complete_input_hash(fixture)
    return report


def write_claim_error_cases_path() -> Path:
    return WRITE_DIR / "claim_error_cases.json"
