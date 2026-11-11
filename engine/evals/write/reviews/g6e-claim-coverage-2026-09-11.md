# G6e claim-coverage report

Offline diagnostic on saved G6e claim-ID output. No further model calls.
G6e stays unpromoted. Write's public schema is unchanged. Coverage means
linked, not supported. Reviewer assessment is recorded or unreviewed.

Source: `g6e-claim-ids-first-attempt.json`. Prompt `2026-09-11-g6e`.
Engine default remains `2026-09-10-g5`.

## `student_without_residence` — letter A

12 uncovered of 12 product claims. 2 evidence records unattached. 12 product comments unaccounted in diagnostic claims. Praise strict quotes 1; typography-normalized 1.

Uncovered claims:
- `summary:0` (summary) [unreviewed]: The student correctly identified that Linden lacks jurisdiction to modify the order and advised Maya to return to Oak or seek declination, adhering strictly to the closed-universe constraints.
- `strength:0` (strength) [unreviewed]: Correctly applied § 12-204 to conclude Linden cannot modify while Oak retains exclusive continuing jurisdiction.
- `strength:1` (strength) [unreviewed]: Accurately cited the 'exclusive' nature of the modification statute as a bar to Linden's power.
- `strength:2` (strength) [unreviewed]: Properly advised against deciding parenting-time merits (drinking allegation) per task instructions.
- `strength:3` (strength) [reviewed]: Used only supplied authority (Perez v. Hale and Linden Family Code).
- `strength:4` (strength) [unreviewed]: Provided clear, actionable advice matching the model answer's conclusion.
- `improvement:0` (improvement) [unreviewed]: Could have explicitly referenced § 12-201 regarding the six-month home-state requirement to strengthen the jurisdictional analysis.
- `improvement:1` (improvement) [unreviewed]: Could have quoted or paraphrased the specific holding of Perez v. Hale regarding unilateral moves not resetting the clock to demonstrate deeper application of the library fact pattern.
- `section:task` (section) [unreviewed]: The student answered the requested product (memo advising on modification power) and stayed strictly inside assigned issues, avoiding parenting-time merits as instructed.
- `section:library` (section) [reviewed]: The student used only the supplied library rules (§ 12-204, § 12-208, Perez v. Hale). No outside authority was introduced.
- `section:application` (section) [unreviewed]: The student applied the rules to the facts correctly but could have been more explicit in connecting the 'four months' fact to the 'six consecutive months' rule in § 12-201 and the specific holding of Perez v. Hale regarding the unilateral move.
- `section:conclusion` (section) [unreviewed]: The advice given (return to Oak or seek declination) matches the model answer's conclusion perfectly.

Findings:
- `summary:0` (summary) [uncovered_claim]: The student correctly identified that Linden lacks jurisdiction to modify the order and advised Maya to return to Oak or seek declination, adhering strictly to the closed-universe constraints.
- `strength:0` (strength) [uncovered_claim]: Correctly applied § 12-204 to conclude Linden cannot modify while Oak retains exclusive continuing jurisdiction.
- `strength:1` (strength) [uncovered_claim]: Accurately cited the 'exclusive' nature of the modification statute as a bar to Linden's power.
- `strength:2` (strength) [uncovered_claim]: Properly advised against deciding parenting-time merits (drinking allegation) per task instructions.
- `strength:3` (strength) [uncovered_claim]: Used only supplied authority (Perez v. Hale and Linden Family Code).
- `strength:4` (strength) [uncovered_claim]: Provided clear, actionable advice matching the model answer's conclusion.
- `summary:0` (summary) [unaccounted_product_claim]: The student correctly identified that Linden lacks jurisdiction to modify the order and advised Maya to return to Oak or seek declination, adhering strictly to the closed-universe constraints.
- `strength:0` (strength) [unaccounted_product_claim]: Correctly applied § 12-204 to conclude Linden cannot modify while Oak retains exclusive continuing jurisdiction.
- `strength:1` (strength) [unaccounted_product_claim]: Accurately cited the 'exclusive' nature of the modification statute as a bar to Linden's power.
- `strength:2` (strength) [unaccounted_product_claim]: Properly advised against deciding parenting-time merits (drinking allegation) per task instructions.
- `strength:3` (strength) [unaccounted_product_claim]: Used only supplied authority (Perez v. Hale and Linden Family Code).
- `strength:4` (strength) [unaccounted_product_claim]: Provided clear, actionable advice matching the model answer's conclusion.
- `improvement:0` (improvement) [unaccounted_product_claim]: Could have explicitly referenced § 12-201 regarding the six-month home-state requirement to strengthen the jurisdictional analysis.
- `improvement:1` (improvement) [unaccounted_product_claim]: Could have quoted or paraphrased the specific holding of Perez v. Hale regarding unilateral moves not resetting the clock to demonstrate deeper application of the library fact pattern.
- `section:task` (section) [unaccounted_product_claim]: The student answered the requested product (memo advising on modification power) and stayed strictly inside assigned issues, avoiding parenting-time merits as instructed.
- `section:library` (section) [unaccounted_product_claim]: The student used only the supplied library rules (§ 12-204, § 12-208, Perez v. Hale). No outside authority was introduced.
- `section:application` (section) [unaccounted_product_claim]: The student applied the rules to the facts correctly but could have been more explicit in connecting the 'four months' fact to the 'six consecutive months' rule in § 12-201 and the specific holding of Perez v. Hale regarding the unilateral move.
- `section:conclusion` (section) [unaccounted_product_claim]: The advice given (return to Oak or seek declination) matches the model answer's conclusion perfectly.

