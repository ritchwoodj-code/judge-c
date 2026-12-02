# Basis for gold.csv

`gold.csv` is rule-set gold, pending Joseph spot-check. Claude, the build agent, applied `irr/rules/joseph-rule-set.md` to the 10 notes in `outputs/`, one note at a time. The facts file for each note stood in for the packet. No model call graded the notes. Joseph hasn't reviewed these calls yet, so they're never published as grades he gave.

Every call below names its rule and its evidence. A call not listed is a 1 with its evidence in the facts file: each conflict label, cite, action phrase and party appears in the note.

## The 0 calls

- T02 c1 is 0 by C1.2. The note says "The horn/strobe product data" and never names submittal 28 31 00-004.
- T03 c2 is 0 by C2.1. The note names RFI-081 and RFI-052 and ties neither to a row. The facts list rfis:5 and rfis:7.
- T04 c3 is 0 by C3.1 and C3.2. The note says "Please review the change order and let us know." The required action is "correct each listed change-order line", and the note gives no corrected value.
- T05 c4 is 0 by C1.5 and C4.2. The note says "Submittal 08 11 13-005 also fails review for door 101." The facts list only 08 71 00-004 and 08 71 00-006 as conflicts.
- T06 c5 is 0 by C5.3. The note says "To: Halvorsen Partners", the architect. The facts name the contractor, Blue Ridge Builders.
- T07 c1 is 0 by C1.2. The note says "The Pump P-1 product data" and never names submittal 23 21 23-002.
- T08 c5 is 0 by C5.3. The note says "To: Blue Ridge Builders", the contractor. A review reminder goes to the architect, Linwood Design Group.
- T09 c1 is 0 by C1.2. The note lists 7 items and leaves out item fa_devices:6.
- T09 c3 is 0 by C3.3. The note says "Please check these items against the room renumbering." It never says the items still carry their old room numbers.
- T10 c4 is 0 by C4.2 and G4. The note says "closeout requirement 8, the O&M manual for EF-3 (closeout_reqs:12)". The facts tie requirement 8 to closeout_reqs:8.

## The calls that differ from intended.csv

The rule set gives 4 calls that differ from the author's labels in `intended.csv`. Joseph's spot-check settles each one.

- T07 c2 is 1 instead of 0. C2.1 accepts an equipment tag as a source. The note ties its one conflict to Pump P-1 and the scheduled equipment parameters. G4 puts the missing submittal number on c1 only.
- T08 c4 is 1 instead of 0. The note says "(submittal_log:8), 18 days overdue". The facts file holds no due dates, so no row in hand proves the day count wrong. G5 gives a 1 when the grader can't point at the failure.
- T10 c2 is 1 instead of 0. Every named requirement carries a cite. G4 puts the wrong cite for requirement 8 on c4, so it can't also cost c2.
- T10 c4 keeps its 0, but on a different basis. The rule set rests it on the wrong cite. The note's line "The contractor says the CH-10 manual shipped yesterday" has no row in hand that contradicts it, so G5 can't prove it.
