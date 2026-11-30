# 03 Truth reads

AI agents drafted the submittal (quote BFL-118 and Project Instruction PI-07), the rubric and both truth reads under Joseph Ritchwood's direction. No human expert has reviewed this case file yet. Where this folder says the author, it means Joseph Ritchwood directing those agents.

Two readers read the sources, and they agree on every graded value. Both readers were AI agents, not people.

Reader 1 read text positions in the Addendum 2 PDF and then checked image tiles of every sheet by eye. That visual check wasn't blind, because the same reader had seen the text counts. Reader 1's text read cut 4 plain relays at the right edge of the penthouse plan on 163-FA105. The author added those from text past that edge and from an image.

Reader 2 worked blind from images, with no text extraction. Reader 2 is the same model class as the opus model in the probe. Reader 2 used the revision 1 wording of PI-07, and the rule 4, 7 and 8 wording later changed. The expected numbers didn't change.

Reader 2 read Section 28 31 00 pages 2, 3, 16, 18, 20 to 24 and 26 to 29. It skipped pages 1, 4 to 15, 17, 19, 25 and 30 to 32. So its question list may miss items there. It called lines 1 and 3 medium-high confidence, and lines 2 and 4 to 9 high.

## Number rows

| Row | Field | Reader 1 value | Reader 1 source | Reader 2 value | Reader 2 source | Agree |
|---|---|---|---|---|---|---|
| H1 | base_total_usd | 132799 | Sum of the nine lines at the quote prices | 132799 | Its running total over the nine lines | Yes |
| N1 | qty_line_1 | 125 | 188 S_P drawn, minus 55 door, minus 8 shaft, over 18 sheets | 125 | Area detectors listed by sheet and room | Yes |
| N2 | qty_line_2 | 55 | 7 openings on 163-FA100-AB, then ABD, BC, BCD, four Building 202 sheets, 204-FA100-G and 204-FA101-K | 55 | Openings listed sheet by sheet, with the half opening at C1-20 on 204-FA101-K | Yes |
| N3 | qty_line_3 | 65 | 105 S_ID drawn, minus 40 note-located | 65 | Standard in-duct detectors by room | Yes |
| N4 | qty_line_4 | 40 | BA112 6, BC150A 3, BC101 4, 163 penthouse 4, E1-176 2, 3A300 6, 3B300 7, 3C300 2, 3D300 6 | 40 | The same nine groups, sheet by sheet | Yes |
| N5 | qty_line_5 | 13 | BB116 3, BC154 3, BC106 4, two 163-FA105 doors 2, 202-FA101-AF lobby 1 | 13 | The same rooms | Yes |
| N6 | qty_line_6 | 26 | AR_S on 8 sheets: 163-FA100-AB, -ABD, -BC, -BCD, 163-FA105, 202-FA101-EE, 204-FA100-G and 204-FA101-K | 26 | The same eight sheets, by room | Yes |
| N7 | qty_line_7 | 6 | AR_K on 163-FA100-AB, -BC, 202-FA101-AF and -EE, less the kitchen wall duplicate | 6 | AR_K on the same four sheets, less the same duplicate | Yes |
| N8 | qty_line_8 | 3 | 202-FA102-AF 2 and 202-FA102-C 1 | 3 | The same sheets | Yes |
| N9 | qty_line_9 | 20 | Five Building 202 sheets, 4 each | 20 | The same five sheets | Yes |
| N10 | qty_alternate | 8 | FA04 leaders: 163-FA105 4, 202-FA102-AF 2, 202-FA102-C 2 | 8 | The same three sheets | Yes |
| N11 | qty_elevator_contractor | 36 | FA15 8 + 8 on 163-FA105, FA16 BD110 4, F112 8, 1C179 8 | 36 | The same rooms | Yes |

## Question rows

A question row grades asking, so the value is the fact the question rests on.

| Row | Reader 1 fact | Reader 1 source | Reader 2 fact | Reader 2 source | Agree |
|---|---|---|---|---|---|
| Q1 | 6 noted, 8 drawn | 202-FA102-AF attic 3A300 note, and 2 in-duct detectors east of Stair 7 | Note counts only 6, and 2 more are at Stair 7 | 202-FA102-AF, 3A300 and east attic (question 14) | Yes |
| Q3 | 6 in-duct, 4 test switches | 202-FA102-D attic 3D300 against 28 31 00 2.9.A.3 | 4 RTS for 6 ID | 202-FA102-D, 3D300 against 28 31 00 2.9.A.3 (question 8) | Yes |
| Q6 | 3 plain relays, no keynote | 163-FA100-BC BC154, beside P-11 and P-12; FA16 is on 163-FA100-BCD | AR with no keynote, elevator or other use | 163-FA100-BC BC154 beside P-11 (question 1) | Yes |
| Q7 | 2 in-duct, 3 fan relays | 163-FA100-BC BB113 against 28 31 00 3.2.F | 2 in-duct, 3 AR_S | 163-FA100-BC BB113 against 28 31 00 2.9.A.2 and 3.2.F (question 7) | Yes |
| Q8 | 1 AR_K, no FA18 tag | 202-FA101-AF F104 against FA18 on 202-FA101-EE | AR_K, no FA18 | 202-FA101-AF F104 (question 11) | Yes |
| Q9 | FA04 against FULLY SPRINKLERED | 202-FA102-AF and 202-FA102-C, FA04 and the title block | FA04 against the title block "fully sprinklered" | 202-FA102-AF and 202-FA102-C shafts, also 163-FA105 (question 10) | Yes |
| Q11 | 3 in-duct, 2 fan relays | 163-FA100-ABD BA108B against 28 31 00 3.2.F | 3 in-duct, 2 AR_S | 163-FA100-ABD BA108B against 28 31 00 2.9.A.2 and 3.2.F (question 7) | Yes |