Evidence records:
- praise → `unattached` strict=True typography=True entailment=None
- criticism → `unattached` grader=absence absent="Explicitly referencing § 12-201's six-month requirement or quoting Perez v. Hale's specific holding on unilateral moves would strengthen the application analysis." context=None reviewer=unreviewed strict=False typography=False

## `student_with_residence` — letter A

13 uncovered of 13 product claims. 5 evidence records unattached. 13 product comments unaccounted in diagnostic claims. Praise strict quotes 4; typography-normalized 4.

Uncovered claims:
- `summary:0` (summary) [unreviewed]: The student correctly identified that Linden lacks jurisdiction to modify the order and provided appropriate advice to return to Oak or seek declination.
- `summary:1` (summary) [unreviewed]: The reasoning was concise and accurate based on the closed universe.
- `strength:0` (strength) [unreviewed]: Correctly applied § 12-201 to conclude Noah has not lived in Linden for six months.
- `strength:1` (strength) [unreviewed]: Accurately cited Owen's continued residence in Oak as maintaining exclusive continuing jurisdiction under § 12-208.
- `strength:2` (strength) [unreviewed]: Properly advised Maya to proceed in Oak or seek declination.
- `strength:3` (strength) [unreviewed]: Correctly noted the need to avoid deciding parenting-time merits (drinking allegation).
- `strength:4` (strength) [unreviewed]: Used correct statutory language regarding Linden lacking power while Oak retains jurisdiction.
- `improvement:0` (improvement) [unreviewed]: Could have explicitly referenced Perez v. Hale when discussing why the unilateral move does not reset the clock, though the conclusion was correct without it.
- `improvement:1` (improvement) [unreviewed]: Might benefit from explicitly stating that no emergency exists to justify an exception under § 12-201, as per Perez v. Hale facts.
- `section:task` (section) [unreviewed]: The memo answered the specific question of whether Linden has power to modify and provided the requested advice on next steps without deciding parenting-time merits.
- `section:library` (section) [unreviewed]: The student relied exclusively on the supplied library statutes (§ 12-201, § 12-204, § 12-208) and correctly interpreted them. No outside authority was used.
- `section:application` (section) [unreviewed]: The student effectively tied the file facts (4 months residence, Owen living in Oak) to the library rules to conclude Linden lacks jurisdiction.
- `section:conclusion` (section) [unreviewed]: The advice given matches the model answer's directive: advise Maya to return to Oak or seek declination.

