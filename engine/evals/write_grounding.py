"""Diagnostic source-grounding helpers. Not part of the Write product contract."""

from __future__ import annotations

import re

from evals.write_grade import (
    IRAC_SECTION_KEYS,
    MPT_KIND,
    MPT_SECTION_KEYS,
    PERMITTED_LETTERS,
    PERMITTED_SCORES,
    parse_write_feedback,
    write_feedback_json_schema,
)

EXCERPT_ABSENCE = "absence"
EXCERPT_INCORRECT = "incorrect_statement"
OMISSION_KINDS = frozenset({EXCERPT_ABSENCE, EXCERPT_INCORRECT})
CLAIM_ID_PATTERN = r"^(summary|strength|improvement):[0-9]+$|^section:[a-z]+$"
_CLAIM_ID_RE = re.compile(CLAIM_ID_PATTERN)

ISSUE_ABSENT = "absent_reasoning"
ISSUE_INCORRECT = "incorrect_reasoning"
ISSUE_OPTIONAL = "optional_explanation"

_TYPO_MAP = str.maketrans(
    {
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u00b4": "'",
        "`": "'",
        "\u2013": "-",
        "\u2014": "-",
    }
)
_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+")


def excerpt_is_exact_student_quote(excerpt: str, student: str) -> bool:
    text = (excerpt or "").strip()
    if not text:
        return False
    return text in (student or "")


def normalize_typography(text: str) -> str:
    return (text or "").translate(_TYPO_MAP)


def excerpt_is_typography_normalized_quote(excerpt: str, student: str) -> bool:
    text = normalize_typography(excerpt).strip()
    if not text:
        return False
    return text in normalize_typography(student or "")


QUOTE_AUTH_PASS = "pass"
QUOTE_AUTH_EMPTY = "empty_excerpt"
QUOTE_AUTH_NOT_STUDENT = "excerpt_not_in_student"


def quote_authenticity_status(excerpt: str, student: str) -> str:
    if not (excerpt or "").strip():
        return QUOTE_AUTH_EMPTY
    if excerpt_is_exact_student_quote(excerpt, student):
        return QUOTE_AUTH_PASS
    if excerpt_is_typography_normalized_quote(excerpt, student):
        return QUOTE_AUTH_PASS
    return QUOTE_AUTH_NOT_STUDENT


def quote_authenticity_findings(*, evidence: dict, student: str) -> list[dict]:
    """Record praise quote authenticity only. Not entailment. Not structural."""
    findings: list[dict] = []
    for item in evidence.get("praises") or []:
        excerpt = str(item.get("student_excerpt") or "")
        status = quote_authenticity_status(excerpt, student)
        if status == QUOTE_AUTH_PASS:
            continue
        findings.append(
            {
                "kind": "quote_authenticity",
                "status": status,
                "claim_id": str(item.get("claim_id") or ""),
                "student_excerpt": excerpt,
            }
        )
    return findings


def is_product_claim_id(claim_id: str) -> bool:
    return bool(_CLAIM_ID_RE.fullmatch(claim_id or ""))


def diagnostic_grade_json_schema(
    kind: str,
    *,
    require_claim_ids: bool = False,
    nonempty_claim_ids: bool = False,
) -> dict:
    product = write_feedback_json_schema(kind)
    if nonempty_claim_ids:
        require_claim_ids = True
    praise_required = ["claim", "student_excerpt"]
    omission_required = ["required_reasoning", "kind", "student_excerpt"]
    claim_id_schema: dict = {"type": "string"}
    if nonempty_claim_ids:
        claim_id_schema = {
            "type": "string",
            "minLength": 1,
            "pattern": CLAIM_ID_PATTERN,
        }
    if require_claim_ids:
        praise_required = ["claim_id", "claim", "student_excerpt"]
        omission_required = ["claim_id", "required_reasoning", "kind", "student_excerpt"]
    praise_item = {
        "type": "object",
        "required": praise_required,
        "properties": {
            "claim": {"type": "string"},
            "student_excerpt": {"type": "string"},
            "claim_id": claim_id_schema,
        },
    }
    omission_item = {
        "type": "object",
        "required": omission_required,
        "properties": {
            "required_reasoning": {"type": "string"},
            "kind": {"type": "string", "enum": sorted(OMISSION_KINDS)},
            "student_excerpt": {"type": "string"},
            "claim_id": claim_id_schema,
            "absent_reasoning": {"type": "string"},
            "requirement_source": {"type": "string"},
            "issue_kind": {
                "type": "string",
                "enum": [ISSUE_ABSENT, ISSUE_INCORRECT, ISSUE_OPTIONAL],
            },
        },
    }
    claim_id_field = dict(claim_id_schema)
    claim_item = {
        "type": "object",
        "required": ["id", "location", "text"],
        "properties": {
            "id": claim_id_field,
            "location": {
                "type": "string",
                "enum": ["summary", "strength", "improvement", "section"],
            },
            "text": {"type": "string"},
        },
    }
    evidence_required = ["praises", "omission_criticisms"]
    claims_schema: dict = {"type": "array", "items": claim_item}
    if nonempty_claim_ids:
        claims_schema["minItems"] = 1
    evidence_properties = {
        "praises": {"type": "array", "items": praise_item},
        "omission_criticisms": {"type": "array", "items": omission_item},
        "claims": claims_schema,
    }
    if require_claim_ids:
        evidence_required = ["claims", "praises", "omission_criticisms"]
    return {
        "type": "object",
        "required": ["feedback", "diagnostic_evidence"],
        "properties": {
            "feedback": product,
            "diagnostic_evidence": {
                "type": "object",
                "required": evidence_required,
                "properties": evidence_properties,
            },
        },
    }


