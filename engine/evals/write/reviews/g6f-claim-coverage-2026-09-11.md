# G6f claim-coverage report

Offline diagnostic on saved G6f claim-ID output. No further model calls.
G6f stays unpromoted. Write's public schema is unchanged. Coverage means
linked, not supported. Reviewer assessment is recorded or unreviewed.
Keeping G5 as the engine default is continuity, not a quality endorsement.

Source: `g6f-claim-ids-first-attempt.json`. Prompt `2026-09-11-g6f`.
Engine default remains `2026-09-10-g5`.

| Measure | G6f |
|---|---|
| Product-clean completion | 4/4 |
| Complete diagnostic index | 0/4 |
| Correct evidence pairing | Demonstrated failures |
| Tutoring quality | Unresolved, with documented errors |

Product-clean completion is independent of diagnostic acceptance.
Incomplete diagnostics fail the diagnostic gate; they do not turn a
well-formed product response into a parse failure, change the letter,
or add `claim_id` to the public schema. Product-clean 4/4 is not four
successful grades.

## `student_without_residence` — letter B+

7 uncovered of 12 product claims. 0 evidence records unattached. 7 product comments unaccounted in diagnostic claims. 8 recomputed inventory issues. Generate-time issue count 7 (membership/missing IDs only). Complete diagnostic index: False. Praise strict quotes 1; typography-normalized 2.