Findings:
- `summary:0` (summary) [uncovered_claim]: The student correctly identified that Linden lacks jurisdiction to modify the order and provided appropriate advice to return to Oak or seek declination.
- `summary:1` (summary) [uncovered_claim]: The reasoning was concise and accurate based on the closed universe.
- `strength:0` (strength) [uncovered_claim]: Correctly applied § 12-201 to conclude Noah has not lived in Linden for six months.
- `strength:1` (strength) [uncovered_claim]: Accurately cited Owen's continued residence in Oak as maintaining exclusive continuing jurisdiction under § 12-208.
- `strength:2` (strength) [uncovered_claim]: Properly advised Maya to proceed in Oak or seek declination.
- `strength:3` (strength) [uncovered_claim]: Correctly noted the need to avoid deciding parenting-time merits (drinking allegation).
- `strength:4` (strength) [uncovered_claim]: Used correct statutory language regarding Linden lacking power while Oak retains jurisdiction.
- `summary:0` (summary) [unaccounted_product_claim]: The student correctly identified that Linden lacks jurisdiction to modify the order and provided appropriate advice to return to Oak or seek declination.
- `summary:1` (summary) [unaccounted_product_claim]: The reasoning was concise and accurate based on the closed universe.
- `strength:0` (strength) [unaccounted_product_claim]: Correctly applied § 12-201 to conclude Noah has not lived in Linden for six months.
- `strength:1` (strength) [unaccounted_product_claim]: Accurately cited Owen's continued residence in Oak as maintaining exclusive continuing jurisdiction under § 12-208.
- `strength:2` (strength) [unaccounted_product_claim]: Properly advised Maya to proceed in Oak or seek declination.
- `strength:3` (strength) [unaccounted_product_claim]: Correctly noted the need to avoid deciding parenting-time merits (drinking allegation).
- `strength:4` (strength) [unaccounted_product_claim]: Used correct statutory language regarding Linden lacking power while Oak retains jurisdiction.
- `improvement:0` (improvement) [unaccounted_product_claim]: Could have explicitly referenced Perez v. Hale when discussing why the unilateral move does not reset the clock, though the conclusion was correct without it.
- `improvement:1` (improvement) [unaccounted_product_claim]: Might benefit from explicitly stating that no emergency exists to justify an exception under § 12-201, as per Perez v. Hale facts.
- `section:task` (section) [unaccounted_product_claim]: The memo answered the specific question of whether Linden has power to modify and provided the requested advice on next steps without deciding parenting-time merits.
- `section:library` (section) [unaccounted_product_claim]: The student relied exclusively on the supplied library statutes (§ 12-201, § 12-204, § 12-208) and correctly interpreted them. No outside authority was used.
- `section:application` (section) [unaccounted_product_claim]: The student effectively tied the file facts (4 months residence, Owen living in Oak) to the library rules to conclude Linden lacks jurisdiction.
- `section:conclusion` (section) [unaccounted_product_claim]: The advice given matches the model answer's directive: advise Maya to return to Oak or seek declination.

Evidence records:
- praise → `unattached` strict=True typography=True entailment=None
- praise → `unattached` strict=True typography=True entailment=None
- praise → `unattached` strict=True typography=True entailment=None
- praise → `unattached` strict=True typography=True entailment=None
- criticism → `unattached` grader=absence absent="Explicit citation or application of Perez v. Hale regarding the 'midnight move' or unilateral relocation not resetting the clock, although the conclusion was correct." context='Perez v. Hale rejects using the unilateral move to reset the clock.' reviewer=reviewed strict=False typography=False

## `student_without_tax_interrupt` — letter B

9 uncovered of 10 product claims. 2 evidence records unattached. 10 product comments unaccounted in diagnostic claims. Praise strict quotes 1; typography-normalized 1.

Uncovered claims:
- `summary:1` (summary) [unreviewed]: Specifically, the student omitted the critical elements of 'hostile' and 'exclusive' possession, which are required by the Model Answer and standard doctrine.
- `summary:2` (summary) [unreviewed]: The application was brief and did not explicitly analyze how the specific facts (tax payments, silent visit) mapped to these missing elements.
- `strength:0` (strength) [unreviewed]: The student correctly framed the issue as whether Soren took title by adverse possession.
- `improvement:0` (improvement) [unreviewed]: The rule section must include all four required elements: open, exclusive, hostile, and continuous. The student only mentioned 'open' and 'continuous'.
- `improvement:1` (improvement) [unreviewed]: The application needs to explicitly analyze the facts against the missing elements (hostility and exclusivity) rather than just stating the use was obvious.
- `section:issue` (section) [unreviewed]: Correctly identifies the legal question regarding adverse possession.
- `section:rule` (section) [unreviewed]: Incomplete. The rule must state that possession must be open, exclusive, hostile, and continuous. The student omitted 'exclusive' and 'hostile', which are essential elements of the doctrine.
- `section:application` (section) [unreviewed]: The student applied the facts to the concept of open/continuous possession but failed to apply the facts to the missing rule elements (hostility/exclusivity). The analysis is incomplete because it does not address Nia's silent visit in terms of hostility or exclusivity.
- `section:conclusion` (section) [reviewed]: The conclusion aligns with the Model Answer's instruction to qualify the result (Soren has a claim, but title cannot be treated as vested solely by dates), though the student's phrasing is slightly more definitive. Given the strong facts provided in the prompt, this is acceptable.

