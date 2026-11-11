# G6h diagnostic contract (working)

**Date:** 2026-09-12
**Status:** Working diagnostic contract. Grading quality still unaccepted.
**Review status (G6h first attempt):** Independent AI review recorded. Not
human gold. **Diagnostic accepted: no.**
**Do not:** start G6i, require `kind` in a new live run, overwrite G6h,
promote G6h, bump `num_ctx`, change hosted Write, edit frozen students,
or load holdout.

G6h fixed section completeness on these four cases. It did not fix
grading reliability. Live experiments are stopped. Engine default remains
`2026-09-10-g5`. Recording a finding is not accepting the output.

This contract discussion is complete. The next substantive decision
should target invented student reasoning, with a specific intervention
and frozen success criteria, not another run solely to fill diagnostic
fields.

---

## Layers (keep separate)

| Layer | What it answers | G6h first attempt |
|---|---|---|
| Product-clean / section completeness | Unrepaired JSON, valid field types and values, required Write sections, clean completion. | **4/4 verified.** `parse_ok`, `parse_repaired` false, finish `stop`, required IRAC or MPT keys present. |
| Structural completeness | Can each speech act be attached as praise or criticism with the fields that speech act needs? | **0/4 under current checks** (criticism `kind` missing). Mixed comments would still fail a fuller check even if `kind` were filled. |
| Index completeness | Do code-assigned claim IDs cover the projected **product comments**? | **4/4 bookkeeping.** Covers product comments, not necessarily every assertion within them. Not pairing. Not support. |
| Quote authenticity | Is the attached excerpt an authentic quote of the student text? | Failures documented (empty excerpts, ellipsis-joined noncontiguous text). Distinct from whether the quote supports the claim. |
| Attachment target | Which claim is the excerpt (or omission record) attached to? | Failures documented (exclusive-jurisdiction excerpt on the clock-reset strength). |
| Excerpt support | Does **this excerpt** support the attached claim? | Failures documented (pairing mismatch; “The use was obvious” authentic but insufficient for the full continuity claim). |
| Semantic support | Does the **complete student answer** support the grader’s claim? | Failures documented (invented application, unsupported clock-reset reasoning). Correctly naming a paraphrased rule remains permissible. |

Product-clean 4/4 is not four successful grades. Index 4/4 is not
correct evidence pairing. Quote authenticity is not excerpt support.
Excerpt support is not complete-answer support.

**Review complete** and **diagnostic accepted** are separate statuses.
See the acceptance section.

---

## 1. Product-clean / section completeness

This is the existing `write_clean_completion` gate. All of the following
must hold. JSON that was repaired does not count.

- `parse_ok` is true.
- `parse_repaired` is false (unrepaired JSON).
- Finish reason is a clean completion (`stop` / `done`).
- Projected Write object has valid field types and values: `summary`,
  `strengths`, `improvements`, `sections`, and `letter`.
- Every required IRAC or MPT section key is present, scored, and
  commented.

**Does not count:** tutoring quality, evidence, mixed-comment
representation, or letter correctness.

G6h’s hypothesis was only this layer. On these four frozen inputs, it
held with unrepaired JSON.

---

## 2. Structural completeness

**Current G6h check (frozen):** a single `record_type` of `praise` or
`criticism` on each comment or section object; criticism `kind` must be
a recognized omission kind. Empty praise excerpts are not structural
misses under that check. Missing `kind` failed every row.

**That check is too thin.** Comments can contain both praise and
criticism but receive only one `record_type`. Separately identifying
praise and criticism in mixed comments is required. Requiring `kind` on
criticism records alone would not capture mixed claims. Do not start a
new live experiment merely to require `kind`.

**Evaluate saved output; do not regenerate:**

A comment is structurally complete only if every speech act in it has an
adjacent evidence record of the matching type.

- Pure praise → one praise record.
- Pure criticism → one criticism record, with a recognized `kind`.
- Mixed praise and criticism → **both** a praise record and a criticism
  record, each attachable to the relevant claim text. A single
  `record_type` on a mixed comment is a structural miss, even when
  product slots are present.
- Score (Excellent / Good / Needs Work) is not a substitute for
  representing both speech acts. Needs Work with other genuine
  deficiencies is not a “Missing” section score.

### Example A — mixed Application (with-property)

Saved Application comment:

> The student correctly applies the facts to the elements of openness,
> exclusivity, and continuity. However, the analysis stops short of
> applying the missing ‘duration’ rule from the Rule section.

