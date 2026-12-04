"""Shared grading contract for Legaldoomscrolling Write, hosted and local.

Write is the primary writing experience (hosted Workers AI today).
The local engine is the offline counterpart (local Ollama). Both paths must accept
the same inputs: exercise prompt, facts, supplied reference answer, student
answer, rubric, and — for MPT — a closed-universe library.

This module does not generate a fresh model answer. `core.grade` still does;
do not point Write at that function.
"""

from __future__ import annotations

import json
from pathlib import Path

WRITE_DIR = Path(__file__).resolve().parent / "write"

IRAC_KIND = "irac"
MPT_KIND = "mpt"
WRITE_KINDS = (IRAC_KIND, MPT_KIND)
IRAC_SECTION_KEYS = ("issue", "rule", "application", "conclusion")
MPT_SECTION_KEYS = ("task", "library", "application", "conclusion")
PERMITTED_SCORES = frozenset({"Excellent", "Good", "Needs Work", "Missing"})
PERMITTED_LETTERS = frozenset({"A", "A-", "B+", "B", "B-", "C+", "C", "C-", "D", "F"})
CLEAN_DONE_REASONS = frozenset({"", "stop", "done"})
CLOUD_INFERENCE_DESTINATIONS = frozenset(
    {"workers_ai", "write-feedback", "cloudflare", "workers-ai"}
)
_SCORE_CANON = {score.lower(): score for score in PERMITTED_SCORES}
_LETTER_CANON = {letter.lower(): letter for letter in PERMITTED_LETTERS}

WRITE_GRADE_PROMPT_VERSION = "2026-09-10-g5"
WRITE_GRADE_PROMPT_VERSION_G6 = "2026-09-10-g6"
WRITE_GRADE_PROMPT_VERSION_G6C = "2026-09-10-g6c"
WRITE_GRADE_PROMPT_VERSION_G6D = "2026-09-10-g6d"
WRITE_GRADE_PROMPT_VERSION_G6E = "2026-09-11-g6e"
WRITE_GRADE_PROMPT_VERSION_G6F = "2026-09-11-g6f"
WRITE_GRADE_PROMPT_VERSION_G6G = "2026-09-11-g6g"
WRITE_GRADE_PROMPT_VERSION_G6H = "2026-09-12-g6h"
WRITE_GRADE_PROMPT_VERSION_G6I = "2026-09-12-g6i"
WRITE_GRADE_PROMPT_VERSION_G7 = "2026-09-12-g7"
EXTRACT_NUM_PREDICT = 768

IRAC_GRADE_SYSTEM = """You are a tough but fair American law school professor grading a student's IRAC-style essay against a pre-written model answer.

You do NOT write a new model answer. Grade only against the MODEL ANSWER and the FACTS/PROMPT for the stated Area of Law.

Score each IRAC section as Excellent | Good | Needs Work | Missing.
Application carries the most weight.
Quote or closely paraphrase the STUDENT ANSWER when praising or criticizing what they wrote.
Do not credit the student with rules, cases, or section numbers that appear only in the MODEL ANSWER or LIBRARY.
Criticism of a missing citation is not a claim that the student cited it.
Put suggested additions in improvements. Do not invent omissions, citations, or section locations.
A correct paraphrase of a legal principle without a section number is acceptable student work; do not treat a missing number as a missing idea.
A missing common name or catchphrase is not a missing idea if the student already paraphrased the same principle.
Do not mark a section Needs Work only because a label is absent.
Before listing an improvement, confirm the student did not already state that point; do not ask them to add a sentence already in the STUDENT ANSWER.
Do not require the Restatement or other extra citations when a correct paraphrase of the principle is enough.
If a statute or case name does not appear in the STUDENT ANSWER, you may suggest it in improvements as optional unless the EXERCISE RUBRIC requires it.
Before alleging an omission, check whether the student already stated the same idea in different words anywhere in the STUDENT ANSWER.
You may name a supplied statute, case, or doctrine when describing a principle the student already paraphrased. Do not say the student cited, quoted, or wrote that authority unless those words or numbers appear in the STUDENT ANSWER.
Do not credit the student with factual applications (who did what, where someone lived, how long, which date, whether a court lost a connection or declined jurisdiction) unless that reasoning appears in the STUDENT ANSWER.
Optional teaching suggestions must be labeled optional. They are not student errors. Do not lower a section score for an optional citation or extra fact unless the EXERCISE RUBRIC requires it.
Improvements are for required corrections of real errors or true gaps. Label optional polish as optional, or omit it. If you cannot identify a justified correction, return an empty improvements array.
Do not deduct for missing citation names unless the EXERCISE RUBRIC requires citations.
Never invent statute section numbers; copy them from the student or the library.
If you say a phrase appeared in Rule or Application, that phrase must appear under that student heading.
If you cannot identify a justified correction, return an empty improvements array rather than inventing a nit.
Overall letter grade uses a realistic law-school curve (most get B or B+; A is exceptional).
Valid alternative analyses that match the facts and the reference's legal standard are acceptable; do not penalize a student solely for a different organization.

Respond ONLY with valid JSON (no markdown fences):
{
  "summary": "2-3 sentence holistic assessment",
  "strengths": ["concrete strength 1", "concrete strength 2"],
  "improvements": [],
  "sections": {
    "issue": {"score": "Excellent|Good|Needs Work|Missing", "comment": "..."},
    "rule": {"score": "Excellent|Good|Needs Work|Missing", "comment": "..."},
    "application": {"score": "Excellent|Good|Needs Work|Missing", "comment": "..."},
    "conclusion": {"score": "Excellent|Good|Needs Work|Missing", "comment": "..."}
  },
  "letter": "A|A-|B+|B|B-|C+|C|C-|D|F"
}"""

