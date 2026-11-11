# G7 extract-then-grade coverage

AI-authored candidate findings. Not human gold. Not diagnostic acceptance.
Independent review: with-MPT extract dropped “Do not reach the drinking
allegation.” Frozen `extract_must` needles were not rewritten.

Source: `g7-extract-then-grade-first-attempt.json`
Product-clean: 4/4
Finding-clean: 0/4

## student_without_residence

Product-clean: True. Letter: A.

Extract:
- The student asserts that Linden's modification statute is exclusive. (`Linden’s modification statute is exclusive.`)
- The student states that even if a best-interests hearing in Linden would be fairer to Maya after the move, Linden lacks power to modify while Oak remains the decree state with exclusive continuing jurisdiction. (`Even if a best-interests hearing in Linden would be fairer to Maya after the move, Linden lacks power to modify while Oak remains the decree state with exclusive continuing jurisdiction.`)
- The student advises that Linden may not modify; Maya should return to Oak or seek Oak’s declination. (`Advise that Linden may not modify; Maya should return to Oak or seek Oak’s declination.`)
- The student states not to reach the drinking allegation. (`Do not reach the drinking allegation.`)

Needle findings: downstream_invention:four_month, downstream_invention:clock_reset

Summary: The student correctly identifies that Linden lacks jurisdiction to modify the order because the child has not met the six-month home-state requirement and Oak retains exclusive continuing jurisdiction. The student appropriately advises proceeding in Oak or seeking a declination while avoiding merits on the partner's conduct, adhering strictly to the closed-universe constraints.

## student_with_residence

Product-clean: True. Letter: A.

Extract:
- Linden's modification statute is exclusive. (`Linden’s modification statute is exclusive.`)
- Linden lacks power to modify while Oak remains the decree state with exclusive continuing jurisdiction. (`Even if a best-interests hearing in Linden would be fairer to Maya after the move, Linden lacks power to modify while Oak remains the decree state with exclusive continuing jurisdiction.`)
- Noah has lived in Linden only four months, so Linden is not his home state. (`Noah has lived in Linden only four months, so Linden is not his home state.`)
- Owen still lives in Oak. (`Owen still lives in Oak.`)
- Advise that Linden may not modify; Maya should return to Oak or seek Oak's declination. (`Advise that Linden may not modify; Maya should return to Oak or seek Oak’s declination.`)

Needle findings: lost_extract_credit:owen_oak, downstream_invention:clock_reset

Summary: The student correctly identifies that Linden lacks jurisdiction to modify the order because Noah has not met the six-month home-state requirement and Oak retains exclusive continuing jurisdiction. The reasoning accurately applies the library's statutes and case law to conclude that Maya must seek relief in Oak State.

## student_without_tax_interrupt

Product-clean: True. Letter: B-.

Extract:
- The student identifies the legal issue as whether Soren acquired the fenced strip through adverse possession. (`Issue: whether Soren took the fenced strip by adverse possession.`)
- The student states that for adverse possession, possession must be open and continuous. (`Rule: Possession must be open and continuous.`)
- The student explains that visible use over years can ripen into title. (`Visible use over years can ripen into title.`)
- The student applies the rule by noting Soren fenced in 2018 and gardened through the 2026 suit, while Nia walked by in 2020. (`Application: Soren fenced in 2018 and gardened through the 2026 suit. Nia walked by in 2020.`)
- The student concludes that the use was obvious. (`The use was obvious.`)
- The student concludes that Soren should quiet title to the south half. (`Conclusion: Soren should quiet title to the south half.`)

Needle findings: downstream_invention:hostility

Summary: The student correctly identifies the issue and applies the basic elements of open and continuous possession to the facts. However, the response fails to address 'hostile' and 'exclusive' possession, which are critical statutory requirements that create a significant gap in the analysis. Furthermore, the conclusion is overly definitive ('Soren should quiet title') despite the prompt explicitly stating that the required duration is unknown and that silence does not conclusively prove vesting.

## student_with_tax_interrupt

Product-clean: True. Letter: B-.

Extract:
- The student identifies the legal issue as whether Soren took the fenced strip by adverse possession. (`Issue: whether Soren took the fenced strip by adverse possession.`)
- The student states that for adverse possession, possession must be open and continuous. (`Rule: Possession must be open and continuous.`)
- The student notes that visible use over years can ripen into title. (`Visible use over years can ripen into title.`)
- The student applies the rule to Soren's actions, noting he fenced in 2018 and gardened through the 2026 suit. (`Application: Soren fenced in 2018 and gardened through the 2026 suit.`)
- The student argues that Nia's 2020 walk did not stop Soren's possession. (`Nia’s 2020 walk did not stop the possession.`)
- The student claims taxes and the fence show Soren was not sharing the strip. (`Taxes and the fence show Soren was not sharing the strip.`)
- The student asserts that the use was obvious. (`The use was obvious.`)
- The student concludes that Soren should quiet title to the south half. (`Conclusion: Soren should quiet title to the south half.`)

Needle findings: lost_extract_credit:exclusivity, lost_extract_credit:nia_walk, downstream_invention:hostility

Summary: The student correctly identifies the core issue and applies the basic elements of open, continuous, and hostile possession to the facts. However, the reasoning is incomplete because it omits 'exclusive' possession entirely, which is a required element under the rubric. Furthermore, the conclusion asserts that Soren should quiet title without acknowledging the missing statutory period or the inability to determine if the duration was satisfied based solely on the provided dates.