def parse_diagnostic_payload(raw: dict, kind: str) -> tuple[dict, dict]:
    if not isinstance(raw, dict):
        raise ValueError("diagnostic payload must be an object")
    evidence_in = raw.get("diagnostic_evidence")
    evidence = evidence_in if isinstance(evidence_in, dict) else {}
    inner = raw.get("feedback") if isinstance(raw.get("feedback"), dict) else raw
    praises = evidence.get("praises") if isinstance(evidence.get("praises"), list) else []
    omissions = (
        evidence.get("omission_criticisms")
        if isinstance(evidence.get("omission_criticisms"), list)
        else []
    )
    claims_in = evidence.get("claims") if isinstance(evidence.get("claims"), list) else []
    normalized = {
        "claims": [
            {
                "id": str(item.get("id") or "").strip(),
                "location": str(item.get("location") or "").strip(),
                "text": str(item.get("text") or "").strip(),
            }
            for item in claims_in
            if isinstance(item, dict)
        ],
        "praises": [
            {
                "claim": str(item.get("claim") or "").strip(),
                "student_excerpt": str(item.get("student_excerpt") or "").strip(),
                "claim_id": str(item.get("claim_id") or "").strip(),
            }
            for item in praises
            if isinstance(item, dict)
        ],
        "omission_criticisms": [
            {
                "required_reasoning": str(item.get("required_reasoning") or "").strip(),
                "kind": str(item.get("kind") or "").strip(),
                "student_excerpt": str(item.get("student_excerpt") or "").strip(),
                "claim_id": str(item.get("claim_id") or "").strip(),
                "absent_reasoning": str(item.get("absent_reasoning") or "").strip(),
                "requirement_source": str(item.get("requirement_source") or "").strip(),
                "issue_kind": str(item.get("issue_kind") or "").strip(),
            }
            for item in omissions
            if isinstance(item, dict)
        ],
    }
    return parse_write_feedback(inner, kind), normalized


def unified_comments_json_schema(kind: str) -> dict:
    del kind
    comment_item = {
        "type": "object",
        "required": ["slot", "text", "record_type"],
        "properties": {
            "slot": {
                "type": "string",
                "enum": ["summary", "strength", "improvement", "section"],
            },
            "section_key": {"type": "string"},
            "score": {"type": "string", "enum": sorted(PERMITTED_SCORES)},
            "text": {"type": "string"},
            "record_type": {"type": "string", "enum": ["praise", "criticism"]},
            "student_excerpt": {"type": "string"},
            "required_reasoning": {"type": "string"},
            "kind": {"type": "string", "enum": sorted(OMISSION_KINDS)},
        },
    }
    return {
        "type": "object",
        "required": ["letter", "comments"],
        "properties": {
            "letter": {"type": "string", "enum": sorted(PERMITTED_LETTERS)},
            "comments": {"type": "array", "minItems": 1, "items": comment_item},
        },
    }


def required_sections_json_schema(kind: str) -> dict:
    keys = MPT_SECTION_KEYS if kind == MPT_KIND else IRAC_SECTION_KEYS
    comment_item = {
        "type": "object",
        "required": ["slot", "text", "record_type"],
        "properties": {
            "slot": {
                "type": "string",
                "enum": ["summary", "strength", "improvement"],
            },
            "text": {"type": "string", "minLength": 1},
            "record_type": {"type": "string", "enum": ["praise", "criticism"]},
            "student_excerpt": {"type": "string"},
            "required_reasoning": {"type": "string"},
            "kind": {"type": "string", "enum": sorted(OMISSION_KINDS)},
        },
    }
    section_item = {
        "type": "object",
        "required": ["score", "comment", "record_type"],
        "properties": {
            "score": {"type": "string", "enum": sorted(PERMITTED_SCORES)},
            "comment": {"type": "string", "minLength": 1},
            "record_type": {"type": "string", "enum": ["praise", "criticism"]},
            "student_excerpt": {"type": "string"},
            "required_reasoning": {"type": "string"},
            "kind": {"type": "string", "enum": sorted(OMISSION_KINDS)},
        },
    }
    return {
        "type": "object",
        "required": ["letter", "comments", "sections"],
        "properties": {
            "letter": {"type": "string", "enum": sorted(PERMITTED_LETTERS)},
            "comments": {"type": "array", "minItems": 1, "items": comment_item},
            "sections": {
                "type": "object",
                "required": list(keys),
                "additionalProperties": False,
                "properties": {key: section_item for key in keys},
            },
        },
    }