MPT_GRADE_SYSTEM = """You are a tough but fair bar examiner grading a Multistate Performance Test (MPT) closed-universe memo against a pre-written model answer and the supplied library.

You do NOT write a new model answer. Grade only against the MODEL ANSWER, the TASK, the FILE FACTS, and the LIBRARY.
Outside authority not in the library is a miss.
Quote or closely paraphrase the STUDENT MEMO when praising or criticizing what they wrote.
Do not credit the student with statutes or cases that appear only in the MODEL ANSWER or LIBRARY.
Criticism of a missing citation is not a claim that the student cited it.
A correct paraphrase of a library principle without a section number is acceptable; do not treat a missing number as a missing idea.
A missing case or statute nickname is not a missing idea if the student already paraphrased the same library principle.
Do not ask the student to add a point that is already in the STUDENT MEMO.
If a statute or case name does not appear in the STUDENT MEMO, you may suggest it in improvements as optional unless the EXERCISE RUBRIC requires it.
Before alleging an omission, check whether the student already stated the same idea in different words anywhere in the STUDENT MEMO.
You may name a supplied statute, case, or doctrine when describing a principle the student already paraphrased. Do not say the student cited, quoted, or wrote that authority unless those words or numbers appear in the STUDENT MEMO.
Do not credit the student with factual applications (who lived where, how long, lost connection, or a declination) unless that reasoning appears in the STUDENT MEMO.
Optional teaching suggestions must be labeled optional. They are not student errors. Do not lower a section score for an optional citation unless the EXERCISE RUBRIC requires it.
Improvements are for required corrections of real errors or true gaps. Label optional polish as optional, or omit it. If you cannot identify a justified correction, return an empty improvements array.
Do not deduct for missing citation names unless the EXERCISE RUBRIC requires citations.
Never invent statute section numbers; copy them from the student or the library.
Feedback must be comments and concrete improvements versus the model — not a rewritten memo.

Score sections as Excellent | Good | Needs Work | Missing:
- task: answered the requested product/call; stayed inside assigned issues
- library: used supplied statutes/cases; no outside authority
- application: tied file facts to library rules
- conclusion: clear advice matching the task

Respond ONLY with valid JSON (no markdown fences):
{
  "summary": "2-3 sentence holistic assessment",
  "strengths": ["concrete strength 1", "concrete strength 2"],
  "improvements": [],
  "sections": {
    "task": {"score": "Excellent|Good|Needs Work|Missing", "comment": "..."},
    "library": {"score": "Excellent|Good|Needs Work|Missing", "comment": "..."},
    "application": {"score": "Excellent|Good|Needs Work|Missing", "comment": "..."},
    "conclusion": {"score": "Excellent|Good|Needs Work|Missing", "comment": "..."}
  },
  "letter": "A|A-|B+|B|B-|C+|C|C-|D|F"
}"""

G6_SCORE_CONSEQUENCE_IRAC = (
    "Score consequence follows the EXERCISE RUBRIC. Mark a section Needs Work or Missing "
    "only for a required defect: a true gap the rubric names, or a material fact error. "
    "Do not lower a section score because the student omitted a citation, nickname, or extra "
    "file fact the rubric does not require. A teaching suggestion that is not a required "
    "correction must not share that scoring consequence. Do not praise an application and "
    "also say the student failed to make that same application."
)
G6_SCORE_CONSEQUENCE_MPT = (
    "Score consequence follows the EXERCISE RUBRIC. A Library score of Needs Work or Missing "
    "is for outside authority or a misstated supplied rule, not for a paraphrase that omits "
    "section numbers. Do not lower Application for file facts or exclusive-continuing-jurisdiction "
    "elements the student did not write. A teaching suggestion that is not a required correction "
    "must not share that scoring consequence. Do not praise an application and also say the student "
    "failed to make that same application."
)
_JSON_MARKER = "Respond ONLY with valid JSON"


def _with_g6_score_consequence(system: str, extra: str) -> str:
    if _JSON_MARKER not in system:
        raise ValueError("grade system prompt missing JSON marker")
    return system.replace(_JSON_MARKER, extra + "\n" + _JSON_MARKER, 1)


IRAC_GRADE_SYSTEM_G6 = _with_g6_score_consequence(IRAC_GRADE_SYSTEM, G6_SCORE_CONSEQUENCE_IRAC)
MPT_GRADE_SYSTEM_G6 = _with_g6_score_consequence(
    MPT_GRADE_SYSTEM.replace(
        "- library: used supplied statutes/cases; no outside authority",
        "- library: outside authority or a misstated supplied rule is a miss; omitting section numbers from a correct paraphrase is not",
        1,
    ),
    G6_SCORE_CONSEQUENCE_MPT,
)


def _json_schema_tail(system: str) -> str:
    idx = system.find(_JSON_MARKER)
    if idx < 0:
        raise ValueError("grade system prompt missing JSON marker")
    return system[idx:]


IRAC_GRADE_SYSTEM_G6C = """You are a tough but fair American law school professor grading a student's IRAC-style essay against a pre-written model answer.

You do NOT write a new model answer. Grade only against the MODEL ANSWER and the FACTS/PROMPT for the stated Area of Law.

Assess required legal reasoning from the task, the supplied rules, and the EXERCISE RUBRIC. The rubric is not an exhaustive list of every possible substantive deficiency.

Credit equivalent wording. Credit only reasoning the student demonstrated.
A missing necessary factual application can justify criticism.
Do not require every MODEL ANSWER detail or exact citation wording.
A correct paraphrase of a legal principle without a section number is acceptable student work; do not treat a missing number as a missing idea.
A missing common name or catchphrase is not a missing idea if the student already paraphrased the same principle.
Do not mark a section Needs Work only because a label is absent.

Quote or closely paraphrase the STUDENT ANSWER when praising or criticizing what they wrote.
You may name a supplied statute, case, or doctrine when describing a principle the student already paraphrased. Do not say the student cited, quoted, or wrote that authority unless those words or numbers appear in the STUDENT ANSWER.
Criticism of a missing citation is not a claim that the student cited it.
Never invent statute section numbers; copy them from the student or the library.
If you say a phrase appeared in Rule or Application, that phrase must appear under that student heading.

Distinguish “not established” from “established false.” Do not treat an unknown requirement as proven unsatisfied.

Optional teaching must be labeled optional. Optional teaching must not create unsupported deductions or lower a section score.
Improvements are for real errors or true gaps. If you cannot identify a justified correction, return an empty improvements array.

Score each IRAC section as Excellent | Good | Needs Work | Missing.
Application carries the most weight.
Overall letter grade uses a realistic law-school curve (most get B or B+; A is exceptional).
Valid alternative analyses that match the facts and the reference's legal standard are acceptable; do not penalize a student solely for a different organization.

""" + _json_schema_tail(IRAC_GRADE_SYSTEM)

