# 07 Rubric and cascade

AI agents drafted the submittal, the rubric and both truth reads under Joseph Ritchwood's direction. No human expert has reviewed this case file yet. Where this folder says the author, it means Joseph Ritchwood directing those agents.

`process/make-tables.mjs` wrote this note. It puts one named mistake into the golden answer, regrades it and counts the points lost out of 21.

| Mistake | Rows lost | Points lost | Share |
| --- | --- | --- | --- |
| Keeping the M-102 letters for the physical cars | R2, R3, R4, R9 | 8 | 38.1% |
| Assuming the left car is D | R2, R3, R9 | 6 | 28.6% |
| Not applying P00005 | R12, R13, R14 | 3 | 14.3% |
| Reversing the plan north lettering | R5, R6 | 3 | 14.3% |
| Using the M-102 letters for the sump only | R4 | 2 | 9.5% |
| Trusting the A-302 plunger labels | R1 | 2 | 9.5% |
| Copying the EP105 circuits onto EP103 | R8, R10 | 2 | 9.5% |
| Assuming the contractor replaces each unit in place | R11 | 2 | 9.5% |

## What the table shows

The largest share is 38.1%. Keeping the M-102 letters for the physical cars costs 8 of 21 points. That share is above the author's 30% line. The build left the rubric unchanged, and the author published that share as measured on 30 Nov 2026, so any fix goes to v2.

R2, R3, R9 share one orientation reading. Assuming the left car is D costs 6 of 21 points, which is 28.6%. 2 of the 2 probe runs that lost points lost all 3 of those rows. Those runs are haiku run 1 and haiku run 3.

## What the 27 Nov 2026 mock review added

These are disclosures, and the author changed no row, value or weight.

One lettering belief can carry R2, R3, R4, R5 and R9 together. The grader fails all 5 rows when each takes its nearest wrong answer. That chain costs 10 of 21 points, which is 47.6%. That share is larger than the 38.1% in the table above. The author published that chain as measured on 30 Nov 2026, so any fix goes to v2.

A model that answers E on every car field earns 8 of 21 points. The car fields are R1, R2, R3, R4, R5 and R6.

A model that copies ES-03 into the fields passes R3, R9 and R13. Fixing these paths needs rubric changes, and the author published the rubric as measured on 30 Nov 2026, so any fix goes to v2.

This note covers only the named mistakes. It doesn't prove that no other mistake costs more.
