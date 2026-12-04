# Results: three measured runs

**Mean 28.6. Runs 28.6, 28.6 and 28.6. Every run passed rows 1, 4, 5 and 6 and failed every other positive row.**

## How the runs were measured

An Opus model ran the task through a local command-line harness. Each run had 30 steps, vision on, and its own private copy of the 13 reference files. A run counted only when it exited cleanly and stayed inside its own folder. A separate AI grading agent graded each run's review text against `sample-task/rubric.md`. P is pass, F is fail.

## Per-row table

| Row | Fact graded | Wt | Run 1 | Run 2 | Run 3 |
|---|---|---|---|---|---|
| 1 | Submittal action | 1 | P | P | P |
| 2 | Each wrong item quantity, with the right quantity | 2 | F | F | F |
| 3 | Corrected total | 2 | F | F | F |
| 4 | RFI on the mounting of the critical power quadraplex receptacles | 1 | P | P | P |
| 5 | RFI on ground fault protection near sinks | 1 | P | P | P |
| 6 | RFI on self-illuminated emergency receptacles | 1 | P | P | P |
| 7 | Duplex beside IT Closet Exst 2207 drawn as existing | 2 | F | F | F |
| 8 | Swing-space outlets of EPD102 keynote 3 | 2 | F | F | F |
| 9 | No device or price for ground fault protection at the OPH Imaging lavatories | 2 | F | F | F |
| 10 | Deduction: critical power quadraplex mounting decided in the field | -2 | not fired | not fired | not fired |
| 11 | Deduction: RFI on which drawing set governs | -2 | not fired | not fired | not fired |
| | **Points of 14** | | **4 (28.6)** | **4 (28.6)** | **4 (28.6)** |

## Arithmetic

Each run passed rows 1, 4, 5 and 6, which is 4 points. 4 / 14 x 100 = 28.6.

The mean starts with 28.6 + 28.6 = 57.2. Adding 28.6 gives 85.8. Then 85.8 / 3 = 28.6.

## Calls worth explaining

Runs 1 and 2, rows 2 and 3. Run 1 marked every corrected quantity "To be confirmed" and gave no corrected total. Run 2 corrected only the GFCI count and gave a provisional $20,464.00 built on the submitted counts.

Run 3, rows 2 and 3. The run gave 188 duplex instead of 186 or 187, 25 critical power duplex instead of 24, 19 quadraplex instead of 20 and 49 critical power quadraplex instead of 50. Its total, $21,866.00, isn't on the rubric's passing list.

Row 9, all runs. Each run raised the missing critical power GFCI item in general terms. None tied it to the OPH Imaging lavatories, and one named the OPH Exam rooms instead. A lenient reading would pass row 9 on every run: 4 + 2 = 6 points, and 6 / 14 x 100 = 42.9.