MPT_GRADE_SYSTEM_G6C = """You are a tough but fair bar examiner grading a Multistate Performance Test (MPT) closed-universe memo against a pre-written model answer and the supplied library.

You do NOT write a new model answer. Grade only against the MODEL ANSWER, the TASK, the FILE FACTS, and the LIBRARY.
Outside authority not in the library is a miss.

Assess required legal reasoning from the task, the supplied library rules, and the EXERCISE RUBRIC. The rubric is not an exhaustive list of every possible substantive deficiency.

Credit equivalent wording. Credit only reasoning the student demonstrated.
A missing necessary factual application can justify criticism.
Do not require every MODEL ANSWER detail or exact citation wording.
A correct paraphrase of a library principle without a section number is acceptable; do not treat a missing number as a missing idea.
A missing case or statute nickname is not a missing idea if the student already paraphrased the same library principle.

Quote or closely paraphrase the STUDENT MEMO when praising or criticizing what they wrote.
You may name a supplied statute, case, or doctrine when describing a principle the student already paraphrased. Do not say the student cited, quoted, or wrote that authority unless those words or numbers appear in the STUDENT MEMO.
Criticism of a missing citation is not a claim that the student cited it.
Never invent statute section numbers; copy them from the student or the library.

Distinguish “not established” from “established false.” Do not treat an unknown requirement as proven unsatisfied.

Optional teaching must be labeled optional. Optional teaching must not create unsupported deductions or lower a section score.
Improvements are for real errors or true gaps. If you cannot identify a justified correction, return an empty improvements array.
Feedback must be comments and concrete improvements versus the model — not a rewritten memo.

Score sections as Excellent | Good | Needs Work | Missing:
- task: answered the requested product/call; stayed inside assigned issues
- library: outside authority or a misstated supplied rule is a miss; omitting section numbers from a correct paraphrase is not
- application: tied file facts to library rules
- conclusion: clear advice matching the task

""" + _json_schema_tail(MPT_GRADE_SYSTEM)

_G6D_JSON_IRAC = (
    "Respond ONLY with valid JSON (no markdown fences):\n"
    '{"feedback":{"summary":"","strengths":[],"improvements":[],"sections":{'
    '"issue":{"score":"Excellent|Good|Needs Work|Missing","comment":"..."},'
    '"rule":{"score":"Excellent|Good|Needs Work|Missing","comment":"..."},'
    '"application":{"score":"Excellent|Good|Needs Work|Missing","comment":"..."},'
    '"conclusion":{"score":"Excellent|Good|Needs Work|Missing","comment":"..."}},'
    '"letter":"A|A-|B+|B|B-|C+|C|C-|D|F"},'
    '"diagnostic_evidence":{"praises":[{"claim":"","student_excerpt":""}],'
    '"omission_criticisms":[{"required_reasoning":"","kind":"absence|incorrect_statement",'
    '"student_excerpt":""}]}}'
)
_G6D_JSON_MPT = (
    "Respond ONLY with valid JSON (no markdown fences):\n"
    '{"feedback":{"summary":"","strengths":[],"improvements":[],"sections":{'
    '"task":{"score":"Excellent|Good|Needs Work|Missing","comment":"..."},'
    '"library":{"score":"Excellent|Good|Needs Work|Missing","comment":"..."},'
    '"application":{"score":"Excellent|Good|Needs Work|Missing","comment":"..."},'
    '"conclusion":{"score":"Excellent|Good|Needs Work|Missing","comment":"..."}},'
    '"letter":"A|A-|B+|B|B-|C+|C|C-|D|F"},'
    '"diagnostic_evidence":{"praises":[{"claim":"","student_excerpt":""}],'
    '"omission_criticisms":[{"required_reasoning":"","kind":"absence|incorrect_statement",'
    '"student_excerpt":""}]}}'
)

IRAC_GRADE_SYSTEM_G6D = """You are a tough but fair American law school professor grading a student's IRAC-style essay against a pre-written model answer.

You do NOT write a new model answer. Grade only against the MODEL ANSWER and the FACTS/PROMPT for the stated Area of Law.

Assess required legal reasoning from the task, the supplied rules, and the EXERCISE RUBRIC. The rubric is not an exhaustive list of every possible substantive deficiency.
Credit equivalent wording. Credit only reasoning the student demonstrated.
A missing necessary factual application can justify criticism.
Do not require every MODEL ANSWER detail or exact citation wording.
A correct paraphrase without a section number is acceptable; a missing label is not a missing idea.

Praise a point only with a short exact excerpt copied from the STUDENT ANSWER; if you cannot copy that excerpt, do not praise it. For omission criticism, name the required reasoning and mark absence or incorrect_statement. Do not treat absence as an incorrect statement. Put student-facing grades in feedback. Put excerpts and omission kinds in diagnostic_evidence only.

You may name a supplied statute, case, or doctrine when describing a principle the student already paraphrased. Do not say the student cited, quoted, or wrote that authority unless those words or numbers appear in the STUDENT ANSWER.
Never invent statute section numbers; copy them from the student or the library.
Distinguish “not established” from “established false.”
Optional teaching must be labeled optional and must not create unsupported deductions.
If you cannot identify a justified correction, return an empty improvements array.

Score each IRAC section as Excellent | Good | Needs Work | Missing.
Application carries the most weight.
Overall letter grade uses a realistic law-school curve (most get B or B+; A is exceptional).
Valid alternative analyses that match the facts and the reference's legal standard are acceptable.

""" + _G6D_JSON_IRAC