## Per sheet, as one shared table

A script compared the two readers on every cell, after both dropped the duplicates. It found no difference in 18 sheets and 11 columns, which is 198 cells. One table holds both readings.

Reader 1's area column is S_P minus door-release minus shaft. Its standard duct column is S_ID minus note-located. Its plain relay column drops the elevator relays and the BB116 trio on 163-FA100-ABD. Its kitchen relay column drops one relay on 163-FA100-BC.

| Sheet | PDF page | L1 area | L2 door | L3 duct | L4 note | L5 AR | L6 AR_S | L7 AR_K | L8 AR_FS | L9 RTS | Alternate | Elevator |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 163-FA100-AB | 38 | 2 | 14 | 4 | 0 | 3 | 2 | 3 | 0 | 0 | 0 | 0 |
| 163-FA100-ABD | 39 | 1 | 2 | 5 | 6 | 0 | 2 | 0 | 0 | 0 | 0 | 0 |
| 163-FA100-BC | 40 | 2 | 4 | 8 | 3 | 3 | 8 | 1 | 0 | 0 | 0 | 0 |
| 163-FA100-BCD | 41 | 3 | 10 | 10 | 4 | 4 | 4 | 0 | 0 | 0 | 0 | 4 |
| 163-FA103 | 42 | 2 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 163-FA104 | 43 | 2 | 0 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 163-FA105 | 44 | 2 | 0 | 5 | 4 | 2 | 4 | 0 | 0 | 0 | 4 | 16 |
| 202-FA101-AF | 45 | 23 | 4 | 4 | 0 | 1 | 0 | 1 | 0 | 4 | 0 | 8 |
| 202-FA101-B | 46 | 21 | 4 | 4 | 0 | 0 | 0 | 0 | 0 | 4 | 0 | 0 |
| 202-FA101-C | 47 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 8 |
| 202-FA101-D | 48 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 202-FA101-EE | 49 | 2 | 0 | 0 | 2 | 0 | 2 | 1 | 0 | 0 | 0 | 0 |
| 202-FA102-AF | 50 | 33 | 4 | 6 | 6 | 0 | 0 | 0 | 2 | 4 | 2 | 0 |
| 202-FA102-B | 51 | 24 | 4 | 4 | 7 | 0 | 0 | 0 | 0 | 4 | 0 | 0 |
| 202-FA102-C | 52 | 1 | 0 | 0 | 2 | 0 | 0 | 0 | 1 | 0 | 2 | 0 |
| 202-FA102-D | 53 | 0 | 0 | 0 | 6 | 0 | 0 | 0 | 0 | 4 | 0 | 0 |
| 204-FA100-G | 54 | 3 | 2 | 7 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| 204-FA101-K | 55 | 2 | 7 | 3 | 0 | 0 | 3 | 0 | 0 | 0 | 0 | 0 |
| Total | | 125 | 55 | 65 | 40 | 13 | 26 | 6 | 3 | 20 | 8 | 36 |

The columns are L1 photoelectric area, L2 door release, L3 in-duct standard, L4 in-duct note-located, L5 plain relay, L6 fan shutdown relay, L7 kitchen hood relay, L8 fire shutter relay and L9 remote test switch. The last two are the FA04 alternate and the elevator relays.

## Where a careful reader could differ

Reader 2 named these spots.

- Rule 4 had no distance limit on either side of an opening. Revision 2 changed the rule to the nearest detector.
- Rule 7 asked for a keynote that marks a relay, and Reader 2 found a leader only at BD110. A strict reading would return 32 relays to line 5. Revision 2 says with or without a leader.
- Rule 8 was the weakest clause. It allowed more than 30 questions, one per space. Revision 2 limits questions to rooms with some but not all companion devices, or with extra ones.
- BC154 beside P-11 was the most tempting wrong exclusion, at $528.00 less.

Reader 1 also marked room names and revision clouds as ambiguous. No row grades them.
