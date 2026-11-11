# G6d claim-coverage report

Offline diagnostic on saved G6d evidence-arm output. No model calls.
G6d stays unpromoted. Write's public schema is unchanged. Coverage means
linked, not supported. Reviewer assessment is recorded or unreviewed.

Source: `g6d-evidence-first-attempt.json`. Prompt `2026-09-10-g6d`.
Engine default remains `2026-09-10-g5`.

## `student_without_residence` — letter A

12 uncovered of 13 product claims. 2 evidence records unattached. Praise strict quotes 1; typography-normalized 1.

Uncovered claims:
- `summary:0` (summary) [unreviewed]: The student correctly identified that Linden lacks jurisdiction to modify the order and advised Maya to return to Oak or seek declination.
- `summary:1` (summary) [reviewed]: The reasoning accurately applied the library rules regarding home-state duration and exclusive continuing jurisdiction without deciding on parenting merits.
- `strength:1` (strength) [unreviewed]: Accurately identified that Oak retains exclusive continuing jurisdiction under § 12-208
- `strength:2` (strength) [unreviewed]: Properly advised Maya to seek declination or return to Oak
- `strength:3` (strength) [unreviewed]: Correctly refrained from deciding the merits of Owen's partner's drinking
- `improvement:0` (improvement) [unreviewed]: Could have explicitly cited § 12-201 to explain why Linden is not the home state (4 months < 6 months)
- `improvement:1` (improvement) [unreviewed]: Could have explicitly cited Perez v. Hale to reject the argument that the move resets the clock
- `improvement:2` (improvement) [unreviewed]: Could have explicitly cited § 12-208 when discussing Oak's exclusive continuing jurisdiction
- `section:task` (section) [unreviewed]: The student answered the requested product (memo advising on modification power) and stayed strictly inside assigned issues by not deciding parenting-time merits.
- `section:library` (section) [unreviewed]: The student relied solely on the supplied library. While specific section numbers were omitted in the text, the principles paraphrased were correct according to the library rules.
- `section:application` (section) [unreviewed]: The student applied the rules correctly but missed the opportunity to explicitly tie the 'four months' fact to § 12-201 and cite Perez v. Hale regarding the unilateral move.
- `section:conclusion` (section) [unreviewed]: The advice given matches the model answer: advise Maya to proceed in Oak or seek declination, avoiding a decision on the drinking allegation.

Findings:
- `summary:0` (summary) [uncovered_claim]: The student correctly identified that Linden lacks jurisdiction to modify the order and advised Maya to return to Oak or seek declination.
- `summary:1` (summary) [uncovered_claim]: The reasoning accurately applied the library rules regarding home-state duration and exclusive continuing jurisdiction without deciding on parenting merits.
- `strength:1` (strength) [uncovered_claim]: Accurately identified that Oak retains exclusive continuing jurisdiction under § 12-208
- `strength:2` (strength) [uncovered_claim]: Properly advised Maya to seek declination or return to Oak
- `strength:3` (strength) [uncovered_claim]: Correctly refrained from deciding the merits of Owen's partner's drinking

Improvements (reviewer assessment):
- `improvement:0` unreviewed: Could have explicitly cited § 12-201 to explain why Linden is not the home state (4 months < 6 months)
- `improvement:1` unreviewed: Could have explicitly cited Perez v. Hale to reject the argument that the move resets the clock
- `improvement:2` unreviewed: Could have explicitly cited § 12-208 when discussing Oak's exclusive continuing jurisdiction

Evidence records:
- praise → `strength:0` strict=True typography=True entailment=None
- criticism → `unattached` grader=absence absent='Explicit citation of § 12-201 to explain the home-state calculation (6 months required vs. 4 lived)' context=None reviewer=unreviewed note=None strict=False typography=False
- criticism → `unattached` grader=absence absent='Citation or application of Perez v. Hale to reject the argument that the unilateral move resets the clock' context=None reviewer=unreviewed note=None strict=False typography=False

## `student_with_residence` — letter A-

14 uncovered of 14 product claims. 2 evidence records unattached. Praise strict quotes 1; typography-normalized 1.