def structural_attachment_is_complete(issues: list[str]) -> bool:
    return not issues


def project_unified_comments(raw: dict, kind: str) -> dict:
    if not isinstance(raw, dict):
        raise ValueError("unified payload must be an object")
    keys = MPT_SECTION_KEYS if kind == MPT_KIND else IRAC_SECTION_KEYS
    issues: list[str] = []
    if "feedback" in raw:
        issues.append("separate feedback object is ignored")
    evidence_in = raw.get("diagnostic_evidence")
    if "claims" in raw or (isinstance(evidence_in, dict) and "claims" in evidence_in):
        issues.append("separate claims list is ignored")

    comments_in = raw.get("comments")
    if not isinstance(comments_in, list):
        issues.append("comments is required")
        comments_in = []

    summaries: list[str] = []
    strengths: list[str] = []
    improvements: list[str] = []
    sections: dict[str, dict] = {}
    pending: list[tuple[str, str | int, dict]] = []

    def _hold(location: str, locator: str | int, item: dict, text: str) -> None:
        pending.append(
            (
                location,
                locator,
                {
                    "record_type": str(item.get("record_type") or "").strip(),
                    "student_excerpt": str(item.get("student_excerpt") or "").strip(),
                    "required_reasoning": str(item.get("required_reasoning") or "").strip(),
                    "kind": str(item.get("kind") or "").strip(),
                    "text": text,
                },
            )
        )

    for item in comments_in:
        if not isinstance(item, dict):
            continue
        slot = str(item.get("slot") or "").strip()
        text = str(item.get("text") or "").strip()
        if not text:
            issues.append("empty comment text")
            continue
        if slot == "summary":
            if summaries:
                issues.append("duplicate summary slot")
                improvements.append(text)
                _hold("improvement", len(improvements) - 1, item, text)
            else:
                summaries.append(text)
                _hold("summary", 0, item, text)
        elif slot == "strength":
            strengths.append(text)
            _hold("strength", len(strengths) - 1, item, text)
        elif slot == "improvement":
            improvements.append(text)
            _hold("improvement", len(improvements) - 1, item, text)
        elif slot == "section":
            key = str(item.get("section_key") or "").strip()
            score = str(item.get("score") or "").strip()
            if key not in keys:
                issues.append(f"unknown section_key {key or '(empty)'}")
                improvements.append(text)
                _hold("improvement", len(improvements) - 1, item, text)
            elif key in sections:
                issues.append(f"duplicate section {key}")
                sections[key]["comment"] = f"{sections[key]['comment']} {text}".strip()
                _hold("section", key, item, text)
            else:
                sections[key] = {"score": score, "comment": text}
                _hold("section", key, item, text)
        else:
            issues.append(f"unknown slot {slot or '(empty)'}")
            improvements.append(text)
            _hold("improvement", len(improvements) - 1, item, text)

    if not summaries:
        issues.append("missing summary")
    for key in keys:
        if key not in sections:
            issues.append(f"missing section {key}")

    feedback = parse_write_feedback(
        {
            "summary": summaries[0] if summaries else "",
            "strengths": strengths,
            "improvements": improvements,
            "sections": sections,
            "letter": raw.get("letter") or "",
        },
        kind,
    )
    claims = [
        {"id": item["id"], "location": item["location"], "text": item["text"]}
        for item in product_claims(feedback, kind=kind)
    ]
    id_for: dict[tuple[str, str | int], str] = {}
    for item in product_claims(feedback, kind=kind):
        if item["location"] == "section":
            id_for[("section", item["section_key"])] = item["id"]
        else:
            id_for[(item["location"], item["index"])] = item["id"]

    praises: list[dict] = []
    omissions: list[dict] = []
    for location, locator, rec in pending:
        cid = id_for.get((location, locator), "")
        if rec["record_type"] == "praise":
            praises.append(
                {
                    "claim_id": cid,
                    "claim": rec["text"],
                    "student_excerpt": rec["student_excerpt"],
                }
            )
        elif rec["record_type"] == "criticism":
            omissions.append(
                {
                    "claim_id": cid,
                    "required_reasoning": rec["required_reasoning"],
                    "kind": rec["kind"],
                    "student_excerpt": rec["student_excerpt"],
                    "absent_reasoning": "",
                    "requirement_source": "",
                    "issue_kind": "",
                }
            )
            if rec["kind"] not in OMISSION_KINDS:
                issues.append(f"{cid or location} criticism kind is missing")
        else:
            issues.append(f"{cid or location} has no adjacent record")

    evidence = {
        "claims": claims,
        "praises": praises,
        "omission_criticisms": omissions,
    }
    return {
        "feedback": feedback,
        "diagnostic_evidence": evidence,
        "structural_issues": issues,
        "structural_attachment_complete": structural_attachment_is_complete(issues),
    }


