# 04 Blind solve and review

AI agents drafted the submittal (quote BFL-118 and Project Instruction PI-07), the rubric and both truth reads under Joseph Ritchwood's direction. No human expert has reviewed this case file yet. Where this folder says the author, it means Joseph Ritchwood directing those agents.

The task went through 4 revisions, numbered 0 to 3. AI agents did the runs, the blind read and the mock review. Four AI agents ran a blind mock review of revision 2 on 27 Nov 2026, and the last section reports it. Nobody ran a blind solve on revision 3.

## Revision 0: count and conflict list

Revision 0 asked for the duct detection drawn in Building 163. It asked for detectors, fan relays and the shortfall, and then for every open conflict.

One opus run solved it. The run gave 54 detectors, 20 relays and a shortfall of 35, which all match the author's map. It raised all 7 of the 7 strong issues, and it read the drawn strikethrough in the spec. The author didn't build revision 0.

## Revision 1: quote review

Revision 1 became the review of quote BFL-118 against PI-07. It covers 18 sheets and 3 buildings, and it had 56 points.

The author wrote a fairness check for it. The check records that no blind solve and no independent recompute had run yet. It says one fairness rule isn't fully met, because H1 sums nine lines and several rows share a split. It marks Q9 and Q10 "doubtful" and lists Q2 as a weak spot.

Reader 2 then read the set blind. It got every number: the 9 line quantities, 8 alternates, 36 elevator relays and $132,799. It also listed weak clauses in PI-07, and the author changed items 4, 7 and 8.

One opus run on revision 1 gave $132,799, all 9 line quantities, 8 and 36. The author doesn't count that run, because it ran on revision 1 and outside the probe.

## Revision 2: wording and rows

Revision 2 changed PI-07 items 4, 7 and 8. No expected number changed, and the prompt and quote stayed the same. The text below shows each old and new item, word for word.

### Item 4

Revision 1:

```text
4. **Smoke detectors, photoelectric.** A detector on either side of an opening marked with a door closer or door holder symbol is a door-release detector (line 2), including where the sheet shows only part of the opening. Every other photoelectric detector is an area detector (line 1).
```

Revision 2:

```text
4. **Smoke detectors, photoelectric.** The nearest detector on each side of an opening marked with a door closer or door holder symbol is a door-release detector (line 2) when it is drawn in the corridor or space that the opening connects and no other door stands between them, including where the sheet shows only part of the opening. Every other photoelectric detector is an area detector (line 1).
```

### Item 7

Revision 1:

```text
7. **Relays.** The whole relay group in a room that a keynote on the sheet marks and assigns to elevator recall or shunt trip belongs to the elevator contractor and is left out of the base price. Report that quantity separately. A relay with no such keynote marking stays in the quote.
```

Revision 2:

```text
7. **Relays.** When a keynote listed on a sheet assigns relays to elevator recall or shunt trip and its number is drawn in a room, with or without a leader, every plain relay in that room belongs to the elevator contractor and is left out of the base price. Report that quantity separately. A relay with no such keynote marking stays in the quote.
```

### Item 8

Revision 1:

```text
8. **Open questions.** At the devices this quote covers, a question is open when two documents, or a document and the symbols drawn, do not agree, or when a device the documents rely on is not drawn. Send one question per space and topic, and name the space. Where the same topic affects several spaces, each space gets its own entry.
```

Revision 2:

```text
8. **Open questions.** At the devices this quote covers, a question is open when two documents, or a document and the symbols drawn, do not agree, or when a device the documents rely on is not drawn. Limit questions to the symbols and notes drawn on the plans at these devices. Do not send a question when a room draws none of a companion device that Section 28 31 00 asks for at every device of a type. A room that draws some but not all of the companion devices, or more of them than it has devices, is an open question. Send one question per space and topic, and name the space. Where the same topic affects several spaces, each space gets its own entry.
```

The author dropped four question rows.

- Q2 asked which detector releases the door closer at C504. The cited paragraph doesn't say that a detector is required there.
- Q4 asked about test stations at attic 3B300, and Q5 asked about fan relays at BG05. Each room draws none of the companion device, and many rooms are alike.
- Q10 asked what the fire shutter relays close. It rested on an absence in the section.

The author added Q11 for BA108B and copied it from Q7. The author then gave Q11 its own count pattern.

Here is the point math. The dropped rows are Q2 at 3, Q4 at 2, Q5 at 2 and Q10 at 2, which is 9. Then 56 minus 9 is 47. Adding 1 for Q11 gives 48.

## What the package notes about earlier runs

The package notes Q6, Q7, Q9 and Q11 as "weight capped at 2", because an earlier run had raised them. For Q9 it says the run raised it "for 163-FA105" only. Q11 carries the note because the author copied it from Q7.

## What the build changed

The build published the package with three edits, and none changes a score.

- The rubric file drops the package's cascade check, the private image paths and the screen notes. A compare shows every other field is equal.
- The golden answer fills `location` and `topic` on the 7 questions, because the prompt asks for both and the package left them empty.
- The grader is one `.mjs` file that keeps the same matching and number compare.

## 27 Nov 2026 blind mock review and revision 3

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

In case file 02, two independent readers agreed that Q9 was wrong. The key merged the two Building 202 shaft pairs into one entry. Its nearest wrong answer marked a valid 163-FA105 entry wrong. The lead split Q9 into Q9a for 163-FA105, Q9b for 202-FA102-AF and Q9c for 202-FA102-C. Their weights are 1, 0.5 and 0.5, which add up to the old weight of 2. The lead also deleted the nearest wrong answer "raises it for 163-FA105 only".

Reader 1 rated Q7 and Q11 ambiguous, and reader 2 confirmed them by PI-07 item 8. That item reads "A room that draws some but not all of the companion devices, or more of them than it has devices, is an open question." The lead kept both rows and changed their citation from 28 31 00 3.2.F to PI-07 item 8.

The lead dropped Q1, because the 3A300 note sits inside walls that draw 6 detectors. N3 and N4 stay the same. The lead gave BC101 no row, because both readings of its note hold up. Revision 3 holds these changes, and `05-local-probe.md` rescores the saved answers on it.
