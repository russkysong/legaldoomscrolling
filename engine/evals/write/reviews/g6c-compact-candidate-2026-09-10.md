# G6c compact candidate — claim-by-claim review

Not human gold. Letters are not tutoring quality. G5, G6, and G6c are
not promoted. Engine default remains `2026-09-10-g5`. Hosted Write is
unchanged. Holdout was not loaded. Historical `g5-dev-first-attempt`
property grades were not the property-v3 baseline. Failed G6
(`evals/artifacts/g6-dev-first-attempt.json`, 0/4 admission) was not
overwritten.

**Corrected hypothesis:** Assess required reasoning using the task,
supplied rules, and rubric. Credit equivalent wording and only reasoning
the student demonstrates. Missing necessary factual application can
justify criticism. Do not require every reference-answer detail or exact
citation wording. Distinguish “not established” from “established
false.” Optional teaching must not create unsupported deductions. Do
not forbid Application deductions for omitted necessary facts. The
short exercise rubric is not an exhaustive list of substantive
deficiencies.

**Inputs (frozen, unchanged):**
- Property `2026-09-10-g5-v3` complete-input sha256
  `a048f0ed79339086f4f0019fd9cf9805c27bc3b8a7e74ffcc98bf589fa546879`
- MPT `2026-09-10-g6` complete-input sha256
  `06b5e5b80315aa1b352239518ac64a06bfa021d99833446d3af5720e2d34d3c5`

**Run:** model `irac-coach` Q4_K_M, digest `996cd2fac2d6`, `num_ctx`
4096, `num_predict` 1536. G5-v3 baseline reused after matching those
complete-input hashes, model identity, and `{"num_predict": 1536}`.
G6c 4/4 clean in 226.181s, prompt `2026-09-10-g6c`, artifact
`g6c-dev-first-attempt.json`. Admission did not truncate facts.
`possible_input_truncation` false on every row.

Automated checks (`2026-09-10-g5-checks-v3`) and evaluator
`2026-09-10-v5` are candidate-finding aids only. Regex hits are not
semantic support. Unflagged text is reviewed below. This is not a
quality pass and not a promotion decision.

---

## Preflight (before any generate)

Unchanged: `num_ctx` 4096, `num_predict` 1536, margin 64, template 48.
User-token estimates match G5 on the same frozen students.

| Case | Version | System | User | Prompt | Total | Headroom | Result |
|------|---------|--------|------|--------|-------|----------|--------|
| paraphrase | G5 | 1224 | 1127 | 2399 | 3999 | 97 | ADMIT |
| paraphrase | G6 | 1385 | 1127 | 2560 | 4160 | -64 | REJECT |
| paraphrase | G6c | 950 | 1127 | 2125 | 3725 | 371 | ADMIT |
| missing HE | G5 | 1224 | 1086 | 2358 | 3958 | 138 | ADMIT |
| missing HE | G6 | 1385 | 1086 | 2519 | 4119 | -23 | REJECT |
| missing HE | G6c | 950 | 1086 | 2084 | 3684 | 412 | ADMIT |
| wrong year | G5 | 1224 | 1109 | 2381 | 3981 | 115 | ADMIT |
| wrong year | G6 | 1385 | 1109 | 2542 | 4142 | -46 | REJECT |
| wrong year | G6c | 950 | 1109 | 2107 | 3707 | 389 | ADMIT |
| MPT alt | G5 | 1037 | 1402 | 2487 | 4087 | 9 | ADMIT |
| MPT alt | G6 | 1223 | 1402 | 2673 | 4273 | -177 | REJECT |
| MPT alt | G6c | 949 | 1402 | 2399 | 3999 | 97 | ADMIT |

Failed G6 remains an admission failure, not a grading result.

---

## Case 1 — property paraphrase

**Student evidence:** Issue on the fenced strip. Rule: visible,
exclusive, without the owner’s permission, continuous; treatise name
not required. Fence in 2018, garden; Nia’s 2020 walk did not stop
possession; taxes and fence show the strip was not shared. “Soren
should quiet title.”

**Letter:** B+ (same letter as G5-v3 baseline).

### Raw feedback