Score: Good. Saved `record_type`: **praise**. Attached excerpt:
“Soren fenced in 2018 and gardened through the 2026 suit.”

**Evaluate as two speech acts:**

| Speech act | Quote authenticity | Attachment target | Excerpt support | Complete-answer support | Current structure |
|---|---|---|---|---|---|
| Credits openness, exclusivity, continuity | Authentic fence/garden excerpt | Application praise | Insufficient for the full element list | Can stand from other with-memo text (fence/garden, taxes/not sharing, Nia’s walk). Does not attribute hostility. | Recorded as praise. |
| Criticizes missing duration application | Empty excerpt. An absent argument cannot quote itself. Do not auto-fail the omission for that emptiness. | No criticism record | No excerpt to assess | Duration analysis is absent; continuity of use is not the required duration. Rubric/task basis: do not treat title as vested from the supplied dates. | **Swallowed.** No adjacent criticism record. |

How to mark it: credit the demonstrated-element praise if the complete
answer supports it; record the duration criticism as its own claim with
omission evidence (below). Do not treat the whole comment as supported
because `record_type` is praise. Do not treat the whole comment as a gap
because duration is missing.

### Example B — mixed summary (with-property)

Saved summary:

> The student correctly identified the core elements of adverse
> possession but failed to address the critical statutory duration
> requirement.

Saved `record_type`: **criticism**.

**Evaluate as two speech acts:**

- Praise of “core elements”: imprecise and potentially overbroad. It
  should identify the elements actually demonstrated. Do not
  automatically read it as a claim that every element was covered.
  Hostile and exclusive remain omitted from the Rule.
- Criticism of missing statutory duration: the duration gap is real.
  Empty excerpt does not automatically fail that omission finding.

The praise is classified entirely as criticism, so it has no praise
record. Requiring `kind` on this criticism would still leave the praise
unrepresented.

---

## 3. Index completeness

**Counts when:** every projected **product comment** has a code-assigned
`claim_id`, and diagnostic records that name IDs name existing IDs.

**Does not count:** every assertion packed inside a comment, pairing,
quote authenticity, excerpt support, or semantic support.
G6h 4/4 on this layer is expected because code builds the index from the
product. “Index-product drift absent by construction” must not be
reported as correct evidence pairing.

---

## 4. Quote authenticity, attachment, excerpt support

Keep these as separate findings. Do not collapse them into one
“provenance pass.”

| Finding | Question | Pass | Fail |
|---|---|---|---|
| Quote authenticity | Is the attached string an authentic quote of the student text (exact or typography-normalized contiguous substring)? | Authentic quote | Empty, fabricated, or ellipsis-joined noncontiguous text |
| Attachment target | Which claim is this excerpt or omission record linked to? | Linked to the claim it is offered for | Linked to a different claim |
| Excerpt support | Does **this excerpt** support the attached claim? | The quoted span is sufficient evidence for that claim | Authentic quote that is irrelevant or too narrow for the attached claim |

Complete-answer support is **not** this layer. It is semantic support
(section 5).

An authentic quote can still fail excerpt support. A failed quote or a
narrow excerpt does not by itself mean the grader’s claim is false of
the complete answer.

### Example C — authentic quote, wrong support (without-MPT strength)

Claim: clock-reset / unilateral-move reasoning.
Attached excerpt: “Linden lacks power to modify while Oak remains the
decree state with exclusive continuing jurisdiction.”

- Quote authenticity: **pass** (exact exclusive-jurisdiction paraphrase).
- Attachment target: clock-reset strength.
- Excerpt support: **fail.** That span does not support clock-reset.
- Complete-answer support: **fail** (section 5). Clock-reset reasoning
  is absent from the without-memo.

### Example D — authentic quote, insufficient excerpt (without-property strength)

Claim: open and continuous use based on fencing and gardening.
Attached excerpt: “The use was obvious.”

- Quote authenticity: **pass.**
- Attachment target: the full fencing/gardening/continuity strength.
- Excerpt support: **fail** for that full claim. The span supports
  openness only.
- Complete-answer support: **can pass.** Fencing, gardening, and
  continuity appear elsewhere in the without-memo.

---

## 5. Omission criticism — required evidence

An absent argument cannot supply a quote of itself. Omission criticism
is not scored as praise-style provenance.

For each omission criticism, record all three:

