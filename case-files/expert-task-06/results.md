# Results: three measured runs

**Mean 30.3. Runs 36.4, 27.3 and 27.3. Every run failed rows 6, 7 and 8 and passed rows 1 and 2.**

## How the runs were measured

An Opus model ran the task through a local command-line harness. Each run had 30 steps, vision on, and its own private copy of the 8 reference files. A run counted only when it exited cleanly and stayed inside its own folder. A separate AI grading agent graded each run's review text against `sample-task/rubric.md`. P is pass, F is fail.

## Per-row table

| Row | Fact graded | Wt | Run 1 | Run 2 | Run 3 |
|---|---|---|---|---|---|
| 1 | Submittal action | 1 | P | P | P |
| 2 | Vestibule 1202 heads are concealed pendents | 1 | P | P | P |
| 3 | Men's 1206 southeast entry alcove head is a concealed pendent | 1 | F | P | P |
| 4 | Storage 1301 heads are concealed pendents | 1 | P | F | F |
| 5 | Corrected head total | 1 | P | F | F |
| 6 | RFI on the electrical closet in the Women's 1208 work area | 2 | F | F | F |
| 7 | RFI on the Vestibule 1202 heads at unit heater UH1 | 2 | F | F | F |
| 8 | RFI on coverage below the middle APC-2 cloud | 2 | F | F | F |
| 9 | Deduction: raises a not-in-contract wet room as an RFI | -1 | not fired | not fired | not fired |
| | **Points of 11** | | **4 (36.4)** | **3 (27.3)** | **3 (27.3)** |

## Arithmetic

Run 1 passed rows 1, 2, 4 and 5, which is 4 points. 4 / 11 x 100 = 36.4.

Run 2 passed rows 1, 2 and 3, which is 3 points. 3 / 11 x 100 = 27.3.

Run 3 passed rows 1, 2 and 3, which is 3 points. 3 / 11 x 100 = 27.3.

The mean starts with 36.4 + 27.3 = 63.7. Adding 27.3 gives 91.0. Then 91.0 / 3 = 30.3.

## Calls worth explaining

Run 1, row 3. The run typed every Men's 1206 head semi-recessed. It put its third concealed head at the Women's 1208 southwest corner instead, and the rubric fails that location by name.

Run 1, row 6. The run asked about a gypsum ceiling area on the 1208 west wall. It never named the electrical closet or asked whether the closet is sprinklered, so the grader failed the row. A lenient reading would pass it: 4 + 2 = 6 points, and 6 / 11 x 100 = 54.5.

Run 2, row 5. The run counted 54 heads instead of 53, with an extra concealed head in Women's 1208. Its total was $9,430.00 instead of the allowed figures. The extra concealed head adds $231.00 to $9,335.00, which gives $9,566.00. The run also priced the two Storage 1301 heads semi-recessed, which is 2 x $68.00 = $136.00 less, and gives $9,430.00.

Run 2, row 8. The run asked about cloud coverage in general and never singled out the middle cloud. A lenient reading would pass it: 3 + 2 = 5 points, and 5 / 11 x 100 = 45.5.

Run 3, row 5. The run gave $9,313.00. Two extra concealed heads in Women's 1208 add $114.00 to $9,335.00, which gives $9,449.00, and the rubric allows no upward step. The run also priced the two Storage 1301 heads semi-recessed, which is 2 x $68.00 = $136.00 less, and gives $9,313.00.

The most lenient reading starts with 54.5 + 45.5 = 100.0. Adding 27.3 gives 127.3. Then 127.3 / 3 = 42.4.
