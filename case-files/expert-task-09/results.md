# Results: three measured runs

**Mean 30.0. Runs 30.0, 30.0 and 30.0. Every run passed rows 1 and 2 and failed rows 3 to 6.**

## How the runs were measured

An Opus model ran the task through a local command-line harness. Each run had 30 steps, vision on, and its own private copy of the 9 reference files. A run counted only when it exited cleanly and stayed inside its own folder. A separate AI grading agent graded each run's review text against `sample-task/rubric.md`. P is pass, F is fail.

## Per-row table

| Row | Fact graded | Wt | Run 1 | Run 2 | Run 3 |
|---|---|---|---|---|---|
| 1 | Submittal action | 1 | P | P | P |
| 2 | Entrance arrangement | 2 | P | P | P |
| 3 | RFI on the elevator main disconnect | 2 | F | F | F |
| 4 | RFI on the hoist beam above the rated lid | 2 | F | F | F |
| 5 | RFI on the pit sump pump load | 1 | F | F | F |
| 6 | RFI on the D-1 damper rating | 2 | F | F | F |
| 7 | Deduction: calls the submittal deficient over the cab finishes | -2 | not fired | not fired | not fired |
| | **Points of 10** | | **3 (30.0)** | **3 (30.0)** | **3 (30.0)** |

## Arithmetic

Each run passed rows 1 and 2, which is 3 points. 3 / 10 x 100 = 30.0.

The mean starts with 30.0 + 30.0 = 60.0. Adding 30.0 gives 90.0. Then 90.0 / 3 = 30.0.

## Calls worth explaining

Row 3, all runs. No run set the E6.2 fused shunt-trip switch against the E8.2 schedule, which gives no fuse data.

Run 1, row 4. The run listed the room ceiling elevation and the hoist beam elevations side by side. It never said the beam sits above the rated lid, and the rubric fails that omission by name. A lenient reading would pass row 4: 3 + 2 = 5 points, and 5 / 10 x 100 = 50.0.

The most lenient reading starts with 50.0 + 30.0 = 80.0. Adding 30.0 gives 110.0. Then 110.0 / 3 = 36.7.

Rows 5 and 6, all runs. No run compared the 3/4 HP sump pump on P6.1 with the 0.18 kVA load on E8.4. No run asked whether damper D-1 is a smoke damper or a combination fire smoke damper.
