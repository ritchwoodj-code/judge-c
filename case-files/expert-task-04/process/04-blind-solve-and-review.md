# 04 Blind solve and review

AI agents drafted the submittal, the rubric and both truth reads under Joseph Ritchwood's direction. No human expert has reviewed this case file yet. Where this folder says the author, it means Joseph Ritchwood directing those agents.

The task went through a screen and 3 revisions. AI agents did the screen, the blind solve and the mock review.

## Screen of the car swaps

One opus run reviewed ES-03 with no answer file and no rubric. It named the A-302, M-102 and EP105 swaps, the PP-1 and PP-3 conflict, the unit exchange and the P00005 items. It only partly named the missing D sump detail.

The audit voided the run, because a tool call used a relative path that left the run folder. So the run doesn't count. In direction, the swaps looked solved.

## Revision 1

Revision 1 held 15 rows and 24 points. It asked for paired values per car and for verdicts such as "plungers reversed".

The mock review called it not ready. It gave 4 blockers.

1. R5 and R6 asked for "unsettled", and two other readings of P00005 answer 10.a survived.
2. The supplied spec stopped at article 2.32, but the prompt said "Section 14 24 00" without a limit.
3. One mistake cost several rows. R1 and R2, R3 and R4, and R7 and R8 were mirror pairs. The worst groups cost 6 of 24 points, or 25%.
4. The value lists printed the exact faults, and the submittal's wrong lines gave more away.

It also found that the nearest wrong answer for R1 pointed the wrong way.

## Revision 2, after the mock review

The author dropped the mirror rows and the "unsettled" value. Neutral fields replaced the verdict fields, and each asks what a named sheet draws. The prompt named the sheet for each circuit and position field. It said "Section 14 24 00 through article 2.32". The total became 14 rows and 21 points.

A blind solver then solved revision 2. Its 14 values all match the rubric. It graded 1 row DISPUTABLE (the existing sump car) and 3 rows LIKELY (the EP103 and EP105 circuits). It also listed give-aways.

The solver didn't work from the images alone, and it didn't read the whole spec section. It also used text from pages 8, 9 and 10 of `drawings.pdf`, which the model didn't get. It read only spec pages 336, 340 to 343, 349 and 350. It took article 2.20 from P00005 question 9.

## Revision 3 wording

Revision 3 changed wording only. Values, weights and rows stayed the same.

| Revision 2 | Revision 3 |
|---|---|
| existing_sump_car: the car whose pit holds the existing sump | existing_sump_car: the car, by the A-102 letters, whose physical pit holds the existing sump |
| a102_car_at_grid7: the car A-102 plan 1 letters at grid 7 | a102_north_car: the letter A-102 plan 1 puts on the north car |
| m102_letter_on_grid7_car: the letter M-102 plan 1 puts on the car at grid 7 | m102_north_car: the letter M-102 plan 1 puts on the north car, at grid 7 |
| No line on pit circuits | Pit circuit fields mean the pit light and receptacle circuit, not the sump pump. |

The author kept these give-aways.

- Line 4 of ES-03 prints PP-3 for car E, which is the value R9 expects.
- Asking for the plunger car beside the A-302 fields hints that the sheets conflict.
- The two north car fields side by side hint at the M-102 letters.
- The unit field allows two values, and the submittal claims one of them.
- The pump type field prints "either" as an option.

Revision 3 reduced the shared-mistake groups but didn't clear them. `07-rubric-and-cascade.md` gives each remaining share.

## 27 Nov 2026 blind mock review

Four AI agents ran a blind mock review of case files 02 to 05 on 27 Nov 2026. Each agent saw only its own `sample-task/` folder. Each agent solved the task before it opened the golden. All four agents returned REVISE.

The sheet images, spec pages and amendments don't ship in `sample-task/`. So round 1 couldn't check any golden value that rests on a drawing. In round 2, AI agents checked the contested values against the real sources.

The review lead ruled on each round-1 finding.

1. The harness line names `answer.md`, but the grader reads `answer.json`. The reviewers rated it HIGH, and the lead rated it LOW. Every run that had answers wrote `answer.json`, so no run lost points. The lead asked for a disclosure in the README and in this note.
2. CF02 Q7 and Q11 matched their count patterns against the joined fields. So the citation 28 31 00 3.2.F could supply a count. The lead confirmed it HIGH and ordered a grader fix. The count pattern now runs on the question field only.
3. One mistake can cost several rows. The CF02 reviewer found a 35.4% share on revision 2. The CF04 reviewer found 47.6%, from one lettering belief across R2 to R5 and R9. The lead kept the weights, and the author published both shares as measured on 30 Nov 2026, so any fix goes to v2.
4. The prompt asks for `review.md`, or `review_memo.md` in case file 02, but the grader doesn't score it. The lead rated it MED and asked for a plain sentence in each README. Grading the memo would need new rows and a new probe. The author published the case file as measured on 30 Nov 2026, so any fix goes to v2.
5. Some rows pass when a model copies the submittal: CF04 R3, R9 and R13, and CF05 R1. In CF04, answering E on every car field earns 8 of 21. The lead rated it MED and asked for a disclosure in `process/07`. The fix needs rubric changes. The author published the rubric as measured on 30 Nov 2026, so any fix goes to v2.
6. Round 1 couldn't check some golden values from `sample-task/` alone. The lead sent them to round 2.
7. The reviewers also raised LOW items: field-name hints, the step budget, the file-name mismatch, row-number gaps and room-name wording. The lead kept them with no change, and this note discloses them.

Round 2 gave these counts.

- CF02: two independent reads agree that Q9 was wrong. Reader 1 rated Q7 and Q11 ambiguous, and reader 2 confirmed them by PI-07 item 8. The lead dropped Q1 and gave BC101 no row.
- CF03: 4 of 4 confirmed.
- CF04: 10 of 10 confirmed.
- CF05: 9 of 9 confirmed.

In case file 04, round 2 confirmed 10 of 10 contested values. The author changed no golden value. The checkers noted that the R11 source cell should cite the A-102 and EP103 label key. They also noted that R12 "either" doesn't settle a mixed set, which is a question for the Contracting Officer. The README discloses both.