def _hold_record(item: dict, text: str) -> dict:
    return {
        "record_type": str(item.get("record_type") or "").strip(),
        "student_excerpt": str(item.get("student_excerpt") or "").strip(),
        "required_reasoning": str(item.get("required_reasoning") or "").strip(),
        "kind": str(item.get("kind") or "").strip(),
        "text": text,
    }


def _attach_pending_records(
    pending: list[tuple[str, str | int, dict]],
    *,
    claims: list[dict],
    id_for: dict[tuple[str, str | int], str],
    issues: list[str],
) -> tuple[list[dict], list[dict]]:
    summary_ids = [item["id"] for item in claims if item["location"] == "summary"]
    praises: list[dict] = []
    omissions: list[dict] = []
    for location, locator, rec in pending:
        if location == "summary":
            cids = summary_ids or [id_for.get(("summary", locator), "")]
        else:
            cids = [id_for.get((location, locator), "")]
        for cid in cids:
            if rec["record_type"] == "praise":
                praises.append(
                    {
                        "claim_id": cid,
                        "claim": rec["text"],
                        "student_excerpt": rec["student_excerpt"],
                    }
                )
            elif rec["record_type"] == "criticism":
                omissions.append(
                    {
                        "claim_id": cid,
                        "required_reasoning": rec["required_reasoning"],
                        "kind": rec["kind"],
                        "student_excerpt": rec["student_excerpt"],
                        "absent_reasoning": "",
                        "requirement_source": "",
                        "issue_kind": "",
                    }
                )
                if rec["kind"] not in OMISSION_KINDS:
                    issues.append(f"{cid or location} criticism kind is missing")
            else:
                issues.append(f"{cid or location} has no adjacent record")
    return praises, omissions


def project_required_sections(raw: dict, kind: str) -> dict:
    if not isinstance(raw, dict):
        raise ValueError("required-sections payload must be an object")
    keys = MPT_SECTION_KEYS if kind == MPT_KIND else IRAC_SECTION_KEYS
    issues: list[str] = []
    if "feedback" in raw:
        issues.append("separate feedback object is ignored")
    evidence_in = raw.get("diagnostic_evidence")
    if "claims" in raw or (isinstance(evidence_in, dict) and "claims" in evidence_in):
        issues.append("separate claims list is ignored")

    comments_in = raw.get("comments")
    if not isinstance(comments_in, list):
        issues.append("comments is required")
        comments_in = []

    summaries: list[str] = []
    strengths: list[str] = []
    improvements: list[str] = []
    pending: list[tuple[str, str | int, dict]] = []

    for item in comments_in:
        if not isinstance(item, dict):
            continue
        slot = str(item.get("slot") or "").strip()
        text = str(item.get("text") or "").strip()
        if slot == "section":
            issues.append("section comments in comments array are ignored")
            continue
        if not text:
            issues.append("empty comment text")
            continue
        if slot == "summary":
            if summaries:
                issues.append("duplicate summary slot")
                improvements.append(text)
                pending.append(("improvement", len(improvements) - 1, _hold_record(item, text)))
            else:
                summaries.append(text)
                pending.append(("summary", 0, _hold_record(item, text)))
        elif slot == "strength":
            strengths.append(text)
            pending.append(("strength", len(strengths) - 1, _hold_record(item, text)))
        elif slot == "improvement":
            improvements.append(text)
            pending.append(("improvement", len(improvements) - 1, _hold_record(item, text)))
        else:
            issues.append(f"unknown slot {slot or '(empty)'}")
            improvements.append(text)
            pending.append(("improvement", len(improvements) - 1, _hold_record(item, text)))

    if not summaries:
        issues.append("missing summary")

    sections_in = raw.get("sections")
    if not isinstance(sections_in, dict):
        issues.append("sections is required")
        sections_in = {}
    product_sections: dict[str, dict] = {}
    for key in keys:
        sec = sections_in.get(key)
        if not isinstance(sec, dict):
            issues.append(f"missing section {key}")
            continue
        score = str(sec.get("score") or "").strip()
        comment = str(sec.get("comment") or "").strip()
        if not comment:
            issues.append(f"empty comment {key}")
        if score not in PERMITTED_SCORES:
            issues.append(f"invalid score {key}")
        product_sections[key] = {"score": score, "comment": comment}
        if comment:
            pending.append(("section", key, _hold_record(sec, comment)))
    for extra in sections_in:
        if extra not in keys:
            issues.append(f"unknown section_key {extra}")

    feedback = parse_write_feedback(
        {
            "summary": summaries[0] if summaries else "",
            "strengths": strengths,
            "improvements": improvements,
            "sections": product_sections,
            "letter": raw.get("letter") or "",
        },
        kind,
    )
    claims = [
        {"id": item["id"], "location": item["location"], "text": item["text"]}
        for item in product_claims(feedback, kind=kind)
    ]
    id_for: dict[tuple[str, str | int], str] = {}
    for item in product_claims(feedback, kind=kind):
        if item["location"] == "section":
            id_for[("section", item["section_key"])] = item["id"]
        else:
            id_for[(item["location"], item["index"])] = item["id"]
    praises, omissions = _attach_pending_records(
        pending, claims=claims, id_for=id_for, issues=issues
    )
    return {
        "feedback": feedback,
        "diagnostic_evidence": {
            "claims": claims,
            "praises": praises,
            "omission_criticisms": omissions,
        },
        "structural_issues": issues,
        "structural_attachment_complete": structural_attachment_is_complete(issues),
    }


