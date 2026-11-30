# 07 Rubric and cascade

AI agents drafted the submittal, the rubric and both truth reads under Joseph Ritchwood's direction. No human expert has reviewed this case file yet. Where this folder says the author, it means Joseph Ritchwood directing those agents.

`process/make-tables.mjs` wrote this note. It puts one named case into the golden answer, regrades it and counts the points lost out of 25.

## One mistake

| Mistake | Rows lost | Points lost | Share |
| --- | --- | --- | --- |
| Unit text added to every number | R1, R2, R3, R4, R5, R6, R7, R8, R9, R10, R16, R17 | 15 | 60.0% |
| No psi value converted to kPa | R2, R5, R6, R7, R8, R9, R10 | 8 | 32.0% |
| Atmospheric pressure (101 kPa) added to six set points | R5, R6, R7, R8, R9, R10 | 6 | 24.0% |
| Rated flow used for 150% | R1, R3, R4 | 5 | 20.0% |
| GC501 trusted for the start chain | R5, R6, R7, R8 | 4 | 16.0% |
| Drawings over spec | R2, R14 | 4 | 16.0% |
| PSV-005 read for both valves | R9, R10 | 2 | 8.0% |

The largest share for one mistake is 60.0%, which is 15 of 25 points. That share is above the author's 30% line. 1 of the 7 mistakes costs that share. It is a format mistake, and the prompt asks for a plain number with no unit.

With the output format right, the largest share is 32.0%, which is 8 of 25 points. The mistake is "No psi value converted to kPa". That share is above the author's 30% line.

The author's earlier map named 24% as its largest group, 6 of 25 points. That figure left out the author's own units test answer, which scores 10 of 25 and loses 15. It also left out the psi mistake above.

## Work not done

| Skipped work | Rows lost | Points lost | Share |
| --- | --- | --- | --- |
| Accepting the submittal on every line | R2, R3, R4, R6, R8, R9, R11, R12, R13, R14, R15, R16, R17, R18 | 21 | 84.0% |
| Leaving R5 to R13 blank | R5, R6, R7, R8, R9, R10, R11, R12, R13 | 12 | 48.0% |

The largest share for skipped work is 84.0%, which is 21 of 25 points. That share is above the author's 30% line. Accepting the submittal on every line skips the review itself. 2 of the 2 skipped-work cases are above that line. The build left the rubric unchanged, and the author published those shares as measured on 30 Nov 2026, so any fix goes to v2.

## What the 27 Nov 2026 mock review added

A model can pass R1 by copying the FP-07 value. This is a disclosure, and the author changed no row, value or weight. Fixing it needs rubric changes, and the author published the rubric as measured on 30 Nov 2026, so any fix goes to v2.

## Limits of this note

These tables hold only named cases. They don't prove that no other mistake costs more. The build added the psi, atmospheric and skipped-work cases to the author's groups.
