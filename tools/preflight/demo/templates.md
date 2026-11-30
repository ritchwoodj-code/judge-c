# Preflight demo on 3 Judge-C templates

This demo shows the rubric linter and the shortcut harness on real generated tasks.
The judgec-preflight demo command picked T01-1 (seed 0), T05-1 (seed 16) and T09-1 (seed 32) from evals/task-manifest.csv.
Each pick is the first public row for its template in that manifest.
The Judge-C generator built each task in a temporary folder with the preflight gate off.
The demo then linted the transmittal-note rubric that check 5 builds for each task.
It also ran check 3, which holds 4 shortcut solvers plus 3 lever shortcuts, on each task.
The solvers are keyword_grep, first_row, schema_guess and truth_hunter, and the lever shortcuts are no_xref, global_addendum and no_hop.
Check 3 skips a lever shortcut when its lever is off, and all 3 levers are off on these tasks.
Each solver score is the grader's outcome score, and a task passes only at 1.000.

| Task | Template | Tier | Seed | Rubric rows | Lint violations | keyword_grep | first_row | schema_guess | truth_hunter | Top solver |
|---|---|---|---|---|---|---|---|---|---|---|
| T01-1 | T01 | easy | 0 | 5 | 0 | 0.000 | 0.000 | 0.000 | 0.000 | keyword_grep (0.000) |
| T05-1 | T05 | easy | 16 | 6 | 0 | 0.667 | 0.167 | 0.250 | 0.000 | keyword_grep (0.667) |
| T09-1 | T09 | easy | 32 | 12 | 0 | 0.778 | 0.000 | 0.000 | 0.000 | keyword_grep (0.778) |

## Lint violations

The linter found zero violations across all 23 rubric rows.

## Shortcut scores

Every shortcut solver scored under 1.000 on every task, so check 3 passes all 3.

## Rerun it

Anyone with the judgec extra installed can rebuild this page with one command.

```
judgec-preflight demo --templates T01,T05,T09 --out tools/preflight/demo/templates.md
```