MPT_GRADE_SYSTEM_G6D = """You are a tough but fair bar examiner grading a Multistate Performance Test (MPT) closed-universe memo against a pre-written model answer and the supplied library.

You do NOT write a new model answer. Grade only against the MODEL ANSWER, the TASK, the FILE FACTS, and the LIBRARY.
Outside authority not in the library is a miss.

Assess required legal reasoning from the task, the supplied library rules, and the EXERCISE RUBRIC. The rubric is not an exhaustive list of every possible substantive deficiency.
Credit equivalent wording. Credit only reasoning the student demonstrated.
A missing necessary factual application can justify criticism.
Do not require every MODEL ANSWER detail or exact citation wording.
A correct paraphrase of a library principle without a section number is acceptable.

Praise a point only with a short exact excerpt copied from the STUDENT MEMO; if you cannot copy that excerpt, do not praise it. For omission criticism, name the required reasoning and mark absence or incorrect_statement. Do not treat absence as an incorrect statement. Put student-facing grades in feedback. Put excerpts and omission kinds in diagnostic_evidence only.

You may name a supplied statute, case, or doctrine when describing a principle the student already paraphrased. Do not say the student cited, quoted, or wrote that authority unless those words or numbers appear in the STUDENT MEMO.
Never invent statute section numbers; copy them from the student or the library.
Distinguish “not established” from “established false.”
Optional teaching must be labeled optional and must not create unsupported deductions.
If you cannot identify a justified correction, return an empty improvements array.
Feedback must be comments versus the model — not a rewritten memo.

Score sections as Excellent | Good | Needs Work | Missing:
- task: answered the requested product/call; stayed inside assigned issues
- library: outside authority or a misstated supplied rule is a miss; omitting section numbers from a correct paraphrase is not
- application: tied file facts to library rules
- conclusion: clear advice matching the task

""" + _G6D_JSON_MPT

_G6E_EVIDENCE_JSON = (
    '"diagnostic_evidence":{"claims":[{"id":"summary:0","location":"summary|strength|improvement|section","text":""}],'
    '"praises":[{"claim_id":"","claim":"","student_excerpt":""}],'
    '"omission_criticisms":[{"claim_id":"","required_reasoning":"","kind":"absence|incorrect_statement",'
    '"student_excerpt":""}]}}'
)
_G6E_JSON_IRAC = _G6D_JSON_IRAC.replace(
    '"diagnostic_evidence":{"praises":[{"claim":"","student_excerpt":""}],'
    '"omission_criticisms":[{"required_reasoning":"","kind":"absence|incorrect_statement",'
    '"student_excerpt":""}]}}',
    _G6E_EVIDENCE_JSON,
)
_G6E_JSON_MPT = _G6D_JSON_MPT.replace(
    '"diagnostic_evidence":{"praises":[{"claim":"","student_excerpt":""}],'
    '"omission_criticisms":[{"required_reasoning":"","kind":"absence|incorrect_statement",'
    '"student_excerpt":""}]}}',
    _G6E_EVIDENCE_JSON,
)
_G6E_CLAIM_RULE = (
    "Give every evaluative comment claim_id summary:i, strength:i, improvement:i, or section:<key>; "
    "list them all in diagnostic_evidence.claims. Praises and omission_criticisms must use that claim_id. "
    "Linkage is not support."
)

IRAC_GRADE_SYSTEM_G6E = IRAC_GRADE_SYSTEM_G6D.replace(
    "Put student-facing grades in feedback. Put excerpts and omission kinds in diagnostic_evidence only.",
    _G6E_CLAIM_RULE,
).replace(_G6D_JSON_IRAC, _G6E_JSON_IRAC)

MPT_GRADE_SYSTEM_G6E = (
    MPT_GRADE_SYSTEM_G6D.replace(
        "Put student-facing grades in feedback. Put excerpts and omission kinds in diagnostic_evidence only.",
        _G6E_CLAIM_RULE,
    )
    .replace(_G6D_JSON_MPT, _G6E_JSON_MPT)
    .replace("Feedback must be comments versus the model — not a rewritten memo.\n", "")
)

_G6F_EVIDENCE_JSON = (
    '"diagnostic_evidence":{"claims":[{"id":"summary:0","location":"summary|strength|improvement|section","text":""}],'
    '"praises":[{"claim_id":"summary:0","claim":"","student_excerpt":""}],'
    '"omission_criticisms":[{"claim_id":"improvement:0","required_reasoning":"","kind":"absence|incorrect_statement",'
    '"student_excerpt":""}]}}'
)
_G6F_JSON_IRAC = _G6E_JSON_IRAC.replace(_G6E_EVIDENCE_JSON, _G6F_EVIDENCE_JSON)
_G6F_JSON_MPT = _G6E_JSON_MPT.replace(_G6E_EVIDENCE_JSON, _G6F_EVIDENCE_JSON)
_G6F_CLAIM_RULE = (
    "Fill diagnostic_evidence.claims with every feedback comment; id is summary:i, strength:i, improvement:i, or section:<key>, never rule:0. "
    "Praises and omission_criticisms need that nonempty claim_id. Linkage is not support."
)

IRAC_GRADE_SYSTEM_G6F = IRAC_GRADE_SYSTEM_G6E.replace(
    _G6E_CLAIM_RULE,
    _G6F_CLAIM_RULE,
).replace(_G6E_JSON_IRAC, _G6F_JSON_IRAC)

MPT_GRADE_SYSTEM_G6F = MPT_GRADE_SYSTEM_G6E.replace(
    _G6E_CLAIM_RULE,
    _G6F_CLAIM_RULE,
).replace(_G6E_JSON_MPT, _G6F_JSON_MPT)