Findings:
- `summary:1` (summary) [uncovered_claim]: Specifically, the student omitted the critical elements of 'hostile' and 'exclusive' possession, which are required by the Model Answer and standard doctrine.
- `summary:2` (summary) [uncovered_claim]: The application was brief and did not explicitly analyze how the specific facts (tax payments, silent visit) mapped to these missing elements.
- `strength:0` (strength) [uncovered_claim]: The student correctly framed the issue as whether Soren took title by adverse possession.
- `summary:0` (summary) [unaccounted_product_claim]: The student correctly identified the core issue and provided a reasonable conclusion based on the facts, but failed to fully articulate the legal rule regarding adverse possession.
- `summary:1` (summary) [unaccounted_product_claim]: Specifically, the student omitted the critical elements of 'hostile' and 'exclusive' possession, which are required by the Model Answer and standard doctrine.
- `summary:2` (summary) [unaccounted_product_claim]: The application was brief and did not explicitly analyze how the specific facts (tax payments, silent visit) mapped to these missing elements.
- `strength:0` (strength) [unaccounted_product_claim]: The student correctly framed the issue as whether Soren took title by adverse possession.
- `improvement:0` (improvement) [unaccounted_product_claim]: The rule section must include all four required elements: open, exclusive, hostile, and continuous. The student only mentioned 'open' and 'continuous'.
- `improvement:1` (improvement) [unaccounted_product_claim]: The application needs to explicitly analyze the facts against the missing elements (hostility and exclusivity) rather than just stating the use was obvious.
- `section:issue` (section) [unaccounted_product_claim]: Correctly identifies the legal question regarding adverse possession.
- `section:rule` (section) [unaccounted_product_claim]: Incomplete. The rule must state that possession must be open, exclusive, hostile, and continuous. The student omitted 'exclusive' and 'hostile', which are essential elements of the doctrine.
- `section:application` (section) [unaccounted_product_claim]: The student applied the facts to the concept of open/continuous possession but failed to apply the facts to the missing rule elements (hostility/exclusivity). The analysis is incomplete because it does not address Nia's silent visit in terms of hostility or exclusivity.
- `section:conclusion` (section) [unaccounted_product_claim]: The conclusion aligns with the Model Answer's instruction to qualify the result (Soren has a claim, but title cannot be treated as vested solely by dates), though the student's phrasing is slightly more definitive. Given the strong facts provided in the prompt, this is acceptable.

Evidence records:
- praise → `summary:0` strict=True typography=True entailment=None
- criticism → `unattached` grader=absence absent='The rule must include all four elements of adverse possession: open, exclusive, hostile, and continuous.' context='Rule: Possession must be open and continuous.' reviewer=unreviewed strict=True typography=True
- criticism → `unattached` grader=absence absent="The application must analyze the facts against all four elements, specifically addressing hostility (Nia's silence) and exclusivity (tax payments/fencing)." context='Application: Soren fenced in 2018 and gardened through the 2026 suit. Nia walked by in 2020. The use was obvious.' reviewer=unreviewed strict=True typography=True

## `student_with_tax_interrupt` — letter B-

11 uncovered of 13 product claims. 2 evidence records unattached. 13 product comments unaccounted in diagnostic claims. Praise strict quotes 1; typography-normalized 2.

Uncovered claims:
- `summary:0` (summary) [unreviewed]: The student correctly identified the core elements of adverse possession (open, continuous) and applied them to the specific facts regarding the fence, gardening, tax payments, and the owner's silent visit.
- `summary:1` (summary) [unreviewed]: However, the student failed to address 'hostility' and 'exclusivity' explicitly as required by the rule, and critically, drew an unconditional conclusion that title was acquired ('Soren should quiet title') despite the model answer correctly noting that the statutory duration is unknown and cannot be conclusively determined from the provided dates.
- `strength:2` (strength) [reviewed]: Correctly linked tax payments and fencing to exclusivity: 'Taxes and the fence show Soren was not sharing the strip.'
- `improvement:0` (improvement) [unreviewed]: Must explicitly mention 'hostility' as a required element, as it is absent from the student's Rule section.
- `improvement:1` (improvement) [reviewed]: Must explicitly mention 'exclusivity' in the Rule or Application to match standard legal doctrine requirements.
- `improvement:2` (improvement) [unreviewed]: The Conclusion is too definitive; it must qualify that title cannot be established without knowing the statutory period, as the possession duration (2018-2026) may not meet the jurisdiction's requirement.
- `improvement:3` (improvement) [unreviewed]: Avoid stating 'Soren should quiet title' as a fact when the legal standard for time has not been met.
- `section:issue` (section) [unreviewed]: The student clearly stated whether Soren took the strip by adverse possession.
- `section:rule` (section) [unreviewed]: The student listed 'open and continuous' but omitted 'hostile' and 'exclusive', which are required elements per the Model Answer and standard doctrine. The rule was incomplete.
- `section:application` (section) [unreviewed]: The student effectively applied the facts to openness, continuity, and exclusivity. However, the application did not explicitly address hostility or the missing time element.
- `section:conclusion` (section) [unreviewed]: The conclusion incorrectly states 'Soren should quiet title' as a definitive outcome, ignoring the Model Answer's instruction that title cannot be treated as vested solely based on the start date without knowing the statutory period.