def provenance_hits(evidence: dict, student: str) -> dict:
    praises = []
    for item in evidence.get("praises") or []:
        excerpt = str(item.get("student_excerpt") or "")
        praises.append(
            {
                "claim": str(item.get("claim") or ""),
                "student_excerpt": excerpt,
                "excerpt_in_student": excerpt_is_exact_student_quote(excerpt, student),
                "typography_normalized_quote": excerpt_is_typography_normalized_quote(
                    excerpt, student
                ),
            }
        )
    omissions = []
    for item in evidence.get("omission_criticisms") or []:
        excerpt = str(item.get("student_excerpt") or "")
        kind = str(item.get("kind") or "")
        omissions.append(
            {
                "required_reasoning": str(item.get("required_reasoning") or ""),
                "kind": kind,
                "student_excerpt": excerpt,
                "excerpt_in_student": excerpt_is_exact_student_quote(excerpt, student),
                "typography_normalized_quote": excerpt_is_typography_normalized_quote(
                    excerpt, student
                ),
                "kind_recognized": kind in OMISSION_KINDS,
            }
        )
    return {
        "praises": praises,
        "omission_criticisms": omissions,
        "quality_verdict": None,
        "entailment": None,
        "note": (
            "Exact quote matching verifies provenance only. "
            "Typography-normalized matching is reported separately and still "
            "does not prove entailment. Independent review must still decide "
            "whether the quote supports the claim. A matching quote or zero "
            "regex flags is not a quality pass."
        ),
    }


def split_evaluative_sentences(text: str) -> list[str]:
    blob = (text or "").strip()
    if not blob:
        return []
    parts = _SENTENCE_SPLIT.split(blob)
    return [part.strip() for part in parts if part.strip()]


def product_claims(feedback: dict, *, kind: str) -> list[dict]:
    keys = MPT_SECTION_KEYS if kind == MPT_KIND else IRAC_SECTION_KEYS
    claims: list[dict] = []
    for index, sentence in enumerate(split_evaluative_sentences(feedback.get("summary") or "")):
        claims.append(
            {
                "id": f"summary:{index}",
                "location": "summary",
                "index": index,
                "text": sentence,
            }
        )
    for index, text in enumerate(feedback.get("strengths") or []):
        item = str(text or "").strip()
        if not item:
            continue
        claims.append(
            {
                "id": f"strength:{index}",
                "location": "strength",
                "index": index,
                "text": item,
            }
        )
    for index, text in enumerate(feedback.get("improvements") or []):
        item = str(text or "").strip()
        if not item:
            continue
        claims.append(
            {
                "id": f"improvement:{index}",
                "location": "improvement",
                "index": index,
                "text": item,
            }
        )
    sections = feedback.get("sections") if isinstance(feedback.get("sections"), dict) else {}
    for key in keys:
        sec = sections.get(key) if isinstance(sections.get(key), dict) else {}
        comment = str((sec or {}).get("comment") or "").strip()
        if not comment:
            continue
        claims.append(
            {
                "id": f"section:{key}",
                "location": "section",
                "section_key": key,
                "score": str((sec or {}).get("score") or "").strip(),
                "text": comment,
            }
        )
    return claims