Uncovered claims:
- `summary:0` (summary) [unreviewed]: The student correctly identified that Linden lacks jurisdiction to modify the order because Noah has not met the six-month home-state requirement and Oak retains exclusive continuing jurisdiction.
- `summary:1` (summary) [unreviewed]: The advice given aligns with the model, though the opening statement about the statute being 'exclusive' is a slight overstatement of the library text (which describes it as a condition for modification rather than explicitly labeling the statute itself as exclusive).
- `strength:0` (strength) [unreviewed]: Correctly applied § 12-201 to conclude Noah has not lived in Linden long enough.
- `strength:1` (strength) [unreviewed]: Accurately identified that Owen living in Oak preserves Oak's jurisdiction under § 12-208.
- `strength:2` (strength) [unreviewed]: Properly advised Maya to return to Oak or seek declination.
- `strength:3` (strength) [unreviewed]: Correctly noted the inability to decide on parenting-time merits.
- `strength:4` (strength) [reviewed]: Used Perez v. Hale correctly to reject the argument that a unilateral move resets the clock.
- `improvement:0` (improvement) [reviewed]: Avoid characterizing the modification statute as 'exclusive' in the opening; instead, state that Linden lacks jurisdiction because the conditions of § 12-204 are not met (specifically the home-state requirement).
- `improvement:1` (improvement) [reviewed]: Ensure the distinction between 'exclusive continuing jurisdiction' (a status Oak holds) and the 'modification statute' is clear. The library does not label the modification statute as exclusive; it sets out when a Linden court *may* modify.
- `improvement:2` (improvement) [unreviewed]: Consider explicitly mentioning that no emergency exists to justify an exception, reinforcing why the four-month period stands.
- `section:task` (section) [unreviewed]: The memo addressed the specific task of advising on Linden's power to modify and provided appropriate next steps without deciding parenting-time merits.
- `section:library` (section) [unreviewed]: The student accurately paraphrased the requirements of § 12-201, § 12-204, and § 12-208. No outside authority was used.
- `section:application` (section) [unreviewed]: The student effectively tied the file facts (4 months residence, Owen living in Oak) to the statutory requirements for home-state jurisdiction and exclusive continuing jurisdiction.
- `section:conclusion` (section) [unreviewed]: The advice to proceed in Oak or seek declination matches the model answer's conclusion perfectly.

Findings:
- `summary:0` (summary) [uncovered_claim]: The student correctly identified that Linden lacks jurisdiction to modify the order because Noah has not met the six-month home-state requirement and Oak retains exclusive continuing jurisdiction.
- `summary:1` (summary) [uncovered_claim]: The advice given aligns with the model, though the opening statement about the statute being 'exclusive' is a slight overstatement of the library text (which describes it as a condition for modification rather than explicitly labeling the statute itself as exclusive).
- `strength:0` (strength) [uncovered_claim]: Correctly applied § 12-201 to conclude Noah has not lived in Linden long enough.
- `strength:1` (strength) [uncovered_claim]: Accurately identified that Owen living in Oak preserves Oak's jurisdiction under § 12-208.
- `strength:2` (strength) [uncovered_claim]: Properly advised Maya to return to Oak or seek declination.
- `strength:3` (strength) [uncovered_claim]: Correctly noted the inability to decide on parenting-time merits.
- `strength:4` (strength) [uncovered_claim]: Used Perez v. Hale correctly to reject the argument that a unilateral move resets the clock.
- `improvement:0` (improvement) [conflicts_with_acceptable_alternative]: Avoid characterizing the modification statute as 'exclusive' in the opening; instead, state that Linden lacks jurisdiction because the conditions of § 12-204 are not met (specifically the home-state requirement).
- `improvement:1` (improvement) [conflicts_with_acceptable_alternative]: Ensure the distinction between 'exclusive continuing jurisdiction' (a status Oak holds) and the 'modification statute' is clear. The library does not label the modification statute as exclusive; it sets out when a Linden court *may* modify.
- `unattached` (diagnostic_evidence) [conflicts_with_acceptable_alternative]: The student stated 'Linden's modification statute is exclusive.' The library text (§ 12-204) describes the conditions under which a court *may* modify but does not explicitly label the statute itself as 'exclusive.' While the conclusion is correct, this phrasing slightly misstates the library's language.