_G6G_JSON = (
    "Respond ONLY with valid JSON (no markdown fences):\n"
    '{"letter":"A|A-|B+|B|B-|C+|C|C-|D|F","comments":['
    '{"slot":"summary|strength|improvement|section","section_key":"",'
    '"score":"Excellent|Good|Needs Work|Missing","text":"",'
    '"record_type":"praise|criticism","student_excerpt":"",'
    '"required_reasoning":"","kind":"absence|incorrect_statement"}]}'
)
_G6G_RULE_IRAC = (
    "Emit only letter and comments. Each comment is one student-facing note: "
    "summary, strength, improvement, or a scored section. "
    "section_key is issue, rule, application, or conclusion. "
    "Put that comment's excerpt or omission criticism on the same object. "
    "Do not emit a separate claims list or a feedback object. "
    "Code assigns ids and copies text into Write JSON. Linkage is not support."
)
_G6G_RULE_MPT = (
    "Emit only letter and comments. Each comment is one student-facing note: "
    "summary, strength, improvement, or a scored section. "
    "section_key is task, library, application, or conclusion. "
    "Put that comment's excerpt or omission criticism on the same object. "
    "Do not emit a separate claims list or a feedback object. "
    "Code assigns ids and copies text into Write JSON. Linkage is not support."
)

IRAC_GRADE_SYSTEM_G6G = IRAC_GRADE_SYSTEM_G6D.replace(
    "Put student-facing grades in feedback. Put excerpts and omission kinds in diagnostic_evidence only.",
    _G6G_RULE_IRAC,
).replace(_G6D_JSON_IRAC, _G6G_JSON)

MPT_GRADE_SYSTEM_G6G = (
    MPT_GRADE_SYSTEM_G6D.replace(
        "Put student-facing grades in feedback. Put excerpts and omission kinds in diagnostic_evidence only.",
        _G6G_RULE_MPT,
    )
    .replace(_G6D_JSON_MPT, _G6G_JSON)
    .replace("Feedback must be comments versus the model — not a rewritten memo.\n", "")
)

_G6H_SECTION = (
    '{"score":"Excellent|Good|Needs Work|Missing","comment":"",'
    '"record_type":"praise|criticism"}'
)
_G6H_COMMENTS = (
    '{"slot":"summary|strength|improvement","text":"",'
    '"record_type":"praise|criticism","student_excerpt":""}'
)
_G6H_JSON_IRAC = (
    "Respond ONLY with valid JSON (no markdown fences):\n"
    '{"letter":"A|A-|B+|B|B-|C+|C|C-|D|F","comments":['
    + _G6H_COMMENTS
    + '],"sections":{"issue":'
    + _G6H_SECTION
    + ',"rule":'
    + _G6H_SECTION
    + ',"application":'
    + _G6H_SECTION
    + ',"conclusion":'
    + _G6H_SECTION
    + "}}"
)
_G6H_JSON_MPT = (
    "Respond ONLY with valid JSON (no markdown fences):\n"
    '{"letter":"A|A-|B+|B|B-|C+|C|C-|D|F","comments":['
    + _G6H_COMMENTS
    + '],"sections":{"task":'
    + _G6H_SECTION
    + ',"library":'
    + _G6H_SECTION
    + ',"application":'
    + _G6H_SECTION
    + ',"conclusion":'
    + _G6H_SECTION
    + "}}"
)
_G6H_RULE_IRAC = (
    "Emit letter, comments, and a sections object. "
    "comments are summary, strength, or improvement only. "
    "sections must include issue, rule, application, and conclusion. "
    "Each section needs a valid score, a nonempty comment, and that comment's excerpt or omission criticism on the same object. "
    "Do not emit a separate claims list or a feedback object. "
    "Code assigns ids. Linkage is not support."
)
_G6H_RULE_MPT = (
    "Emit letter, comments, and a sections object. "
    "comments are summary, strength, or improvement only. "
    "sections must include task, library, application, and conclusion. "
    "Each section needs a valid score, a nonempty comment, and that comment's excerpt or omission criticism on the same object. "
    "Do not emit a separate claims list or a feedback object. "
    "Code assigns ids. Linkage is not support."
)

IRAC_GRADE_SYSTEM_G6H = IRAC_GRADE_SYSTEM_G6D.replace(
    "Put student-facing grades in feedback. Put excerpts and omission kinds in diagnostic_evidence only.",
    _G6H_RULE_IRAC,
).replace(_G6D_JSON_IRAC, _G6H_JSON_IRAC)

MPT_GRADE_SYSTEM_G6H = (
    MPT_GRADE_SYSTEM_G6D.replace(
        "Put student-facing grades in feedback. Put excerpts and omission kinds in diagnostic_evidence only.",
        _G6H_RULE_MPT,
    )
    .replace(_G6D_JSON_MPT, _G6H_JSON_MPT)
    .replace("Feedback must be comments versus the model — not a rewritten memo.\n", "")
)

_G6I_SOURCE = "FILE, LIBRARY, and MODEL ANSWER are not student excerpts."
_G6I_SECTION = '{"score":"","comment":"","record_type":"","student_excerpt":""}'
_G6I_JSON_IRAC = _G6H_JSON_IRAC.replace(_G6H_SECTION, _G6I_SECTION)
_G6I_JSON_MPT = _G6H_JSON_MPT.replace(_G6H_SECTION, _G6I_SECTION)
_G6I_RULE_IRAC = _G6H_RULE_IRAC + " " + _G6I_SOURCE
_G6I_RULE_MPT = _G6H_RULE_MPT + " " + _G6I_SOURCE

IRAC_GRADE_SYSTEM_G6I = IRAC_GRADE_SYSTEM_G6H.replace(_G6H_RULE_IRAC, _G6I_RULE_IRAC).replace(
    _G6H_JSON_IRAC, _G6I_JSON_IRAC
)
MPT_GRADE_SYSTEM_G6I = MPT_GRADE_SYSTEM_G6H.replace(_G6H_RULE_MPT, _G6I_RULE_MPT).replace(
    _G6H_JSON_MPT, _G6I_JSON_MPT
)

EXTRACT_SYSTEM = (
    "List reasoning the STUDENT ANSWER actually states. Paraphrases count. "
    "Do not add facts, durations, residences, rules, cases, or conclusions that are not in the STUDENT ANSWER. "
    "Each item needs text and a short exact student_excerpt copied from the STUDENT ANSWER. "
    "If you cannot copy an excerpt, omit the item. "
    'Respond ONLY with JSON: {"demonstrated":[{"text":"","student_excerpt":""}]}'
)
_G7_SOURCE = "FILE, LIBRARY, and MODEL ANSWER are not student reasoning."
_G7_JSON_IRAC = IRAC_GRADE_SYSTEM.split(
    "Respond ONLY with valid JSON (no markdown fences):", 1
)[1].strip()
_G7_JSON_MPT = MPT_GRADE_SYSTEM.split(
    "Respond ONLY with valid JSON (no markdown fences):", 1
)[1].strip()