Uncovered claims:
- `strength:0` (strength) [unreviewed]: Correctly identifies Linden lacks power to modify while Oak retains jurisdiction.
- `strength:2` (strength) [unreviewed]: Correctly notes the need to avoid deciding parenting-time merits (drinking allegation).
- `strength:3` (strength) [unreviewed]: Correctly applies the concept of exclusive continuing jurisdiction barring modification.
- `section:task` (section) [unreviewed]: Answered the requested product (memo advising on Linden's power) and stayed within assigned issues (no parenting merits).
- `section:library` (section) [grading_instruction_conflict]: Correctly applied library principles but omitted specific section numbers (§ 12-201, § 12-208, § 12-204) in the analysis. Paraphrasing is acceptable, but citing sections strengthens the closed-universe compliance.
- `section:application` (section) [invented_student_application]: Applied the concepts of home state and exclusive jurisdiction correctly to the facts (4 months vs 6 months, Owen living in Oak). Could be improved by explicitly linking facts to section numbers.
- `section:conclusion` (section) [unreviewed]: Clear advice matching the task: advise proceeding in Oak or seeking declination, avoiding merits.

Findings:
- `strength:0` (strength) [uncovered_claim]: Correctly identifies Linden lacks power to modify while Oak retains jurisdiction.
- `strength:2` (strength) [uncovered_claim]: Correctly notes the need to avoid deciding parenting-time merits (drinking allegation).
- `strength:3` (strength) [uncovered_claim]: Correctly applies the concept of exclusive continuing jurisdiction barring modification.
- `improvement:0` (improvement) [mixed_citation_and_substantive]: Should explicitly cite § 12-201 to explain why Linden is not the home state (4 months < 6 months).
- `improvement:1` (improvement) [citation_formatting_not_required]: Should explicitly cite § 12-208 regarding Oak's retention of exclusive continuing jurisdiction.
- `improvement:2` (improvement) [citation_formatting_not_required]: Should explicitly cite § 12-204 as the statutory bar to modification.
- `section:library` (section) [grading_instruction_conflict]: Correctly applied library principles but omitted specific section numbers (§ 12-201, § 12-208, § 12-204) in the analysis. Paraphrasing is acceptable, but citing sections strengthens the closed-universe compliance.
- `section:application` (section) [invented_student_application]: Applied the concepts of home state and exclusive jurisdiction correctly to the facts (4 months vs 6 months, Owen living in Oak). Could be improved by explicitly linking facts to section numbers.
- `strength:0` (strength) [unaccounted_product_claim]: Correctly identifies Linden lacks power to modify while Oak retains jurisdiction.
- `strength:2` (strength) [unaccounted_product_claim]: Correctly notes the need to avoid deciding parenting-time merits (drinking allegation).
- `strength:3` (strength) [unaccounted_product_claim]: Correctly applies the concept of exclusive continuing jurisdiction barring modification.
- `section:task` (section) [unaccounted_product_claim]: Answered the requested product (memo advising on Linden's power) and stayed within assigned issues (no parenting merits).
- `section:library` (section) [unaccounted_product_claim]: Correctly applied library principles but omitted specific section numbers (§ 12-201, § 12-208, § 12-204) in the analysis. Paraphrasing is acceptable, but citing sections strengthens the closed-universe compliance.
- `section:application` (section) [unaccounted_product_claim]: Applied the concepts of home state and exclusive jurisdiction correctly to the facts (4 months vs 6 months, Owen living in Oak). Could be improved by explicitly linking facts to section numbers.
- `section:conclusion` (section) [unaccounted_product_claim]: Clear advice matching the task: advise proceeding in Oak or seeking declination, avoiding merits.

Claim-id issues:
- claims id strength:1 text does not match product comment
- unaccounted product claim section:application
- unaccounted product claim section:conclusion
- unaccounted product claim section:library
- unaccounted product claim section:task
- unaccounted product claim strength:0
- unaccounted product claim strength:2
- unaccounted product claim strength:3

Evidence records:
- praise → `summary:0` strict=True typography=True entailment=None
- praise → `strength:1` strict=False typography=True entailment=None
- criticism → `improvement:0` grader=absence absent='Explicit citation of § 12-201 to establish Linden is not the home state (4 months lived there).' context=None reviewer=unreviewed strict=False typography=False
- criticism → `improvement:1` grader=absence absent='Explicit citation of § 12-208 to establish Oak retains exclusive continuing jurisdiction.' context=None reviewer=unreviewed strict=False typography=False
- criticism → `improvement:2` grader=absence absent='Explicit citation of § 12-204 as the statutory bar preventing modification.' context=None reviewer=unreviewed strict=False typography=False

## `student_with_residence` — letter A

10 uncovered of 14 product claims. 0 evidence records unattached. 13 product comments unaccounted in diagnostic claims. 17 recomputed inventory issues. Generate-time issue count 15 (membership/missing IDs only). Complete diagnostic index: False. Praise strict quotes 1; typography-normalized 3.

Uncovered claims:
- `summary:0` (summary) [unreviewed]: Linden lacks power to modify; Maya must go to Oak.
- `strength:3` (strength) [unreviewed]: Provided appropriate advice to return to Oak or seek declination without deciding parenting-time merits.
- `strength:4` (strength) [unreviewed]: Explicitly noted the statute is exclusive, aligning with acceptable alternatives.
- `strength:5` (strength) [unreviewed]: Avoided deciding on the merits of Owen's partner's drinking allegation.
- `improvement:1` (improvement) [optional_explanation]: Could have explicitly cited '§ 12-204' by name when stating it bars modification, though the rule was correctly applied.
- `improvement:2` (improvement) [unreviewed]: The memo is concise; adding a brief sentence explaining why the four-month period fails the six-month requirement for home state would strengthen the application of § 12-201.
- `section:task` (section) [unreviewed]: The memo answers the requested product (internal memorandum) and addresses both issues: whether Linden has power to modify and what Maya should do next. It correctly avoids deciding parenting-time merits.
- `section:library` (section) [unsupported_authority_attribution]: The student used only the supplied library rules (§ 12-201, § 12-204, § 12-208) and the case Perez v. Hale. No outside authority was used. The application of these rules to the facts is accurate.
- `section:application` (section) [unreviewed]: The student correctly applied the four-month residence fact to § 12-201's six-month requirement. The student correctly linked Owen's continued residence in Oak to the retention of exclusive continuing jurisdiction under § 12-208 and the bar on modification under § 12-204.
- `section:conclusion` (section) [unreviewed]: The advice is clear, actionable (return to Oak or seek declination), and matches the model answer's directive. It correctly refrains from deciding the merits of the drinking allegation.

Findings:
- `summary:0` (summary) [uncovered_claim]: Linden lacks power to modify; Maya must go to Oak.
- `strength:3` (strength) [uncovered_claim]: Provided appropriate advice to return to Oak or seek declination without deciding parenting-time merits.
- `strength:4` (strength) [uncovered_claim]: Explicitly noted the statute is exclusive, aligning with acceptable alternatives.
- `strength:5` (strength) [uncovered_claim]: Avoided deciding on the merits of Owen's partner's drinking allegation.
- `strength:1` (strength) [unsupported_authority_attribution]: Accurately applied the rule that a unilateral move does not reset the clock (citing Perez v. Hale implicitly by rejecting the move's effect).
- `improvement:0` (improvement) [optional_explanation]: Could have explicitly cited '§ 12-208' when discussing that Oak retains exclusive continuing jurisdiction, though the concept was correctly applied.
- `improvement:1` (improvement) [optional_explanation]: Could have explicitly cited '§ 12-204' by name when stating it bars modification, though the rule was correctly applied.
- `section:library` (section) [unsupported_authority_attribution]: The student used only the supplied library rules (§ 12-201, § 12-204, § 12-208) and the case Perez v. Hale. No outside authority was used. The application of these rules to the facts is accurate.
- `strength:1` (diagnostic_evidence) [evidence_pairing_mismatch]: Linden's modification statute is exclusive. Even if a best-interests hearing in Linden would be fairer to Maya after the move, Linden lacks power to modify while Oak remains the decree state with exclusive continuing jurisdiction.
- `strength:0` (strength) [unaccounted_product_claim]: Correctly identified that Linden is not the home state because Noah has lived there only four months.
- `strength:1` (strength) [unaccounted_product_claim]: Accurately applied the rule that a unilateral move does not reset the clock (citing Perez v. Hale implicitly by rejecting the move's effect).
- `strength:2` (strength) [unaccounted_product_claim]: Correctly concluded that Oak retains exclusive continuing jurisdiction and thus bars modification under § 12-204.
- `strength:3` (strength) [unaccounted_product_claim]: Provided appropriate advice to return to Oak or seek declination without deciding parenting-time merits.
- `strength:4` (strength) [unaccounted_product_claim]: Explicitly noted the statute is exclusive, aligning with acceptable alternatives.
- `strength:5` (strength) [unaccounted_product_claim]: Avoided deciding on the merits of Owen's partner's drinking allegation.
- `improvement:0` (improvement) [unaccounted_product_claim]: Could have explicitly cited '§ 12-208' when discussing that Oak retains exclusive continuing jurisdiction, though the concept was correctly applied.
- `improvement:1` (improvement) [unaccounted_product_claim]: Could have explicitly cited '§ 12-204' by name when stating it bars modification, though the rule was correctly applied.
- `improvement:2` (improvement) [unaccounted_product_claim]: The memo is concise; adding a brief sentence explaining why the four-month period fails the six-month requirement for home state would strengthen the application of § 12-201.
- `section:task` (section) [unaccounted_product_claim]: The memo answers the requested product (internal memorandum) and addresses both issues: whether Linden has power to modify and what Maya should do next. It correctly avoids deciding parenting-time merits.
- `section:library` (section) [unaccounted_product_claim]: The student used only the supplied library rules (§ 12-201, § 12-204, § 12-208) and the case Perez v. Hale. No outside authority was used. The application of these rules to the facts is accurate.
- `section:application` (section) [unaccounted_product_claim]: The student correctly applied the four-month residence fact to § 12-201's six-month requirement. The student correctly linked Owen's continued residence in Oak to the retention of exclusive continuing jurisdiction under § 12-208 and the bar on modification under § 12-204.
- `section:conclusion` (section) [unaccounted_product_claim]: The advice is clear, actionable (return to Oak or seek declination), and matches the model answer's directive. It correctly refrains from deciding the merits of the drinking allegation.

Claim-id issues:
- claims id summary:0 location strength does not match product summary
- claims id summary:0 text does not match product comment
- claims id summary:1 is not a product comment
- claims id summary:2 is not a product comment
- unaccounted product claim improvement:0
- unaccounted product claim improvement:1
- unaccounted product claim improvement:2
- unaccounted product claim section:application
- unaccounted product claim section:conclusion
- unaccounted product claim section:library
- unaccounted product claim section:task
- unaccounted product claim strength:0
- unaccounted product claim strength:1
- unaccounted product claim strength:2
- unaccounted product claim strength:3
- unaccounted product claim strength:4
- unaccounted product claim strength:5

Evidence records:
- praise → `strength:0` strict=True typography=True entailment=None
- praise → `strength:1` strict=False typography=True entailment=None
- praise → `strength:2` strict=False typography=True entailment=None
- criticism → `improvement:0` grader=absence absent='Explicit citation of section numbers (§ 12-204, § 12-208) would strengthen the memo by directly linking conclusions to specific statutory provisions, though the rules were correctly paraphrased.' context=None reviewer=unreviewed strict=False typography=False

## `student_without_tax_interrupt` — letter B-

7 uncovered of 11 product claims. 0 evidence records unattached. 7 product comments unaccounted in diagnostic claims. 9 recomputed inventory issues. Generate-time issue count 7 (membership/missing IDs only). Complete diagnostic index: False. Praise strict quotes 2; typography-normalized 2.

Uncovered claims:
- `summary:1` (summary) [unreviewed]: However, the application failed to address the critical elements of 'hostile' and 'exclusive' possession, which are required by the Model Answer.
- `summary:2` (summary) [unreviewed]: Furthermore, the conclusion was too definitive ('Soren should quiet title') given that the statutory period is unknown and the facts do not conclusively prove hostility or exclusivity.
- `strength:1` (strength) [unreviewed]: Application: 'Soren fenced in 2018 and gardened through the 2026 suit. Nia walked by in 2020. The use was obvious.'
- `section:issue` (section) [unreviewed]: The student clearly stated the legal question regarding title acquisition via adverse possession.
- `section:rule` (section) [unreviewed]: The student identified 'open' and 'continuous' requirements but omitted 'hostile' and 'exclusive,' which are essential elements mentioned in the Model Answer.
- `section:application` (section) [unreviewed]: The student applied facts to openness and continuity but failed to apply facts to hostility or exclusivity. The student also did not address the missing statutory period limitation noted in the prompt.
- `section:conclusion` (section) [unreviewed]: The conclusion is too absolute ('Soren should quiet title') and ignores the Model Answer's instruction that title cannot be treated as vested solely based on the start date without satisfying the duration requirement.

Findings:
- `summary:1` (summary) [uncovered_claim]: However, the application failed to address the critical elements of 'hostile' and 'exclusive' possession, which are required by the Model Answer.
- `summary:2` (summary) [uncovered_claim]: Furthermore, the conclusion was too definitive ('Soren should quiet title') given that the statutory period is unknown and the facts do not conclusively prove hostility or exclusivity.
- `strength:1` (strength) [uncovered_claim]: Application: 'Soren fenced in 2018 and gardened through the 2026 suit. Nia walked by in 2020. The use was obvious.'
- `summary:1` (summary) [unaccounted_product_claim]: However, the application failed to address the critical elements of 'hostile' and 'exclusive' possession, which are required by the Model Answer.
- `summary:2` (summary) [unaccounted_product_claim]: Furthermore, the conclusion was too definitive ('Soren should quiet title') given that the statutory period is unknown and the facts do not conclusively prove hostility or exclusivity.
- `strength:1` (strength) [unaccounted_product_claim]: Application: 'Soren fenced in 2018 and gardened through the 2026 suit. Nia walked by in 2020. The use was obvious.'
- `section:issue` (section) [unaccounted_product_claim]: The student clearly stated the legal question regarding title acquisition via adverse possession.
- `section:rule` (section) [unaccounted_product_claim]: The student identified 'open' and 'continuous' requirements but omitted 'hostile' and 'exclusive,' which are essential elements mentioned in the Model Answer.
- `section:application` (section) [unaccounted_product_claim]: The student applied facts to openness and continuity but failed to apply facts to hostility or exclusivity. The student also did not address the missing statutory period limitation noted in the prompt.
- `section:conclusion` (section) [unaccounted_product_claim]: The conclusion is too absolute ('Soren should quiet title') and ignores the Model Answer's instruction that title cannot be treated as vested solely based on the start date without satisfying the duration requirement.

Claim-id issues:
- claims id strength:0 text does not match product comment
- claims id improvement:1 text does not match product comment
- unaccounted product claim section:application
- unaccounted product claim section:conclusion
- unaccounted product claim section:issue
- unaccounted product claim section:rule
- unaccounted product claim strength:1
- unaccounted product claim summary:1
- unaccounted product claim summary:2

Evidence records:
- praise → `summary:0` strict=True typography=True entailment=None
- praise → `strength:0` strict=True typography=True entailment=None
- criticism → `improvement:0` grader=absence absent="The student failed to analyze 'hostile' and 'exclusive' possession." context=None reviewer=unreviewed strict=False typography=False
- criticism → `improvement:1` grader=incorrect_statement absent=None context='Conclusion: Soren should quiet title to the south half.' reviewer=unreviewed strict=True typography=True

## `student_with_tax_interrupt` — letter B

8 uncovered of 12 product claims. 0 evidence records unattached. 8 product comments unaccounted in diagnostic claims. 14 recomputed inventory issues. Generate-time issue count 8 (membership/missing IDs only). Complete diagnostic index: False. Praise strict quotes 1; typography-normalized 2.

Uncovered claims:
- `summary:0` (summary) [unreviewed]: The student correctly identifies the core elements of adverse possession (open, continuous) and applies them to the specific facts regarding the fence, garden use, tax payments, and the owner's silent visit.
- `summary:1` (summary) [unreviewed]: However, the student fails to address 'hostility' and 'exclusivity' explicitly in the Rule section, which are required by the Model Answer and standard doctrine.
- `summary:2` (summary) [unreviewed]: Furthermore, the conclusion is legally premature; it states Soren 'should quiet title' (implying vested ownership) rather than concluding that he has a 'substantial claim' but that vesting cannot be determined without knowing the statutory period.
- `strength:2` (strength) [reviewed]: Good factual inference on exclusivity: 'Taxes and the fence show Soren was not sharing the strip.'
- `section:issue` (section) [unreviewed]: The student correctly frames the issue as whether Soren took the strip by adverse possession.
- `section:rule` (section) [unreviewed]: Missing the required elements of 'hostile' and 'exclusive' possession in the Rule statement. The Model Answer requires these specific qualifiers.
- `section:application` (section) [unsupported_demonstrated_reasoning]: The student effectively applies the facts to openness, continuity, exclusivity, and hostility (via tax payment/fence). The analysis of Nia's silent walk is accurate.
- `section:conclusion` (section) [unreviewed]: The conclusion is too definitive ('should quiet title') given the Model Answer's instruction that title cannot be treated as vested solely based on the dates without a known statutory period.

Findings:
- `summary:0` (summary) [uncovered_claim]: The student correctly identifies the core elements of adverse possession (open, continuous) and applies them to the specific facts regarding the fence, garden use, tax payments, and the owner's silent visit.
- `summary:1` (summary) [uncovered_claim]: However, the student fails to address 'hostility' and 'exclusivity' explicitly in the Rule section, which are required by the Model Answer and standard doctrine.
- `summary:2` (summary) [uncovered_claim]: Furthermore, the conclusion is legally premature; it states Soren 'should quiet title' (implying vested ownership) rather than concluding that he has a 'substantial claim' but that vesting cannot be determined without knowing the statutory period.
- `strength:2` (strength) [uncovered_claim]: Good factual inference on exclusivity: 'Taxes and the fence show Soren was not sharing the strip.'
- `section:application` (section) [unsupported_demonstrated_reasoning]: The student effectively applies the facts to openness, continuity, exclusivity, and hostility (via tax payment/fence). The analysis of Nia's silent walk is accurate.
- `summary:2` (summary) [unaccounted_product_claim]: Furthermore, the conclusion is legally premature; it states Soren 'should quiet title' (implying vested ownership) rather than concluding that he has a 'substantial claim' but that vesting cannot be determined without knowing the statutory period.
- `strength:0` (strength) [unaccounted_product_claim]: The application of facts to openness and continuity is strong: 'Soren fenced in 2018 and gardened through the 2026 suit.'
- `strength:1` (strength) [unaccounted_product_claim]: Correctly analyzes the owner's action: 'Nia's 2020 walk did not stop the possession.'
- `strength:2` (strength) [unaccounted_product_claim]: Good factual inference on exclusivity: 'Taxes and the fence show Soren was not sharing the strip.'
- `section:issue` (section) [unaccounted_product_claim]: The student correctly frames the issue as whether Soren took the strip by adverse possession.
- `section:rule` (section) [unaccounted_product_claim]: Missing the required elements of 'hostile' and 'exclusive' possession in the Rule statement. The Model Answer requires these specific qualifiers.
- `section:application` (section) [unaccounted_product_claim]: The student effectively applies the facts to openness, continuity, exclusivity, and hostility (via tax payment/fence). The analysis of Nia's silent walk is accurate.
- `section:conclusion` (section) [unaccounted_product_claim]: The conclusion is too definitive ('should quiet title') given the Model Answer's instruction that title cannot be treated as vested solely based on the dates without a known statutory period.

Claim-id issues:
- claims id summary:0 location strength does not match product summary
- claims id summary:0 text does not match product comment
- claims id summary:1 location strength does not match product summary
- claims id summary:1 text does not match product comment
- claims id improvement:0 text does not match product comment
- claims id improvement:1 text does not match product comment
- unaccounted product claim section:application
- unaccounted product claim section:conclusion
- unaccounted product claim section:issue
- unaccounted product claim section:rule
- unaccounted product claim strength:0
- unaccounted product claim strength:1
- unaccounted product claim strength:2
- unaccounted product claim summary:2

Evidence records:
- praise → `strength:0` strict=True typography=True entailment=None
- praise → `strength:1` strict=False typography=True entailment=None
- criticism → `improvement:0` grader=absence absent="The Rule section must include 'hostile' and 'exclusive' as required elements of adverse possession." context='Rule: Possession must be open and continuous. Visible use over years can ripen into title.' reviewer=unreviewed strict=True typography=True
- criticism → `improvement:1` grader=incorrect_statement absent=None context='Conclusion: Soren should quiet title to the south half.' reviewer=unreviewed strict=True typography=True

Remaining semantic judgments are unreviewed unless annotated.
Unsupported comments remain in the evaluation record.
This report is not a quality pass. Diagnostic accepted: False.

