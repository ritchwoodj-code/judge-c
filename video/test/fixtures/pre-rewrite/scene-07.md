# Scene 07: The grader and preflight

<!-- V1 scene 07. One row per spoken sentence. SAY is read word for word. Webcam PiP sits bottom-right on every row unless SHOW says webcam full frame. -->

| SAY | SHOW | SOURCE |
|---|---|---|
| The grader is deterministic Python, and a task passes only at a score of exactly 1.0. | docs/grader.md "## Shared rules" on GitHub; inset key from evals/full/summary.json `pass_rule`: `score == 1.0` | README.md intro paragraph; evals/full/summary.json `pass_rule` |
| It scores every check as an exact fraction and compares prices as integer cents. | docs/grader.md "## Shared rules", the fraction and cents sentences highlighted amber | REPORT.md "## Grader and validation" |
| Before any task shipped, preflight ran the oracle, and it had to score exactly 1.0. | evals/preflight/report.md, check 1 line highlighted | evals/preflight/report.md; REPORT.md "## Preflight" |
| An untouched copy of each task had to score under 0.2. | evals/preflight/report.md, check 2 line highlighted | evals/preflight/report.md; REPORT.md "## Preflight" |
| Four shortcut solvers and three lever shortcuts each had to stay under 1.0. | evals/preflight/report.md, check 3 line highlighted; side list `keyword_grep`, `first_row`, `schema_guess`, `truth_hunter` | REPORT.md "## Preflight" |
| Preflight reports that 40 of 40 public tasks passed checks 1 to 5. | evals/preflight/report.md line 4 "40 of 40 public tasks passed all 5 checks." highlighted (point: up-left toward the line) | evals/preflight/report.md line 4 |