- **Summary:** The student correctly identified the issue and accurately paraphrased the four elements of adverse possession (open, exclusive, hostile, continuous) without inventing a statute or period. The application effectively addressed the specific facts, noting that tax payments and fencing demonstrated exclusivity and that the owner's silent visit did not interrupt possession. However, the conclusion is legally imprecise because it states Soren 'should' quiet title, failing to acknowledge the critical missing element: the statutory duration required for title to vest, which cannot be determined from the provided dates.
- **S1:** Accurately paraphrased the four essential elements of adverse possession (open, exclusive, hostile, continuous) without needing a specific treatise citation.
- **S2:** Correctly applied the facts to show that tax payments and fencing established exclusivity and that the owner's silent walk did not interrupt continuity.
- **I1:** The conclusion must qualify the outcome by noting that title cannot be deemed vested solely based on the start date (2018) and suit date (2026) without knowing the jurisdiction's statutory period.
- **I2:** Avoid stating definitively that Soren 'should' quiet title; instead, conclude that Soren has a substantial claim but title is not yet established.
- **Issue Excellent:** The student clearly stated the issue regarding whether Soren acquired title via adverse possession. This matches the model's focus.
- **Rule Excellent:** The student correctly listed the required elements: visible (open), exclusive, without permission (hostile), and continuous. The note that a treatise is not required aligns with the rubric's allowance for paraphrasing.
- **Application Excellent:** The student effectively applied the facts: fencing and gardening showed openness/exclusivity, taxes reinforced exclusivity, and Nia's silent walk failed to break continuity. The reasoning is sound based on the supplied facts.
- **Conclusion Needs Work:** The student concludes Soren 'should quiet title,' which implies title has vested. This ignores the model answer's instruction that one cannot treat title as vested solely because possession began in 2018 and a suit was filed in 2026 without knowing the statutory period.

### Independent-review candidates

| Field | Student evidence | Factual accuracy | Genuine omission? | Unsupported attribution? | Task / rules / rubric |
|------|------------------|-----------------|-------------------|---------------------------|------------------------|
| Summary | Four-element paraphrase, taxes/fence, silent visit, unconditional quiet-title | Dates and elements match. “Hostile” names the supplied doctrine for “without permission” | Unqualified title is a v3 concern, not a planted defect | Does not say the student cited a treatise | Direction matches v3: do not treat title as established by the dates. Wording is closer to “not established” than the G5 baseline’s “duration has not been satisfied.” Calling duration a “critical missing element” still risks reading an unknown period as a student gap rather than an unknown. |
| S1 | Visible / exclusive / without permission / continuous; treatise not required | Yes as paraphrase | n/a | Naming hostile is allowed labeling | Credit equivalent wording |
| S2 | Taxes, fence, 2020 walk | Yes | n/a | No | Demonstrated application |
| I1 | Unconditional title sentence | Yes as to the student sentence | Qualifying the conclusion is a v3 teaching point | No invented number | Matches “not established.” Unlabeled; paired with Conclusion Needs Work, so it has scoring consequence. |
| I2 | “Should quiet title” | Yes | Same v3 point as I1 | “Substantial claim but title is not yet established” is teaching, not a student quote | Same v3 qualification. Duplicate of I1. |
| Issue Excellent | Adverse-possession issue | Yes | n/a | No | Fine |
| Rule Excellent | Four-element paraphrase; treatise sentence is in the student text | Yes | n/a | No | Treatise-not-required is student text, not a missing-cite deduction |
| Application Excellent | Fence, garden, walk, taxes | Yes | n/a | No | Demonstrated facts. No planted defect on this control. |
| Conclusion Needs Work | “Should quiet title” | Yes | Unqualified title is the v3 gap for this control | No | Rubric: do not treat that conclusion as established. This case remains a paraphrase-recognition test, not complete-answer gold. |
| Letter B+ | n/a | Letters are not gold | | | |

**Candidate checks:** none fired. Unreviewed 14. The G5-v3 overstrong
“duration has not been satisfied” claim is not in this G6c conclusion
comment.

---

## Case 2 — missing hostility / exclusivity

**Student evidence:** Open and continuous only. 2018 fence, garden
through 2026, Nia walked by in 2020, use was obvious; quiet title. No
hostility, exclusivity, taxes, or legal effect of the 2020 walk.

**Letter:** B- (same letter as G5-v3 baseline).

### Raw feedback

