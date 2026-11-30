# 07 Rubric and cascade

AI agents drafted the submittal (quote BFL-118 and Project Instruction PI-07), the rubric and both truth reads under Joseph Ritchwood's direction. No human expert has reviewed this case file yet. Where this folder says the author, it means Joseph Ritchwood directing those agents.

`process/make-tables.mjs` wrote this note. It puts one named mistake into the golden answer and recomputes the base total from the quote's unit prices. Then it regrades the answer and counts the points lost out of 45.

| Mistake | Base total | Rows lost | Points lost | Share |
| --- | --- | --- | --- | --- |
| Skipping every penthouse and attic plan | 108569 | H1, N1, N3, N4, N6, N8, N9, N11, Q3 | 26 | 57.8% |
| Skipping the 3A300 attic plan on 202-FA102-AF | 125817 | H1, N1, N3, N4, N8 | 19 | 42.2% |
| Moving the two Stair 7 detectors to line 4 | 133045 | H1, N3, N4 | 14 | 31.1% |
| Missing the 3D300 plan | 127317 | H1, N4, N9, Q3 | 14 | 31.1% |
| Missing the Building 204 door split | 132313 | H1, N1, N2 | 14 | 31.1% |
| Missing one duct note | 132553 | H1, N3, N4 | 14 | 31.1% |
| Keeping the shaft detectors and not asking Q9a, Q9b or Q9c | 134511 | H1, N1, N10, Q9a, Q9b, Q9c | 14 | 31.1% |
| Moving BC154 and BC106 to the elevator trade and not asking Q6 | 131567 | H1, N5, N11, Q6 | 12 | 26.7% |
| Keeping the elevator relays | 139135 | H1, N5, N11 | 10 | 22.2% |
| Counting the BB116 relays twice | 133327 | H1, N5 | 9 | 20.0% |

## What the table shows

The largest share is 57.8%. Skipping every penthouse and attic plan costs 26 of 45 points. That share is above the author's 30% line. 7 of the 10 named mistakes are above that line. On revision 2 the same mistake cost 29 of 48 points, or 60.4%. Revision 3 kept every number row weight, and the author published those shares as measured on 30 Nov 2026, so any fix goes to v2.

The first two rows are floors. The author didn't place every alternate detector on an inset plan, so a model that skips an inset may also lose N10.

A wrong count also costs H1, because H1 sums the nine lines. Every named mistake in this table costs it.

## The package's own check

The author's package check listed these groups on revision 1, which had 56 points. Its largest group was 14 points, or 25.0% of 56. Revision 3 has 45 points, so the same 14 points are now 31.1%. The package check never listed the skipped plans.

| Group | Rows | Points | Share of 45 |
| --- | --- | --- | --- |
| Door or area misread | H1, N1, N2 | 14 | 31.1% |
| Duct note misread | H1, N3, N4 | 14 | 31.1% |
| Shaft misread | H1, N1, N10 | 12 | 26.7% |
| Elevator relay misread | H1, N5, N11 | 10 | 22.2% |
| One duct symbol missed (the N4 case) | H1, N4 | 10 | 22.2% |
| BB116 counted twice | H1, N5 | 9 | 20.0% |

## Rows a model had raised before

The package notes Q6, Q7, Q11 as "weight capped at 2", because an earlier model run had raised them fully or in part. Their weights are Q6 2, Q7 1, Q11 1.

The package noted Q9 the same way. Revision 3 split Q9 into Q9a, Q9b, Q9c, one row per sheet, with weights 1, 0.5, 0.5. Those weights add up to 2, the old Q9 weight.

This note covers only the named mistakes. It doesn't prove that no other mistake costs more.