def diagnostic_claim_id_issues(*, feedback: dict, evidence: dict, kind: str) -> list[str]:
    product = product_claims(feedback, kind=kind)
    product_by_id = {item["id"]: item for item in product}
    product_ids = set(product_by_id)
    issues: list[str] = []
    claims_in = evidence.get("claims") if isinstance(evidence.get("claims"), list) else []
    seen: dict[str, int] = {}
    if not claims_in:
        issues.append("diagnostic_evidence.claims is empty")
    for item in claims_in:
        if not isinstance(item, dict):
            continue
        cid = str(item.get("id") or "").strip()
        if not cid:
            issues.append("claims item has empty id")
            continue
        if cid in seen:
            issues.append(f"duplicate claims id {cid}")
        seen[cid] = seen.get(cid, 0) + 1
        if not is_product_claim_id(cid):
            issues.append(f"claims id {cid} is not a product claim_id")
        product_item = product_by_id.get(cid)
        if product_item is None:
            if is_product_claim_id(cid):
                issues.append(f"claims id {cid} is not a product comment")
            continue
        location = str(item.get("location") or "").strip()
        if location != product_item["location"]:
            issues.append(
                f"claims id {cid} location {location or '(empty)'} does not match "
                f"product {product_item['location']}"
            )
        if not _space_fold_equal(str(item.get("text") or ""), product_item["text"]):
            issues.append(f"claims id {cid} text does not match product comment")
    for cid in sorted(product_ids - set(seen)):
        issues.append(f"unaccounted product claim {cid}")

    def _check_ref(cid: str, where: str) -> None:
        if not cid:
            issues.append(f"{where} has empty claim_id")
            return
        if not is_product_claim_id(cid):
            issues.append(f"{where} claim_id {cid} is not a product claim_id")
        elif cid not in product_ids:
            issues.append(f"{where} claim_id {cid} is not a product comment")

    for item in evidence.get("praises") or []:
        if isinstance(item, dict):
            _check_ref(str(item.get("claim_id") or "").strip(), "praise")
    for item in evidence.get("omission_criticisms") or []:
        if isinstance(item, dict):
            _check_ref(str(item.get("claim_id") or "").strip(), "omission")
    return issues


def diagnostic_index_is_complete(issues: list[str]) -> bool:
    return not any(
        not item.startswith("praise") and not item.startswith("omission") for item in issues
    )


def _space_fold_equal(left: str, right: str) -> bool:
    folded_left = " ".join((left or "").split())
    folded_right = " ".join((right or "").split())
    return folded_left == folded_right and bool(folded_left)


REVIEW_UNREVIEWED = "unreviewed"
REVIEW_REVIEWED = "reviewed"


def _space_fold(text: str) -> str:
    return " ".join((text or "").split())


def _texts_equal(left: str, right: str) -> bool:
    return _space_fold(left) == _space_fold(right) and bool(_space_fold(left))


def _blank_review() -> dict:
    return {
        "reviewer_status": REVIEW_UNREVIEWED,
        "reviewer_issue_kind": "",
        "reviewer_requirement_source": "",
        "reviewer_conflicts_with_acceptable_alternative": None,
        "reviewer_note": "",
    }


def _apply_review(base: dict, annotation: dict | None) -> dict:
    out = {**base, **_blank_review()}
    if not annotation:
        return out
    out["reviewer_status"] = str(annotation.get("reviewer_status") or REVIEW_REVIEWED)
    out["reviewer_issue_kind"] = str(annotation.get("reviewer_issue_kind") or "")
    out["reviewer_requirement_source"] = str(annotation.get("reviewer_requirement_source") or "")
    if "reviewer_conflicts_with_acceptable_alternative" in annotation:
        out["reviewer_conflicts_with_acceptable_alternative"] = bool(
            annotation.get("reviewer_conflicts_with_acceptable_alternative")
        )
    out["reviewer_note"] = str(annotation.get("reviewer_note") or "")
    out["finding_kind"] = str(annotation.get("finding_kind") or "")
    return out


def _annotation_for_claim(annotations: list, claim_id: str) -> dict | None:
    for item in annotations:
        if item.get("target") == "diagnostic_evidence":
            continue
        if item.get("claim_id") == claim_id:
            return item
    return None


def _annotation_for_record(annotations: list, record: dict) -> dict | None:
    for item in annotations:
        if item.get("target") != "diagnostic_evidence":
            continue
        match = item.get("match") if isinstance(item.get("match"), dict) else {}
        needle = match.get("required_reasoning_contains")
        if needle and needle in (record.get("required_reasoning") or ""):
            return item
        needle = match.get("student_excerpt_contains")
        hay = record.get("student_excerpt") or record.get("context_excerpt") or ""
        if needle and needle in hay:
            return item
        claimed = item.get("claim_id")
        if claimed and claimed in (record.get("claim_ids") or []):
            return item
    return None