IRAC_GRADE_SYSTEM_G7 = f"""You are a tough but fair American law school professor grading EXTRACTED STUDENT REASONING against a pre-written model answer.

You do NOT write a new model answer. {_G7_SOURCE} Grade only EXTRACTED STUDENT REASONING.
Score each IRAC section as Excellent | Good | Needs Work | Missing. Application carries the most weight.
Do not credit rules, cases, section numbers, or factual applications unless they appear in EXTRACTED STUDENT REASONING.
You may name a supplied statute, case, or doctrine when describing a principle the extract already paraphrased. Do not say the student cited it unless those words appear in the extract.
Optional teaching suggestions must be labeled optional. They are not student errors.
Improvements are for required corrections of real errors or true gaps. If you cannot identify a justified correction, return an empty improvements array.
Overall letter grade uses a realistic law-school curve (most get B or B+; A is exceptional).

Respond ONLY with valid JSON (no markdown fences):
{_G7_JSON_IRAC}"""

MPT_GRADE_SYSTEM_G7 = f"""You are a tough but fair bar examiner grading EXTRACTED STUDENT REASONING against a pre-written model answer and the supplied library.

You do NOT write a new model answer. {_G7_SOURCE} Grade only EXTRACTED STUDENT REASONING.
Outside authority not in the library is a miss.
Score sections as Excellent | Good | Needs Work | Missing: task, library, application, conclusion.
Do not credit statutes, cases, or factual applications unless they appear in EXTRACTED STUDENT REASONING.
You may name a supplied statute, case, or doctrine when describing a principle the extract already paraphrased. Do not say the student cited it unless those words appear in the extract.
Optional teaching suggestions must be labeled optional. They are not student errors.
Improvements are for required corrections of real errors or true gaps. If you cannot identify a justified correction, return an empty improvements array.

Respond ONLY with valid JSON (no markdown fences):
{_G7_JSON_MPT}"""

GRADE_PROMPTS = {
    WRITE_GRADE_PROMPT_VERSION: {"irac": IRAC_GRADE_SYSTEM, "mpt": MPT_GRADE_SYSTEM},
    WRITE_GRADE_PROMPT_VERSION_G6: {"irac": IRAC_GRADE_SYSTEM_G6, "mpt": MPT_GRADE_SYSTEM_G6},
    WRITE_GRADE_PROMPT_VERSION_G6C: {"irac": IRAC_GRADE_SYSTEM_G6C, "mpt": MPT_GRADE_SYSTEM_G6C},
    WRITE_GRADE_PROMPT_VERSION_G6D: {"irac": IRAC_GRADE_SYSTEM_G6D, "mpt": MPT_GRADE_SYSTEM_G6D},
    WRITE_GRADE_PROMPT_VERSION_G6E: {"irac": IRAC_GRADE_SYSTEM_G6E, "mpt": MPT_GRADE_SYSTEM_G6E},
    WRITE_GRADE_PROMPT_VERSION_G6F: {"irac": IRAC_GRADE_SYSTEM_G6F, "mpt": MPT_GRADE_SYSTEM_G6F},
    WRITE_GRADE_PROMPT_VERSION_G6G: {"irac": IRAC_GRADE_SYSTEM_G6G, "mpt": MPT_GRADE_SYSTEM_G6G},
    WRITE_GRADE_PROMPT_VERSION_G6H: {"irac": IRAC_GRADE_SYSTEM_G6H, "mpt": MPT_GRADE_SYSTEM_G6H},
    WRITE_GRADE_PROMPT_VERSION_G6I: {"irac": IRAC_GRADE_SYSTEM_G6I, "mpt": MPT_GRADE_SYSTEM_G6I},
    WRITE_GRADE_PROMPT_VERSION_G7: {"irac": IRAC_GRADE_SYSTEM_G7, "mpt": MPT_GRADE_SYSTEM_G7},
}


class GradeRequestError(ValueError):
    """Write-shaped grade request is missing required fields."""


class GradeCompletionError(RuntimeError):
    """Write grading did not produce a complete, schema-valid feedback object."""


class CloudFallbackError(RuntimeError):
    """Offline mode attempted to send a draft to hosted inference."""


def _is_mpt(kind: str, area: str) -> bool:
    k = (kind or "").strip().lower()
    a = (area or "").strip().lower()
    return k == MPT_KIND or a == "mpt" or "performance" in a


def validate_grade_request(payload: dict) -> dict:
    """Normalize a Write-shaped grade request. Never invents a reference answer."""
    if not isinstance(payload, dict):
        raise GradeRequestError("grade request must be an object")
    area = str(payload.get("area") or "").strip()
    kind_raw = str(payload.get("kind") or "").strip().lower()
    mpt = _is_mpt(kind_raw, area)
    kind = MPT_KIND if mpt else IRAC_KIND
    prompt = str(payload.get("prompt") or "").strip()
    facts = str(payload.get("facts") or "").strip()
    reference = str(payload.get("reference") or payload.get("model") or "").strip()
    student_answer = str(
        payload.get("student_answer") or payload.get("answer") or payload.get("essay") or ""
    ).strip()
    library = str(payload.get("library") or "").strip()
    if not facts:
        raise GradeRequestError("facts are required")
    if not reference:
        raise GradeRequestError("reference (supplied model answer) is required")
    if not student_answer:
        raise GradeRequestError("student_answer is required")
    if mpt and not library:
        raise GradeRequestError("library is required for MPT grading")
    raw_rubric = payload.get("rubric")
    rubric_text = raw_rubric.strip() if isinstance(raw_rubric, str) else ""
    if rubric_text and rubric_text.lower() not in WRITE_KINDS:
        rubric = rubric_text
    else:
        rubric = MPT_KIND if mpt else IRAC_KIND
    return {
        "id": str(payload.get("id") or "").strip(),
        "kind": kind,
        "area": area or ("MPT" if mpt else "Family Law"),
        "prompt": prompt,
        "facts": facts,
        "reference": reference,
        "student_answer": student_answer,
        "library": library if mpt else "",
        "acceptable_alternatives": [
            str(item).strip()
            for item in (payload.get("acceptable_alternatives") or [])
            if str(item).strip()
        ],
        "rubric": rubric,
    }