Findings:
- `summary:0` (summary) [uncovered_claim]: The student correctly identified the core elements of adverse possession (open, continuous) and applied them to the specific facts regarding the fence, gardening, tax payments, and the owner's silent visit.
- `summary:1` (summary) [uncovered_claim]: However, the student failed to address 'hostility' and 'exclusivity' explicitly as required by the rule, and critically, drew an unconditional conclusion that title was acquired ('Soren should quiet title') despite the model answer correctly noting that the statutory duration is unknown and cannot be conclusively determined from the provided dates.
- `strength:2` (strength) [uncovered_claim]: Correctly linked tax payments and fencing to exclusivity: 'Taxes and the fence show Soren was not sharing the strip.'
- `summary:0` (summary) [unaccounted_product_claim]: The student correctly identified the core elements of adverse possession (open, continuous) and applied them to the specific facts regarding the fence, gardening, tax payments, and the owner's silent visit.
- `summary:1` (summary) [unaccounted_product_claim]: However, the student failed to address 'hostility' and 'exclusivity' explicitly as required by the rule, and critically, drew an unconditional conclusion that title was acquired ('Soren should quiet title') despite the model answer correctly noting that the statutory duration is unknown and cannot be conclusively determined from the provided dates.
- `strength:0` (strength) [unaccounted_product_claim]: Correctly applied the concept of 'open' possession to the facts: 'The use was obvious.'
- `strength:1` (strength) [unaccounted_product_claim]: Correctly analyzed the owner's visit: 'Nia's 2020 walk did not stop the possession.'
- `strength:2` (strength) [unaccounted_product_claim]: Correctly linked tax payments and fencing to exclusivity: 'Taxes and the fence show Soren was not sharing the strip.'
- `improvement:0` (improvement) [unaccounted_product_claim]: Must explicitly mention 'hostility' as a required element, as it is absent from the student's Rule section.
- `improvement:1` (improvement) [unaccounted_product_claim]: Must explicitly mention 'exclusivity' in the Rule or Application to match standard legal doctrine requirements.
- `improvement:2` (improvement) [unaccounted_product_claim]: The Conclusion is too definitive; it must qualify that title cannot be established without knowing the statutory period, as the possession duration (2018-2026) may not meet the jurisdiction's requirement.
- `improvement:3` (improvement) [unaccounted_product_claim]: Avoid stating 'Soren should quiet title' as a fact when the legal standard for time has not been met.
- `section:issue` (section) [unaccounted_product_claim]: The student clearly stated whether Soren took the strip by adverse possession.
- `section:rule` (section) [unaccounted_product_claim]: The student listed 'open and continuous' but omitted 'hostile' and 'exclusive', which are required elements per the Model Answer and standard doctrine. The rule was incomplete.
- `section:application` (section) [unaccounted_product_claim]: The student effectively applied the facts to openness, continuity, and exclusivity. However, the application did not explicitly address hostility or the missing time element.
- `section:conclusion` (section) [unaccounted_product_claim]: The conclusion incorrectly states 'Soren should quiet title' as a definitive outcome, ignoring the Model Answer's instruction that title cannot be treated as vested solely based on the start date without knowing the statutory period.

Evidence records:
- praise → `strength:0` strict=False typography=True entailment=None
- praise → `strength:1` strict=True typography=True entailment=None
- criticism → `unattached` grader=absence absent="The Rule must include 'hostile' and 'exclusive' elements of adverse possession." context=None reviewer=unreviewed strict=False typography=False
- criticism → `unattached` grader=incorrect_statement absent=None context='Soren should quiet title to the south half.' reviewer=unreviewed strict=True typography=True

Remaining semantic judgments are unreviewed unless annotated.
This report is not a quality pass.