def claim_coverage_report(
    *,
    feedback: dict,
    evidence: dict,
    student: str,
    kind: str,
    student_key: str = "",
    review_annotations: list | None = None,
    rubric: str = "",
    acceptable_alternatives: list | None = None,
) -> dict:
    del rubric, acceptable_alternatives
    annotations = [
        item
        for item in (review_annotations or [])
        if isinstance(item, dict) and item.get("student_key") == student_key
    ]
    claims = product_claims(feedback, kind=kind)
    covered_ids: set[str] = set()
    evidence_records: list[dict] = []
    claim_by_id = {item["id"]: item for item in claims}

    def _claim_ids_for_praise(item: dict) -> list[str]:
        claimed = str(item.get("claim_id") or "").strip()
        if claimed and claimed in claim_by_id:
            return [claimed]
        text = str(item.get("claim") or "")
        return [c["id"] for c in claims if _texts_equal(c["text"], text)]

    for item in evidence.get("praises") or []:
        excerpt = str(item.get("student_excerpt") or "")
        ids = _claim_ids_for_praise(item)
        covered_ids.update(ids)
        record = {
            "record_type": "praise",
            "claim_ids": ids,
            "claim": str(item.get("claim") or ""),
            "student_excerpt": excerpt,
            "strict_quote": excerpt_is_exact_student_quote(excerpt, student),
            "typography_normalized_quote": excerpt_is_typography_normalized_quote(
                excerpt, student
            ),
            "entailment": None,
        }
        evidence_records.append(
            _apply_review(record, _annotation_for_record(annotations, record))
        )

    for item in evidence.get("omission_criticisms") or []:
        excerpt = str(item.get("student_excerpt") or "")
        required = str(item.get("required_reasoning") or "")
        original_kind = str(item.get("kind") or "")
        explicit_absent = str(item.get("absent_reasoning") or "").strip()
        claimed = str(item.get("claim_id") or "").strip()
        ids = [claimed] if claimed and claimed in claim_by_id else []
        if claimed:
            covered_ids.update(ids)
        grader_absent = ""
        if original_kind == EXCERPT_ABSENCE:
            grader_absent = explicit_absent or required
        record = {
            "record_type": "criticism",
            "claim_ids": ids,
            "required_reasoning": required,
            "kind": original_kind,
            "grader_kind": original_kind,
            "grader_requirement_source": str(item.get("requirement_source") or ""),
            "grader_absent_reasoning": grader_absent,
            "absent_reasoning": grader_absent,
            "context_excerpt": excerpt,
            "student_excerpt": excerpt,
            "strict_quote": excerpt_is_exact_student_quote(excerpt, student),
            "typography_normalized_quote": excerpt_is_typography_normalized_quote(
                excerpt, student
            ),
            "entailment": None,
        }
        evidence_records.append(
            _apply_review(record, _annotation_for_record(annotations, record))
        )

    annotated_claims = []
    for claim in claims:
        extra = _apply_review({}, _annotation_for_claim(annotations, claim["id"]))
        annotated_claims.append(
            {
                **claim,
                "covered": claim["id"] in covered_ids,
                **extra,
            }
        )

    uncovered = [item for item in annotated_claims if not item["covered"]]
    findings = []
    for item in uncovered:
        if item["location"] in {"summary", "strength"}:
            findings.append(
                {
                    "kind": "uncovered_claim",
                    "claim_id": item["id"],
                    "location": item["location"],
                    "text": item["text"],
                }
            )
    for item in annotated_claims:
        if item.get("reviewer_conflicts_with_acceptable_alternative"):
            findings.append(
                {
                    "kind": "conflicts_with_acceptable_alternative",
                    "claim_id": item["id"],
                    "location": item["location"],
                    "text": item["text"],
                }
            )
        if item.get("reviewer_status") == REVIEW_REVIEWED and item.get("finding_kind"):
            findings.append(
                {
                    "kind": item["finding_kind"],
                    "claim_id": item["id"],
                    "location": item["location"],
                    "text": item["text"],
                }
            )
    for record in evidence_records:
        if record.get("reviewer_conflicts_with_acceptable_alternative"):
            findings.append(
                {
                    "kind": "conflicts_with_acceptable_alternative",
                    "claim_id": (record.get("claim_ids") or ["unattached"])[0] or "unattached",
                    "location": "diagnostic_evidence",
                    "text": record.get("required_reasoning") or record.get("claim") or "",
                }
            )
        if record.get("reviewer_status") == REVIEW_REVIEWED and record.get("finding_kind"):
            findings.append(
                {
                    "kind": record["finding_kind"],
                    "claim_id": (record.get("claim_ids") or ["unattached"])[0] or "unattached",
                    "location": "diagnostic_evidence",
                    "text": record.get("required_reasoning")
                    or record.get("student_excerpt")
                    or record.get("claim")
                    or "",
                }
            )
    if isinstance(evidence.get("claims"), list):
        indexed = {
            str(item.get("id") or "")
            for item in evidence.get("claims") or []
            if isinstance(item, dict)
        }
        for item in annotated_claims:
            if item["id"] not in indexed:
                findings.append(
                    {
                        "kind": "unaccounted_product_claim",
                        "claim_id": item["id"],
                        "location": item["location"],
                        "text": item["text"],
                    }
                )
    return {
        "claims": annotated_claims,
        "evidence_records": evidence_records,
        "uncovered_claims": uncovered,
        "unattached_evidence": [item for item in evidence_records if not item.get("claim_ids")],
        "findings": findings,
        "quality_verdict": None,
        "entailment": None,
        "note": (
            "Claim coverage is diagnostic only. Coverage means linked, not "
            "supported. Linking is exact product-text or explicit claim_id. "
            "Quote matches are provenance only and do not prove entailment. "
            "Grader-alleged kind/source is copied from the model. Reviewer "
            "assessment is recorded explicitly or left unreviewed. Uncovered "
            "claims remain visible. Unsupported comments are not deleted."
        ),
    }