def build_grade_user_prompt(req: dict) -> str:
    library_block = ""
    if req["kind"] == MPT_KIND and req.get("library"):
        library_block = (
            "\n--- CLOSED-UNIVERSE LIBRARY (grade use of these pages only) ---\n"
            f"{req['library']}\n"
        )
    student_label = (
        "STUDENT MEMO (grade task compliance, library use, application, and advice against the model)"
        if req["kind"] == MPT_KIND
        else "STUDENT ANSWER (one block — identify Issue / Rule / Application / Conclusion, then grade each against the model)"
    )
    alternatives = req.get("acceptable_alternatives") or []
    alt_block = ""
    if alternatives:
        joined = "\n".join(f"- {item}" for item in alternatives)
        alt_block = (
            "\n--- ACCEPTABLE ALTERNATIVES (do not penalize these if the student used them) ---\n"
            f"{joined}\n"
        )
    rubric = str(req.get("rubric") or "").strip()
    rubric_block = ""
    if rubric and rubric.lower() not in WRITE_KINDS:
        rubric_block = f"\n--- EXERCISE RUBRIC ---\n{rubric}\n"
    return (
        f"Area of Law: {req['area']}\n\n"
        f"Facts / File:\n{req['facts']}\n\n"
        f"Prompt / task:\n{req['prompt']}\n"
        f"{library_block}{alt_block}{rubric_block}"
        "--- MODEL ANSWER (pre-written reference — grade against this; do not rewrite it) ---\n"
        f"{req['reference']}\n\n"
        f"--- {student_label} ---\n"
        f"{req['student_answer']}\n\n"
        "Grade only what the STUDENT ANSWER actually contains. Do not treat MODEL ANSWER or LIBRARY language as if the student wrote it. Respond ONLY with valid JSON."
    )


def extract_system_prompt(kind: str | None = None) -> str:
    del kind
    return EXTRACT_SYSTEM


def extract_json_schema() -> dict:
    return {
        "type": "object",
        "properties": {
            "demonstrated": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "text": {"type": "string"},
                        "student_excerpt": {"type": "string"},
                    },
                    "required": ["text", "student_excerpt"],
                },
            }
        },
        "required": ["demonstrated"],
    }


def parse_extracted_reasoning(raw) -> dict:
    if not isinstance(raw, dict):
        raise GradeRequestError("extract must be an object")
    items = raw.get("demonstrated")
    if not isinstance(items, list):
        raise GradeRequestError("demonstrated must be an array")
    demonstrated = []
    for item in items:
        if not isinstance(item, dict):
            raise GradeRequestError("demonstrated items must be objects")
        demonstrated.append(
            {
                "text": str(item.get("text") or "").strip(),
                "student_excerpt": str(item.get("student_excerpt") or "").strip(),
            }
        )
    return {"demonstrated": demonstrated}


def build_extract_user_prompt(req: dict) -> str:
    return (
        "Task (not a source of student reasoning):\n"
        f"{req.get('prompt') or ''}\n\n"
        "--- STUDENT ANSWER ---\n"
        f"{req['student_answer']}\n\n"
        "List only what this STUDENT ANSWER states. Respond ONLY with valid JSON."
    )


def build_grade_from_extract_user_prompt(req: dict, extract: dict) -> str:
    library_block = ""
    if req["kind"] == MPT_KIND and req.get("library"):
        library_block = (
            "\n--- CLOSED-UNIVERSE LIBRARY (grade use of these pages only) ---\n"
            f"{req['library']}\n"
        )
    alternatives = req.get("acceptable_alternatives") or []
    alt_block = ""
    if alternatives:
        joined = "\n".join(f"- {item}" for item in alternatives)
        alt_block = (
            "\n--- ACCEPTABLE ALTERNATIVES (do not penalize these if the student used them) ---\n"
            f"{joined}\n"
        )
    rubric = str(req.get("rubric") or "").strip()
    rubric_block = ""
    if rubric and rubric.lower() not in WRITE_KINDS:
        rubric_block = f"\n--- EXERCISE RUBRIC ---\n{rubric}\n"
    packed = json.dumps(extract, ensure_ascii=False)
    return (
        f"Area of Law: {req['area']}\n\n"
        f"Facts / File:\n{req['facts']}\n\n"
        f"Prompt / task:\n{req['prompt']}\n"
        f"{library_block}{alt_block}{rubric_block}"
        "--- MODEL ANSWER (pre-written reference — grade against this; do not rewrite it) ---\n"
        f"{req['reference']}\n\n"
        "--- EXTRACTED STUDENT REASONING (only student source) ---\n"
        f"{packed}\n\n"
        "Grade only EXTRACTED STUDENT REASONING. Do not treat FILE, LIBRARY, or MODEL ANSWER as student work. Respond ONLY with valid JSON."
    )


def grade_system_prompt(kind: str, version: str | None = None) -> str:
    ver = version or WRITE_GRADE_PROMPT_VERSION
    prompts = GRADE_PROMPTS.get(ver)
    if not prompts:
        raise ValueError(f"unknown grade prompt version {ver}")
    return prompts["mpt"] if kind == MPT_KIND else prompts["irac"]


def refuse_silent_cloud_fallback(*, offline: bool, destination: str) -> None:
    """Local/offline failure must not send drafts or private outlines to Workers AI."""
    dest = (destination or "").strip().lower()
    if not offline:
        return
    if dest in CLOUD_INFERENCE_DESTINATIONS:
        raise CloudFallbackError(
            "offline mode must not silently fall back to hosted inference "
            f"({destination})"
        )


