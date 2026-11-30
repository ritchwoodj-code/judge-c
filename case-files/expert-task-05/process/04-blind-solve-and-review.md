# 04 Blind solve and review

AI agents drafted the submittal, the rubric and both truth reads under Joseph Ritchwood's direction. No human expert has reviewed this case file yet. Where this folder says the author, it means Joseph Ritchwood directing those agents.

The task went through 2 revisions, numbered 1 and 2. An AI agent did the blind solve. Four AI agents ran a blind mock review on 27 Nov 2026, and the last section reports it.

## Revision 1

Revision 1 set the review of submittal FP-07, with 18 fields and 25 points.

## The blind solve

The blind solver worked on revision 1, and all 18 of its 18 values match the rubric. It marked R10 and R14 LIKELY and the other 16 CERTAIN. It had read the candidate list, and `03-truth-reads.md` says what that list gave away.

On PSV-007 the solver said a careful engineer may answer "RFI" instead of a value. A 100 psig casing relief looks low on a pump rated 125 psi net. The solver suggested the words "as printed on FX602".

On cooling the solver said FX603 could be read as adding to the specification. It suggested no wording change there.

## Revision 2

Revision 2 changed one line of the prompt. The author changed no rubric value, weight, source or grader line.

The line for R9 and R10 changed from "the contract set point of each valve, in kPa, whole numbers" to "the set point of each valve as printed on FX602, in kPa, whole numbers".

The package's rubric file still carries the label "CF05 rev 1" in its task field. The author left that label alone because the file didn't change.

Nobody ran a blind solve of revision 2. The probe in `05-local-probe.md` used revision 2.

## Give-aways that stayed

The solver listed these give-aways, and the author kept them.

- Line 1 of FP-07 prints 94.6, the R1 value.
- FP-07 also prints the right 827, 758 and 689 for R5, R7 and R10.
- The word "permanent" points a solver away from GC501.
- The words "after the order of documents above" signal the cooling conflict.
- The choice lists for cooling, timer and sizing are short. A solver can guess them by reversing the submittal.
- The R18 answer is one quote in Amendment 0003.

## One correction to the solver

The solver said the PSV-006 list omits 2 of the F-001 valve names, and the right count is 4. F-001 names 17 valves and the prompt lists 13. The list leaves out check valve w/ restriction, post-indicator valve, plug with bleeder and waste cone. The right name is on the list, so the prompt stayed as it was.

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

In case file 05, round 2 confirmed 9 of 9 contested values. The author changed no golden value.
