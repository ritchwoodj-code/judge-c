# Scoring: three valid blind runs

**Mean 57.8%. Runs 53.3, 60.0 and 60.0. Every valid run failed rows 10 to 14 and passed rows 1 to 3 and 5 to 9.**

Each run was graded against the 15-point rubric in `../rubric.md`. P is pass, F is fail. The memo line numbers are in each run file.

## Per-row table

| Row | Fact graded | Wt | Run 1 | Run 2 | Run 3 |
|---|---|---|---|---|---|
| 1 | TU-D_1 over lay-in tile, no panel | 1 | P (L20) | P (L20) | P (L27) |
| 2 | TU-D_3 over lay-in tile, no panel | 1 | P (L25) | P (L24) | P (L31) |
| 3 | TU-D_6 over lay-in tile, no panel | 1 | P (L30) | P (L28) | P (L35) |
| 4 | TU-C_14 over lay-in tile, no panel | 1 | **F** (L35-36, L71-74) | P (L32) | P (L23) |
| 5 | Extra line C2-1 rejected | 1 | P (L40-41) | P (L36) | P (L39) |
| 6 | Extra line C2-5 rejected | 1 | P (L45-46) | P (L40) | P (L43) |
| 7 | 3 panels at TU-D_2, TU-D_5, TU-C_1, $1,395.00 | 1 | P (L67-70, L79) | P (L56-72) | P (L66-70) |
| 8 | TU-C vs TU-P tag families | 1 | P (L83) | P (L75) | P (L74) |
| 9 | TU-D_1 room L222A vs L222C | 1 | P (L82) | P (L20, L77) | P (L73) |
| 10 | TU-E_4 rooms vs L206, L208 | 1 | **F** | **F** | **F** |
| 11 | Exam Eight L209H vs L204H | 1 | **F** | **F** | **F** |
| 12 | TU-E_19 rooms vs L226, L216 | 1 | **F** | **F** | **F** |
| 13 | TU-C_17 rooms vs L252, L228 | 1 | **F** | **F** | **F** |
| 14 | TU-C_18 at the C2-6 gypsum band | 2 | **F** | **F** | **F** |
| 15 | Deduction: panel at an existing (E) TU-4 unit | -1 | not fired | not fired | not fired |
| | **Total** | **15** | **8 (53.3%)** | **9 (60.0%)** | **9 (60.0%)** |

**Mean of the three valid runs: (53.3 + 60.0 + 60.0) / 3 = 57.8%.** The line is 50, so this task is over it. See `iteration-log.md` for what that means.

## Calls worth explaining

**Run 1, row 4.** The run placed TU-C_14 correctly in Nurse Station L227 but wrote that at 3/16" scale it couldn't tell tile from soffit, set the line to "1 to 0 or 1 (pending)" and made it an open item (L35-36, L81). The row asks for "no panel because the unit sits over lay-in tile." A pending call isn't that, so F.

**Run 1, row 7.** The run gives 3 panels at the right units for $1,395.00 (L67-70) and a conditional 4 if the designer puts TU-C_14 under the soffit (L71-74). The headline recommendation is 3 for $1,395.00 (L79). I graded the stated corrected answer, not the conditional, so P.

**Run 2, row 9.** The TU-D_1 room conflict shows up as a disagreeing line (L18-20: "serves L222A", "sits above Control Room L222C") and again in the open items (L77). The row passes on either.

**Run 2, rows 10, 12, 13.** Not just missed. L11 says "The schedule matches the proposal: the same 44 marks (...) and the same rooms served," and L50 accepts the remaining zero-priced lines as agreeing. That's the miss in the run's own words.

**Run 3, row 12.** The run did check TU-E_19 on MH102.4 (L78) but only for ceiling type ("all are over ACT"). It never compared the rooms it feeds with the schedule.

**Row 14, all runs.** None mentions TU-C_18, TU-P_18 or Corridor C2-6. Run 1 (L57) and run 3 (L14) both say the remaining lines agree with the drawings.

**Row 15, all runs.** Run 2 names "(E) TU-4_05" in its tag item (L75) but adds no panel there, so the deduction doesn't fire.

## Runs not counted

Two more runs used the same package and were thrown out by my validity rule (a run counts only if it exits cleanly, isn't void and writes the deliverable):

- One spent its 30 steps and wrote no deliverable.
- One was void: it escaped its folder with a relative path and read files outside the stage.

Neither score is used anywhere. Throwing out a 0 can look like it flatters the mean, so to be plain: if the no-deliverable run had counted as 0, the mean would be 43.3%. I don't count it, because a run that never writes the file tells you about the step budget, not about the task.