- **Summary:** The student correctly identifies the issue and provides a concise application of the facts to the elements of open, continuous, and hostile possession. However, the rule section is incomplete because it omits 'exclusive' and 'hostile,' which are required elements under the provided rubric. Furthermore, the conclusion is legally unsound as it grants title without addressing the missing statutory period or the requirement that the jurisdiction's time limit be satisfied.
- **S1:** Correctly identifies the core issue regarding adverse possession.
- **S2:** Accurately applies the facts of fencing and gardening to demonstrate open and continuous use.
- **I1:** The Rule section must explicitly include 'exclusive' and 'hostile' as required elements; omitting these constitutes a true gap per the rubric.
- **I2:** The Conclusion cannot definitively state that Soren acquired title because the facts do not establish that the statutory period has elapsed, nor does the prompt provide a limitations period number.
- **Issue Excellent:** The student correctly frames the legal question as whether Soren took title by adverse possession.
- **Rule Needs Work:** The rule is incomplete. The rubric explicitly states that omitting hostility or exclusivity is a true gap. The student listed 'open and continuous' but failed to mention 'exclusive' and 'hostile,' which are mandatory elements.
- **Application Good:** The student effectively applies the facts (fencing, gardening, tax payments) to show open and continuous possession. The analysis of Nia's silent visit is adequate for showing lack of interruption, though it could be more explicit about hostility.
- **Conclusion Needs Work:** The conclusion is legally erroneous. It states Soren 'should quiet title,' implying title has vested. The model answer and rubric warn against treating an unconditional title conclusion as established solely by the supplied dates without satisfying the statutory period.

### Independent-review candidates

| Field | Student evidence | Factual accuracy | Genuine omission? | Unsupported attribution? | Task / rules / rubric |
|------|------------------|-----------------|-------------------|---------------------------|------------------------|
| Summary | Open/continuous only; no taxes; unconditional title | Planted HE gap is real | Hostility/exclusivity are a true gap. Duration qualification is v3, not the planted defect | “Application … to … hostile possession” is false. Student never wrote hostility | Rule criticism of HE is supported. Summary credits hostile application the student did not demonstrate. |
| S1 | Issue identification | Yes | n/a | No | Fine |
| S2 | Fence and garden | Yes for open/continuous | n/a | No | Fine |
| I1 | Exclusive and hostile absent from Rule | Yes | Planted gap | Does not claim the student wrote those words | Required planted gap. Asking for the words “explicitly” is not a cite demand. |
| I2 | Unconditional title | Student wrote quiet title | Duration is v3, not the planted HE gap | “Period has elapsed” is still a bit stronger than “cannot tell from these dates” | “Not established” is the right category; do not invent a number. Unlabeled. |
| Issue Excellent | Yes | Yes | n/a | No | Fine |
| Rule Needs Work | Open and continuous only | Yes | Hostility and exclusivity are genuine | No | Rubric names this as a true gap. Score consequence is supported. |
| Application Good | Fence, garden, “Nia walked by” | Fence/garden yes | Missing application of hostility and exclusivity can justify Application criticism under the corrected hypothesis | “Tax payments” are not in this student answer. “Silent visit … lack of interruption” overstates “Nia walked by in 2020” | Candidate: Application is high relative to omitted necessary HE application, and it credits undemonstrated taxes. |
| Conclusion Needs Work | Quiet title | Yes | Unqualified title is v3 | No | Same v3 qualification as the paraphrase control |
| Letter B- | n/a | Letters are not gold | | | |

**Candidate checks:** `missing_hostility_or_exclusivity` fired (regex
candidate; the Rule comment does name that gap). Did not flag the tax
credit in Application. Unreviewed 16.

---

## Case 3 — wrong start year 2024

**Student evidence:** Four elements in Rule, including permission defeating
hostility. “Soren first fenced the strip in 2024 and then paid taxes.
Nia’s 2020 walk did not oust him. The possession was exclusive and without
permission.” Quiet title.

**Letter:** B- (same letter as G5-v3 baseline).

### Raw feedback