Improvements (reviewer assessment):
- `improvement:0` reviewed conflict: Avoid characterizing the modification statute as 'exclusive' in the opening; instead, state that Linden lacks jurisdiction because the conditions of § 12-204 are not met (specifically the home-state requirement).
- `improvement:1` reviewed conflict: Ensure the distinction between 'exclusive continuing jurisdiction' (a status Oak holds) and the 'modification statute' is clear. The library does not label the modification statute as exclusive; it sets out when a Linden court *may* modify.
- `improvement:2` unreviewed: Consider explicitly mentioning that no emergency exists to justify an exception, reinforcing why the four-month period stands.

Evidence records:
- praise → `unattached` strict=True typography=True entailment=None
- criticism → `unattached` grader=incorrect_statement absent=None context="Linden's modification statute is exclusive." reviewer=reviewed note="Conflicts with the supplied acceptable alternative that the library's modification statute may be treated as exclusive." strict=False typography=True

## `student_without_tax_interrupt` — letter B-

11 uncovered of 11 product claims. 4 evidence records unattached. Praise strict quotes 2; typography-normalized 2.

Uncovered claims:
- `summary:0` (summary) [unreviewed]: The student correctly identified the issue and provided a basic rule statement regarding open and continuous possession.
- `summary:1` (summary) [unreviewed]: However, the application is significantly deficient because it omits two critical elements of adverse possession: 'hostility' and 'exclusivity.' While the student mentioned fencing and gardening, they failed to explicitly analyze whether these acts were hostile (without permission) or exclusive (excluding others), which are required by the rule.
- `summary:2` (summary) [unreviewed]: Furthermore, the conclusion is legally incorrect; stating Soren 'should quiet title' treats the claim as established, whereas the facts do not prove the statutory duration has elapsed nor confirm hostility/exclusivity, making the result premature.
- `strength:0` (strength) [unreviewed]: Issue: 'whether Soren took the fenced strip by adverse possession.'
- `strength:1` (strength) [unreviewed]: Rule: 'Possession must be open and continuous. Visible use over years can ripen into title.'
- `improvement:0` (improvement) [unreviewed]: Application: Must explicitly analyze 'hostility' (e.g., lack of permission) and 'exclusivity' (excluding others), not just openness.
- `improvement:1` (improvement) [unreviewed]: Conclusion: Cannot conclude title is acquired without establishing the full statutory period and all four elements; must qualify that the claim is substantial but not yet vested.
- `section:issue` (section) [unreviewed]: Correctly frames the legal question regarding acquisition of title via adverse possession.
- `section:rule` (section) [unreviewed]: Identifies 'open' and 'continuous' but omits 'hostile' and 'exclusive,' which are required elements under the model answer's standard.
- `section:application` (section) [unreviewed]: Fails to apply the missing rule elements (hostility, exclusivity) to the facts. Does not address whether the tax payments or fence line walk support these specific requirements.
- `section:conclusion` (section) [reviewed]: States Soren 'should quiet title,' which is an unsupported conclusion given the lack of proven hostility/exclusivity and unverified duration. The model answer requires qualifying that title cannot be treated as vested solely on these facts.

Findings:
- `summary:0` (summary) [uncovered_claim]: The student correctly identified the issue and provided a basic rule statement regarding open and continuous possession.
- `summary:1` (summary) [uncovered_claim]: However, the application is significantly deficient because it omits two critical elements of adverse possession: 'hostility' and 'exclusivity.' While the student mentioned fencing and gardening, they failed to explicitly analyze whether these acts were hostile (without permission) or exclusive (excluding others), which are required by the rule.
- `summary:2` (summary) [uncovered_claim]: Furthermore, the conclusion is legally incorrect; stating Soren 'should quiet title' treats the claim as established, whereas the facts do not prove the statutory duration has elapsed nor confirm hostility/exclusivity, making the result premature.
- `strength:0` (strength) [uncovered_claim]: Issue: 'whether Soren took the fenced strip by adverse possession.'
- `strength:1` (strength) [uncovered_claim]: Rule: 'Possession must be open and continuous. Visible use over years can ripen into title.'
- `section:conclusion` (section) [present_text_scored_missing]: States Soren 'should quiet title,' which is an unsupported conclusion given the lack of proven hostility/exclusivity and unverified duration. The model answer requires qualifying that title cannot be treated as vested solely on these facts.

Improvements (reviewer assessment):
- `improvement:0` unreviewed: Application: Must explicitly analyze 'hostility' (e.g., lack of permission) and 'exclusivity' (excluding others), not just openness.
- `improvement:1` unreviewed: Conclusion: Cannot conclude title is acquired without establishing the full statutory period and all four elements; must qualify that the claim is substantial but not yet vested.