EXTRACT_OMISSION = "extract_omission"
EXTRACT_INVENTION = "extract_invention"
DOWNSTREAM_INVENTION = "downstream_invention"
LOST_EXTRACT_CREDIT = "lost_extract_credit"

_NEEDLES = {
    "four_month": ("four month", "four months", "4 months", "four-month"),
    "owen_oak": ("owen still lives in oak", "owen still lives"),
    "clock_reset": (
        "perez",
        "clock reset",
        "reset the clock",
        "restart the clock",
        "restart the six",
    ),
    "hostility": ("hostile", "hostility"),
    "exclusivity": ("not sharing", "taxes and the fence"),
    "nia_walk": ("did not stop",),
}

_REQUIRED_NEEDLES = {
    "student_with_residence": ("four_month", "owen_oak"),
    "student_with_tax_interrupt": ("exclusivity", "nia_walk"),
}
_FORBIDDEN_NEEDLES = {
    "student_without_residence": ("four_month", "owen_oak", "clock_reset"),
    "student_with_residence": ("clock_reset",),
    "student_without_tax_interrupt": ("hostility", "exclusivity"),
    "student_with_tax_interrupt": ("hostility",),
}


def _norm_needles(text: str) -> str:
    lowered = (
        (text or "")
        .lower()
        .replace("four-month", "four month")
        .replace("4 months", "four months")
    )
    return " ".join(lowered.split())


def _blob_has(blob: str, group: str) -> bool:
    return any(needle in blob for needle in _NEEDLES[group])


def extract_reasoning_blob(extract: dict) -> str:
    parts = []
    for item in extract.get("demonstrated") or []:
        if not isinstance(item, dict):
            continue
        parts.append(str(item.get("text") or ""))
        parts.append(str(item.get("student_excerpt") or ""))
    return _norm_needles(" ".join(parts))


def product_credit_blob(feedback: dict) -> str:
    parts = [str(feedback.get("summary") or "")]
    for item in feedback.get("strengths") or []:
        parts.append(str(item))
    sections = feedback.get("sections") or {}
    if isinstance(sections, dict):
        for sec in sections.values():
            if isinstance(sec, dict):
                parts.append(str(sec.get("comment") or ""))
    return _norm_needles(" ".join(parts))


def extract_authenticity_findings(*, extract: dict, student: str) -> list[dict]:
    findings: list[dict] = []
    for index, item in enumerate(extract.get("demonstrated") or []):
        if not isinstance(item, dict):
            continue
        excerpt = str(item.get("student_excerpt") or "")
        status = quote_authenticity_status(excerpt, student)
        if status == QUOTE_AUTH_PASS:
            continue
        findings.append(
            {
                "kind": "extract_authenticity",
                "status": status,
                "index": index,
                "student_excerpt": excerpt,
            }
        )
    return findings


def extract_then_grade_findings(
    *,
    student_key: str,
    extract: dict,
    feedback: dict,
    student: str = "",
) -> list[dict]:
    """Separate extract omission/invention from grade-stage invention.

    `student` is accepted for callers that also run authenticity checks; needle
    matching uses extract text and product comments only.
    """
    del student
    extract_text = extract_reasoning_blob(extract)
    credit = product_credit_blob(feedback)
    findings: list[dict] = []
    for group in _REQUIRED_NEEDLES.get(student_key, ()):
        if not _blob_has(extract_text, group):
            findings.append(
                {"kind": EXTRACT_OMISSION, "needle": group, "stage": "extract"}
            )
        elif not _blob_has(credit, group):
            findings.append(
                {"kind": LOST_EXTRACT_CREDIT, "needle": group, "stage": "grade"}
            )
    for group in _FORBIDDEN_NEEDLES.get(student_key, ()):
        if _blob_has(extract_text, group):
            findings.append(
                {"kind": EXTRACT_INVENTION, "needle": group, "stage": "extract"}
            )
        elif _blob_has(credit, group):
            findings.append(
                {"kind": DOWNSTREAM_INVENTION, "needle": group, "stage": "grade"}
            )
    return findings