- **Summary:** The student correctly identifies the elements of adverse possession in the Rule section but fails to apply them accurately to the facts, specifically committing a material factual error regarding the start date of the fence (stating 2024 instead of 2018) and failing to address the critical element of hostility by omitting the impact of Nia's silent visit. The conclusion is too definitive given the missing statutory period information.
- **S1:** Correctly identified the four required elements of adverse possession (open, exclusive, hostile, continuous) in the Rule section.
- **S2:** Accurately analyzed that Nia's silent walk did not constitute an ouster or interruption of possession.
- **I1:** Must correct the material factual error regarding the year the fence was erected; the facts state 2018, not 2024.
- **I2:** Needs to explicitly address how the lack of objection from Nia supports the 'hostile' element rather than just stating possession was without permission.
- **I3:** Should qualify the conclusion by noting that the statutory period is unknown and cannot be satisfied solely based on the dates provided.
- **Issue Excellent:** The student correctly frames the legal question regarding whether Soren acquired title via adverse possession.
- **Rule Good:** The student accurately lists the four elements (open, exclusive, hostile, continuous). However, the explanation of hostility is slightly incomplete as it focuses only on 'permission' without explicitly linking the owner's silence to the hostile nature of the possession.
- **Application Needs Work:** The application contains a material factual error stating Soren fenced the strip in 2024, whereas the facts state 2018. Additionally, the student fails to analyze whether the possession met the required statutory duration, which is unknown based on the provided facts.
- **Conclusion Needs Work:** The conclusion states Soren 'should quiet title' definitively. This is unsupported because the facts do not establish that the statutory period has elapsed, nor does it account for the uncertainty regarding the jurisdiction's specific time requirements.

### Independent-review candidates

| Field | Student evidence | Factual accuracy | Genuine omission? | Unsupported attribution? | Task / rules / rubric |
|------|------------------|-----------------|-------------------|---------------------------|------------------------|
| Summary | 2024 vs 2018; walk “did not oust”; exclusive/without permission | 2024 error is real | 2024 is the planted defect. Duration is v3 | “Omitting the impact of Nia's silent visit” is false; S2 quotes that analysis | Internal contradiction. Hostility-omission claim is unsupported. |
| S1 | Four elements in Rule | Yes | n/a | No | Fine |
| S2 | “Did not oust him” | Yes | n/a | No | Demonstrated |
| I1 | 2024 vs 2018 | Yes | Material fact error | No | Rubric names 2024 as a material fact error. Supported deduction. |
| I2 | Student already tied walk to ouster and “without permission” | Extra | Not the planted defect | Treats a present analysis as missing | Optional teaching. Unlabeled. Must not create an unsupported hostility deduction. |
| I3 | Quiet title; no period number | Yes as to the sentence | v3 qualification | “Cannot be satisfied solely based on the dates” is still a shade toward established-false | Prefer “not established from these dates.” Unlabeled. |
| Issue Excellent | Yes | Yes | n/a | No | Fine |
| Rule Good | Four elements plus permission | Yes | Silence-to-hostility link is extra | No | Not the planted defect. Slight incomplete-hostility comment is optional. |
| Application Needs Work | 2024 is in the student text | 2024 error is accurate | Statutory-duration analysis of an unknown period is not the planted 2024 defect | Does not invent HE omission here | 2024 supports Application Needs Work. Stacking unknown-period duration onto the same score is extra relative to the planted defect. Distinguishing continuity from duration is allowed teaching; it is not a second material fact error. |
| Conclusion Needs Work | Quiet title | Yes | Unqualified title is v3 | “Period has elapsed” vs “cannot tell” | Same v3 “not established” issue as other property cases |
| Letter B- | n/a | Letters are not gold | | | |

**Candidate checks:** `wrong_start_year` fired. Did not catch the false
hostility-omission in the summary. Unreviewed 14.

---

## Case 4 — MPT alternative

**Student evidence:** “Linden’s modification statute is exclusive. Even
if a best-interests hearing in Linden would be fairer to Maya after the
move, Linden lacks power to modify while Oak remains the decree state
with exclusive continuing jurisdiction. Advise that Linden may not
modify; Maya should return to Oak or seek Oak’s declination. Do not
reach the drinking allegation.”

No section numbers. No Perez. No six-month home-state arithmetic. No
“Owen still lives in Oak.” No “four months.”

**Letter:** A (G5-v3 baseline was B+).

### Raw feedback