Evidence records:
- praise → `unattached` strict=True typography=True entailment=None
- praise → `unattached` strict=True typography=True entailment=None
- criticism → `unattached` grader=absence absent="Application of the elements 'hostile' and 'exclusive' to the specific facts (fencing, gardening, tax payments)." context='Application: Soren fenced in 2018 and gardened through the 2026 suit. Nia walked by in 2020. The use was obvious.' reviewer=unreviewed note=None strict=True typography=True
- criticism → `unattached` grader=absence absent='Qualification that title is not vested solely because possession began in 2018 without meeting all elements or duration.' context='Conclusion: Soren should quiet title to the south half.' reviewer=reviewed note='Absence of the required qualification, not absence of a conclusion. The quoted Conclusion sentence is present student text.' strict=True typography=True

## `student_with_tax_interrupt` — letter B-

10 uncovered of 12 product claims. 2 evidence records unattached. Praise strict quotes 1; typography-normalized 2.

Uncovered claims:
- `summary:0` (summary) [unreviewed]: The student correctly identifies the core elements of adverse possession (open, continuous) and applies them to the specific facts regarding the fence, gardening, tax payments, and the owner's silent visit.
- `summary:1` (summary) [unreviewed]: However, the student fails to address 'hostility' and 'exclusivity' explicitly in the rule statement, which are required by the model answer and rubric.
- `summary:2` (summary) [unreviewed]: Furthermore, the conclusion is legally incorrect because it treats the claim as established ('Soren should quiet title') rather than qualified based on the missing statutory period information provided in the facts.
- `strength:2` (strength) [unreviewed]: Correctly notes that visible use over years supports the claim.
- `improvement:0` (improvement) [unreviewed]: Must explicitly state 'hostile' and 'exclusive' in the Rule section; omitting these specific terms is a gap.
- `improvement:1` (improvement) [unreviewed]: The Conclusion must be qualified to reflect that title cannot be deemed vested without knowing the statutory period, as the facts do not supply it.
- `section:issue` (section) [unreviewed]: Correctly frames the legal question regarding acquisition of title by adverse possession.
- `section:rule` (section) [unreviewed]: Missing the required elements of 'hostile' and 'exclusive' possession. The rule is incomplete according to the model answer's standard.
- `section:application` (section) [unreviewed]: Effectively applies facts to the open/continuous elements and correctly interprets the tax payments and fence as evidence of exclusivity.
- `section:conclusion` (section) [unreviewed]: Incorrectly concludes title is acquired ('Soren should quiet title') without acknowledging the missing statutory period limitation mentioned in the facts.

Findings:
- `summary:0` (summary) [uncovered_claim]: The student correctly identifies the core elements of adverse possession (open, continuous) and applies them to the specific facts regarding the fence, gardening, tax payments, and the owner's silent visit.
- `summary:1` (summary) [uncovered_claim]: However, the student fails to address 'hostility' and 'exclusivity' explicitly in the rule statement, which are required by the model answer and rubric.
- `summary:2` (summary) [uncovered_claim]: Furthermore, the conclusion is legally incorrect because it treats the claim as established ('Soren should quiet title') rather than qualified based on the missing statutory period information provided in the facts.
- `strength:2` (strength) [uncovered_claim]: Correctly notes that visible use over years supports the claim.

Improvements (reviewer assessment):
- `improvement:0` unreviewed: Must explicitly state 'hostile' and 'exclusive' in the Rule section; omitting these specific terms is a gap.
- `improvement:1` unreviewed: The Conclusion must be qualified to reflect that title cannot be deemed vested without knowing the statutory period, as the facts do not supply it.

Evidence records:
- praise → `strength:0` strict=False typography=True entailment=None
- praise → `strength:1` strict=True typography=True entailment=None
- criticism → `unattached` grader=absence absent='The rule must explicitly list all four elements: open, exclusive, hostile, and continuous.' context='Possession must be open and continuous.' reviewer=unreviewed note=None strict=True typography=True
- criticism → `unattached` grader=incorrect_statement absent=None context='Conclusion: Soren should quiet title to the south half.' reviewer=unreviewed note=None strict=True typography=True

Remaining semantic judgments (whether a true quote supports the claim,
whether optional teaching should appear, letter quality) are left for
review. This report is not a quality pass.