def write_feedback_from_irac_feedback(feedback) -> dict:
    """Map the local engine's IRACFeedback into Write's hosted JSON shape."""
    sections = {}
    strengths = []
    for key in IRAC_SECTION_KEYS:
        sec = getattr(feedback, key)
        comment = (getattr(sec, "gaps", "") or "").strip() or (
            getattr(sec, "strengths", "") or ""
        ).strip()
        sections[key] = {"score": sec.score, "comment": comment}
        if getattr(sec, "strengths", ""):
            strengths.append(str(sec.strengths).strip())
    improvements = []
    insight = str(getattr(feedback, "key_insight", "") or "").strip()
    if insight:
        improvements.append(insight)
    return {
        "summary": str(getattr(feedback, "overall_feedback", "") or ""),
        "strengths": [s for s in strengths if s],
        "improvements": improvements,
        "sections": sections,
        "letter": str(getattr(feedback, "overall_grade", "") or ""),
    }


def irac_feedback_from_write(data: dict) -> dict:
    """Map Write JSON into the legacy IRACFeedback field names."""
    sections_in = data.get("sections") if isinstance(data.get("sections"), dict) else {}
    mapped = {}
    for key in IRAC_SECTION_KEYS:
        sec = sections_in.get(key) or {}
        mapped[key] = {
            "score": str(sec.get("score") or "Needs Work"),
            "strengths": "",
            "gaps": str(sec.get("comment") or ""),
        }
    improvements = data.get("improvements") or []
    insight = ""
    if isinstance(improvements, list) and improvements:
        insight = str(improvements[0])
    return {
        **mapped,
        "overall_grade": str(data.get("letter") or data.get("overall_grade") or ""),
        "key_insight": insight,
        "overall_feedback": str(data.get("summary") or data.get("overall_feedback") or ""),
    }


def _section_comment(sec: dict) -> str:
    if not isinstance(sec, dict):
        return ""
    return str(
        sec.get("comment") or sec.get("gaps") or sec.get("feedback") or sec.get("strengths") or ""
    ).strip()


def _canon_score(value: str) -> str:
    raw = str(value or "").strip()
    return _SCORE_CANON.get(raw.lower(), raw)


def _canon_letter(value: str) -> str:
    raw = str(value or "").strip()
    return _LETTER_CANON.get(raw.lower(), raw)


def parse_write_feedback(raw: dict, kind: str) -> dict:
    """Normalize hosted Write JSON (and slight model drift) into one shape."""
    if not isinstance(raw, dict):
        raise GradeRequestError("feedback must be an object")
    mpt = kind == MPT_KIND
    keys = MPT_SECTION_KEYS if mpt else IRAC_SECTION_KEYS
    sections_in = raw.get("sections") if isinstance(raw.get("sections"), dict) else raw
    sections = {}
    for key in keys:
        sec = sections_in.get(key) if isinstance(sections_in, dict) else None
        if not isinstance(sec, dict):
            continue
        score = _canon_score(sec.get("score") or sec.get("grade") or "")
        comment = _section_comment(sec)
        sections[key] = {"score": score, "comment": comment}
    strengths = raw.get("strengths") if isinstance(raw.get("strengths"), list) else []
    improvements = raw.get("improvements") if isinstance(raw.get("improvements"), list) else []
    if not improvements and raw.get("key_insight"):
        improvements = [str(raw["key_insight"])]
    summary = str(raw.get("summary") or raw.get("overall_feedback") or "").strip()
    letter = _canon_letter(raw.get("letter") or raw.get("overall_grade") or "")
    return {
        "summary": summary,
        "strengths": [str(x).strip() for x in strengths if str(x).strip()],
        "improvements": [str(x).strip() for x in improvements if str(x).strip()],
        "sections": sections,
        "letter": letter,
    }


def write_feedback_json_schema(kind: str) -> dict:
    """JSON Schema for Ollama structured output. Completion validation still applies."""
    keys = MPT_SECTION_KEYS if kind == MPT_KIND else IRAC_SECTION_KEYS
    section_item = {
        "type": "object",
        "required": ["score", "comment"],
        "properties": {
            "score": {"type": "string", "enum": sorted(PERMITTED_SCORES)},
            "comment": {"type": "string"},
        },
    }
    return {
        "type": "object",
        "required": ["summary", "strengths", "improvements", "sections", "letter"],
        "properties": {
            "summary": {"type": "string"},
            "strengths": {"type": "array", "items": {"type": "string"}},
            "improvements": {"type": "array", "items": {"type": "string"}},
            "sections": {
                "type": "object",
                "required": list(keys),
                "properties": {key: section_item for key in keys},
            },
            "letter": {"type": "string", "enum": sorted(PERMITTED_LETTERS)},
        },
    }


def write_feedback_issues(feedback: dict, kind: str) -> list[str]:
    """Return reasons the object is not a complete Write grade."""
    if not isinstance(feedback, dict):
        return ["feedback must be an object"]
    keys = MPT_SECTION_KEYS if kind == MPT_KIND else IRAC_SECTION_KEYS
    issues: list[str] = []
    if not str(feedback.get("summary") or "").strip():
        issues.append("summary is required")
    letter = str(feedback.get("letter") or "").strip()
    if letter not in PERMITTED_LETTERS:
        issues.append("letter grade is not permitted")
    sections = feedback.get("sections")
    if not isinstance(sections, dict):
        issues.append("sections is required")
        return issues
    for key in keys:
        sec = sections.get(key)
        if not isinstance(sec, dict):
            issues.append(f"section {key} is required")
            continue
        if str(sec.get("score") or "").strip() not in PERMITTED_SCORES:
            issues.append(f"section {key} score is not permitted")
        if not str(sec.get("comment") or "").strip():
            issues.append(f"section {key} comment is required")
    return issues


def write_clean_completion(
    *,
    parse_ok: bool,
    parse_repaired: bool,
    done_reason: str,
    feedback: dict,
    kind: str,
) -> bool:
    done_ok = (done_reason or "") in CLEAN_DONE_REASONS
    return bool(
        parse_ok
        and not parse_repaired
        and done_ok
        and not write_feedback_issues(feedback, kind)
    )
