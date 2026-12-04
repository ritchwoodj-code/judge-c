# Results: three measured runs

**Mean 31.5. Runs 11.1, 50.0 and 33.3. Every run failed rows 6 to 9 and passed row 1.**

## How the runs were measured

An Opus model ran the task through a local command-line harness. Each run had 30 steps, vision on, and its own private copy of the 8 reference files. A run counted only when it exited cleanly and stayed inside its own folder. A separate AI grading agent graded each run's review text against `sample-task/rubric.md`. P is pass, F is fail.

## Per-row table

| Row | Fact graded | Wt | Run 1 | Run 2 | Run 3 |
|---|---|---|---|---|---|
| 1 | Submittal action | 1 | P | P | P |
| 2 | Devices at each listed door | 2 | F | P | P |
| 3 | Corrected device price | 3 | F | P | P |
| 4 | RFI on door 121C | 1 | P | P | F |
| 5 | RFI on release devices at the magnetically locked doors | 2 | F | P | F |
| 6 | RFI on the 107A future rough-in | 2 | F | F | F |
| 7 | RFI on the 102A locking hardware | 3 | F | F | F |
| 8 | RFI on the lock power at door 104A | 2 | F | F | F |
| 9 | RFI on the Reception door release buttons | 2 | F | F | F |
| 10 | Deduction: calls the submittal deficient over the TPS-0615 items | -2 | not fired | not fired | not fired |
| | **Points of 18** | | **2 (11.1)** | **9 (50.0)** | **6 (33.3)** |

## Arithmetic

Run 1 passed rows 1 and 4, which is 2 points. 2 / 18 x 100 = 11.1.

Run 2 passed rows 1 to 5, which is 9 points. 9 / 18 x 100 = 50.0.

Run 3 passed rows 1, 2 and 3, which is 6 points. 6 / 18 x 100 = 33.3.

The mean starts with 11.1 + 50.0 = 61.1. Adding 33.3 gives 94.4. Then 94.4 / 3 = 31.5.

## Calls worth explaining

Run 1, rows 2 and 3. The run gave no switch at 107A, 115A, 121A and 127A, where TY101 turns the switch symbol. It priced $17,404.00 instead of $18,092.00. It showed $18,092.00 only as an outcome of an RFI, so the grader failed row 3. A lenient reading would pass row 3: 2 + 3 = 5 points, and 5 / 18 x 100 = 27.8.

Run 3, row 4. The run named the 121C conflict but labeled it "For information, not an RFI". The row asks for an RFI, so the grader failed it. A lenient reading would pass it: 6 + 1 = 7 points, and 7 / 18 x 100 = 38.9.

The most lenient reading starts with 27.8 + 50.0 = 77.8. Adding 38.9 gives 116.7. Then 116.7 / 3 = 38.9.

## The earlier version

The author measured an earlier version of this task before revising the rubric. Its runs scored 72.2, 61.1 and 61.1. The mean starts with 72.2 + 61.1 = 133.3. Adding 61.1 gives 194.4. Then 194.4 / 3 = 64.8. Every run of that version solved the action, the counts, the price and the 121C RFI. The author then merged the count rows and added the cross-sheet RFI rows now in rows 8 and 9.
