# 04 Blind solve and review

AI agents drafted the submittal, the rubric and both truth reads under Joseph Ritchwood's direction. No human expert has reviewed this case file yet. Where this folder says the author, it means Joseph Ritchwood directing those agents.

The task went through 2 revisions, numbered 0 and 1. AI agents did the screen run and the blind solve. Four AI agents ran a blind mock review on 27 Nov 2026, and the last section reports it.

## Revision 0: open conflict list

Revision 0 asked for a schedule of paired openings. It also asked for every point where the drawings, the specifications and the amendment disagree.

One opus run solved it. The author graded that run by reading it against the source map. The run named 16 of the 16 issues in the map, and it got the 4 new devices right.

The run also found an error in the author's key. The set holds two copies of FA-B28-4, and the key missed the second copy, on page 46. That revision 1 copy removes the devices at 28-SD18, 28-SD25 and 28-SD26. The run gave 10 existing devices by the revised copy and 16 by the earlier copy, and the key held only 16.

The author built nothing from revision 0. A model solves an open list of printed conflicts.

## Revision 1: submittal review

Revision 1 became a review of submittal DH-04. It holds 16 fields and 24 points. The model no longer lists conflicts. It decides one value per field.

The author made these changes.

- The prompt states which copy of a sheet governs, so the page 46 copy decides R1.
- The prompt states an order for Amendment 0001, the specification and the drawings.
- The prompt says the set headings govern over the Opening List.
- The author read every sheet number in the drawings file and found no other repeated number.
- The author dropped items with no single governing source, such as detectors and holders to furnish.

## The blind solve

A blind solver then solved revision 1 from the prompt, the submittal and the source files. All 16 of its 16 values match the rubric. It marked all 16 CERTAIN. It named R13 as the softest field, and it noted the hidden titles on the E sheets.

It listed these give-aways, and the author kept them.

- Lines 4, 9 and 15 of DH-04 print correct values.
- Line 2 prints 10, which is the total of new and existing devices.
- Lines 7, 10 and 11 show the visible wrong sources.
- "Give 0 if none is drawn" and the latest-revision rule together hint at the zero on FA-B28-4.
- The heading rule gives the R10 value once a solver finds the heading.
- "Take each leaf as half" and the value lists leave R14 and R15 as lookups.

The solver found no field text that prints its answer outright.

The author changed nothing in revision 1 after the blind solve.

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

In case file 03, round 2 confirmed 4 of 4 contested values: R9, R15, R12 and R14. The author changed no golden value. The checkers noted that spec 2.2.H could be read as 39.5 in per leaf instead of 39 in, and the README discloses it.