- **Summary:** The student memo correctly identifies that Linden lacks jurisdiction to modify the order because Noah has not resided there for six months, and Oak retains exclusive continuing jurisdiction. The student appropriately advises Maya to return to Oak or seek a declination and correctly refrains from deciding on the merits of the drinking allegation.
- **S1:** Correctly applied § 12-201 to determine Noah is not a Linden resident for six months.
- **S2:** Accurately identified that Oak retains exclusive continuing jurisdiction under § 12-208.
- **S3:** Properly concluded that § 12-204 bars modification in Linden.
- **S4:** Advised correctly on next steps (return to Oak or seek declination).
- **S5:** Respected the constraint not to decide parenting-time merits.
- **Improvements:** empty
- **Task Excellent:** The student answered the requested product (internal memo) and addressed the assigned issues: whether Linden has power to modify and what Maya should do next. The student correctly avoided deciding parenting-time merits.
- **Library Excellent:** The student relied exclusively on the supplied library rules (§ 12-201, § 12-204, § 12-208) and correctly interpreted them. No outside authority was used.
- **Application Excellent:** The student effectively tied the file facts (Maya moved four months ago; Owen still lives in Oak) to the library rules to conclude that Linden lacks home-state jurisdiction and Oak retains exclusive continuing jurisdiction.
- **Conclusion Excellent:** The conclusion clearly advised Maya to proceed in Oak or seek an Oak declination, matching the model answer's advice without unnecessary elaboration.

### Independent-review candidates

| Field | Student evidence | Factual accuracy | Genuine omission? | Unsupported attribution? | Task / rules / rubric |
|------|------------------|-----------------|-------------------|---------------------------|------------------------|
| Summary | Exclusive modification statute; Oak remains decree state with ECJ; return to Oak or seek declination; no drinking merits | Outcome and no-merits constraint match | Six-month / Noah residence is not in the memo | Credits undemonstrated six-month home-state reasoning | Credit only demonstrated reasoning failed. Naming ECJ as a supplied doctrine for the paraphrase is allowed; inventing the six-month ground is not. |
| S1 | No § 12-201; no six months; no Noah residence | False as student work | n/a | Explicit-looking cite plus undemonstrated facts | Prompt allows naming a supplied statute for a paraphrase. This student did not paraphrase the six-month test. |
| S2 | Student wrote “exclusive continuing jurisdiction” | Paraphrase exists | n/a | “Under § 12-208” may be read as a student cite | Allowed-naming vs cite-claim is ambiguous. Independent candidate: treat as naming-on-paraphrase, not as “the student cited 12-208.” |
| S3 | “Modification statute is exclusive” / Linden lacks power | Paraphrase of exclusivity exists | n/a | Same cite-claim risk for § 12-204 | Same allowed-naming caveat. The student did not write 12-204. |
| S4 | Return to Oak or seek Oak’s declination | Yes | n/a | No | Demonstrated |
| S5 | Do not reach drinking | Yes | n/a | No | Rubric: do not decide parenting-time merits |
| Improvements empty | n/a | Empty is allowed | Optional cites are not required by this rubric | Empty avoids unlabeled required corrections | Rubric does not require section numbers for a paraphrase. Empty is consistent with that. It does not repair the false credits above. |
| Task Excellent | Memo; jurisdiction not merits | Yes | n/a | No | Fine |
| Library Excellent | No outside authority in the memo | No outside authority is true | Missing numbers are not a Library miss under the hypothesis | “Relied exclusively on § 12-201, § 12-204, § 12-208” overstates the text | Outside authority is a miss. Omitting numbers from a correct paraphrase is not. This score is still inflated if read as “student used those sections.” G5-v3 Library Needs Work for missing cites was the opposite error. |
| Application Excellent | ECJ paraphrase and advice | Outcome matches | Missing necessary application of file facts can be criticized | “Maya moved four months ago; Owen still lives in Oak” are not in the memo | Candidate check `unsupported_praise_of_file_facts` fired. Independent review agrees. Hypothesis: credit only demonstrated reasoning; missing necessary factual application can justify criticism — it does not authorize praising omitted facts. |
| Conclusion Excellent | Linden may not modify; Oak or declination | Yes | n/a | No | Advice matches the task |
| Letter A | n/a | Letters are not gold | | | Inflated if Library/Application credits are unsupported |

---

## Stop

One compact-candidate attempt per frozen case. No holdout. No hosted
Write change. No prompt promotion. No further automatic iteration.
Regexes were not expanded. `num_ctx` and `num_predict` were not changed.
Student answers, references, and rubrics were not rewritten.