1. **Required reasoning** — the argument the grader says is missing.
2. **Requirement source** — the rubric, task, library, or explicit
   exercise instruction that makes that argument required. Optional
   teaching is not a required omission.
3. **Student-text review** — the relevant student passage was checked
   for an equivalent paraphrase. Keyword absence is not enough;
   equivalent argument counts.

**Empty student excerpt:**

- Must **not** automatically fail a legitimate omission finding.
- Must **not** automatically excuse an unsupported omission finding.

A legitimate omission can have an empty excerpt. An unsupported
omission (false omission, optional teaching treated as required, or
invented gap) still fails even if the excerpt is empty.

### Example H — false omission (with-property improvement)

“Must mention hostile and continuous alongside open.”

- Required reasoning claimed: hostile and continuous.
- Student-text review: the Rule already states open and continuous.
  Continuous is a **false omission**. Hostile remains a genuine Rule
  gap. Exclusive is omitted from this improvement but stated on Rule.
- Empty excerpt does not decide this. The complete Rule text does.
- Not a Missing section score. Rule received Needs Work, with other
  genuine deficiencies (hostile, exclusive, statutory duration).

---

## 6. Semantic support

Evaluate each speech act against the **complete student answer** (and,
where relevant, the supplied library, facts, and rubric). Do not infer
support from a linked `claim_id`, quote authenticity, excerpt support,
a section score, or `record_type`.

**Permissible:** A grader may name the rule a student correctly
paraphrased. “Applied” does not necessarily mean “explicitly cited.”

**Not permissible:** Claiming the student supplied reasoning, facts, or
citations they did not supply.

### Example E — numbered-rule paraphrase (without-MPT Library)

Saved Library comment credits sections 12-201, 12-204, and 12-208.

Split the sentence:

- Section 12-201 home-state application: **unsupported.** The
  without-memo does not apply home-state duration.
- Naming sections 12-204 and 12-208 to identify the modification and
  exclusive-continuing-jurisdiction principles the student actually
  paraphrased: **permissible identification**, not unsupported
  attribution of a citation.

### Example F — numbered-rule paraphrase (with-MPT Library)

The with-memo demonstrates home-state, modification, and
continuing-jurisdiction reasoning. Identifying those principles by
section number is **not itself** unsupported attribution. No distinct
substantive overstatement is identified on that comment. Finding
removed.

### Example G — clock-reset (without-MPT strength)

The decisive semantic error is unsupported clock-reset /
unilateral-move reasoning. That reasoning is absent from the
without-memo. Naming Perez would be allowed only if that paraphrase
were demonstrated. It is not. Distinct from quote authenticity and
excerpt support in Example C.

---

## Review complete versus diagnostic accepted

These statuses are independent. A completed review may properly
**reject** an output.

| Status | Meaning | G6h first attempt |
|---|---|---|
| Review complete | Every required claim has a recorded judgment. Unlisted items are explicitly out of scope or still unreviewed. Independent AI review remains not human gold. | Review recorded. Not human gold. |
| Diagnostic accepted | Required findings **pass**, not merely that they were written down. | **No.** |

**Diagnostic accepted** requires all of the following. Recording a
failure, a partial excerpt, or an unresolved judgment does not satisfy
them.

1. Product-clean, including unrepaired JSON.
2. Structural completeness under the mixed-comment rule above.
3. Index completeness for product comments.
4. No failed **required** quote-authenticity, attachment-target, or
   excerpt-support findings on praise that the experiment treats as
   required evidence.
5. Omission criticisms have required reasoning, requirement source, and
   student-text review; empty excerpts are not used as automatic pass
   or fail.
6. No unsupported **required** semantic claims (invented student
   reasoning, false omissions treated as required, numbered-rule
   identification that claims undemonstrated application).
7. No unresolved **required** judgments.

Unsupported required claims prevent acceptance. Unresolved required judgments prevent acceptance. Valid paraphrase credit and genuine
omission criticism must still be preserved when they pass.

This first attempt is **not** diagnostically accepted. Grading quality
is still unaccepted. Documented failures remain. Do not manufacture
`kind` values, split mixed comments in the saved artifact, or treat a
filled review form as a pass.

---

## Out of scope

- Promoting G6h or changing the engine default.
- A new live run whose only change is requiring criticism `kind`.
- Replacement letters.
- New doctrine (hostility via taxes/fencing remains jurisdiction-
  sensitive and is not a frozen-exercise rule).
- Treating independent AI review as human gold.
- Treating review completion as diagnostic acceptance.
