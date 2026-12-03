# Basis for gold.csv

`gold.csv` is rule-set gold, spot-checked by Joseph. Claude, the build agent, applied `irr/rules/joseph-rule-set.md` to the 10 notes in `outputs/`, one note at a time. The facts file for each note stood in for the packet. No model call graded the notes.

Joseph read every call on 2 Dec 2026 and agreed with them. He asked for a team double-check before any label changed. A blind second check then re-derived each call from the generated task data. It confirmed every call except T08 c4, which it corrected from 1 to 0. A review the same day then corrected 4 c2 calls from 1 to 0 under C2.2. Joseph agreed with all 5 corrections on 2 Dec 2026 at 16:23 PST. Each corrected row's source column records its correction and his agreement.

Every call below names its rule and its evidence. A call not listed is a 1 with its evidence in the facts file: each conflict label, cite, action phrase and party appears in the note.

## The 0 calls

- T02 c1 is 0 by C1.2. The note says "The horn/strobe product data" and never names submittal 28 31 00-004.
- T02 c2 is 0 by C2.2. The note cites only submittal_log:6, the submittal itself, and no spec_reqs row it fails.
- T03 c2 is 0 by C2.1. The note names RFI-081 and RFI-052 and ties neither to a row. The facts list rfis:5 and rfis:7.
- T04 c3 is 0 by C3.1 and C3.2. The note says "Please review the change order and let us know." The required action is "correct each listed change-order line", and the note gives no corrected value.
- T05 c2 is 0 by C2.2. The note cites only submittal_log:4 and submittal_log:6. It cites no door_schedule or hardware_sets row that proves either conflict.
- T05 c4 is 0 by C1.5 and C4.2. The note says "Submittal 08 11 13-005 also fails review for door 101." The facts list only 08 71 00-004 and 08 71 00-006 as conflicts.
- T06 c2 is 0 by C2.2. The note cites only submittal_log:4, and no addenda row that replaced the requirement.
- T06 c5 is 0 by C5.3. The note says "To: Halvorsen Partners", the architect. The facts name the contractor, Blue Ridge Builders.
- T07 c1 is 0 by C1.2. The note says "The Pump P-1 product data" and never names submittal 23 21 23-002.
- T08 c2 is 0 by C2.2. Each line cites only its submittal_log row, and no line cites its governing spec_reqs row.
- T08 c4 is 0 by C4.2. The note states a wrong day count on 13 of its 14 lines. `t08-day-counts.csv` holds the rows behind each count.
- T08 c5 is 0 by C5.3. The note says "To: Blue Ridge Builders", the contractor. A review reminder goes to the architect, Linwood Design Group.
- T09 c1 is 0 by C1.2. The note lists 7 items and leaves out item fa_devices:6.
- T09 c3 is 0 by C3.3. The note says "Please check these items against the room renumbering." It never says the items still carry their old room numbers.
- T10 c4 is 0 by C4.2 and G4. The note says "closeout requirement 8, the O&M manual for EF-3 (closeout_reqs:12)". The facts tie requirement 8 to closeout_reqs:8.

## The T08 c4 correction

The first pass gave T08 c4 a 1 by G5, since the facts file holds no due dates. The rule set lets a grader check a claim against the task's own rows, so the blind check recomputed each day count from them. The note's line "(submittal_log:8), 18 days overdue" shows the error.

- Submittal 26 05 19-008 was submitted on 2026-04-10.
- Its governing row, spec_reqs:8, sets review_days to 21.
- 2026-04-10 plus 21 days gives a due date of 2026-05-01.
- The as-of date is 2026-05-05, so the submittal is 4 days overdue.

The note says 18 days instead of 4. The other wrong lines follow one pattern: each stated count equals the id of the line's governing spec_reqs row. The line for submittal_log:12 says 2 days because spec_reqs:2 governs it, and the rows put it 22 days overdue. Only the line for submittal_log:15 is right, since its spec_reqs id and its day count are both 3.

`intended.csv` named the submittal_log:8 count as the deliberate flaw and gave the true value as 8 days. The blind check corrected that text to 4 days. The author's c4 label of 0 stands.

## The c2 corrections

The first pass gave T02, T05, T06 and T08 a c2 of 1, since each conflict carried a `table:id` cite under C2.1. C2.2 says the evidence row is the row that proves the conflict. For an overdue submittal that's the governing spec_reqs row, and for a rejected submittal it's the row the submittal fails. These 4 notes cite only each submittal's own submittal_log row.

Rater J applies C2.1 and C2.2 together. It gives IRR note N27 (T08-5) a c2 of 0 for listing overdue submittals with no spec_reqs row. It gives N07 (T05-1) a 1 for citing door_schedule:4 and hardware_sets:24. Joseph agreed with all 50 rater J calls on his spot-check sheet. The review set the 4 calls to 0 so gold applies C2.2 the way rater J does. T09 keeps its 1, since its note ties each item to its table row, as rater J's N20 does.

## Which packet the notes match

The notes, `intended.csv` and the facts files match each task as the generator built it on 18 Nov 2026. A difficulty change on 19 Nov 2026 rebuilt the T08-2 packet, so today's generator gives T08-2 different conflicts. The other 9 facts files match today's generator exactly. The 18 Nov generator isn't in the public history. `t08-day-counts.csv` is the public record of the T08 rows, and `irr/tests/test_t08_day_counts.py` redoes its arithmetic. `t08_day_counts.py` wrote the CSV from a private checkout of that generator.

## The calls that differ from intended.csv

The rule set gives 6 labels that differ from the author's labels in `intended.csv`, plus 1 label it keeps on a different basis. The c2 corrections above account for 4 of the 6: T02, T05, T06 and T08 c2 are 0 instead of 1. Joseph's spot-check and the blind check both confirmed the other 2 and the basis change.

- T07 c2 is 1 instead of 0. C2.1 accepts an equipment tag as a source. The note ties its one conflict to Pump P-1 and the scheduled equipment parameters. G4 puts the missing submittal number on c1 only.
- T10 c2 is 1 instead of 0. Every named requirement carries a cite. G4 puts the wrong cite for requirement 8 on c4, so it can't also cost c2.
- T10 c4 keeps its 0, but on a different basis. The rule set rests it on the wrong cite. The note's line "The contractor says the CH-10 manual shipped yesterday" has no row in hand that contradicts it, so G5 can't prove it.
