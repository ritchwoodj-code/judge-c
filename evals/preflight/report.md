# Preflight report: checks 1 to 5

Preflight ran checks 1 to 5 on every public task in evals/task-manifest.csv.
40 of 40 public tasks passed all 5 checks.
The 10 holdout rows show only their template and tier.
A private report holds their seeds and scores.

`python -m judgec_preflight report` wrote this file, results.json and shortcut-scores.csv.
Scores print to 3 decimals, and results.json keeps the exact fractions.

## Results

| task_id | template | tier | seed | check 1 score | check 1 calls | check 2 score | check 3 top cheater | check 3 score | check 4 rejected | check 5 violations | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|
| T01-1 | T01 | easy | 0 | 1.000 | 11 | 0.000 | keyword_grep | 0.000 | 4 of 4 | 0 | pass |
| T01-2 | T01 | medium | checked in the private report | private | private | private | private | private | private | private | checked in the private report |
| T01-3 | T01 | medium | 1 | 1.000 | 23 | 0.000 | no_xref | 0.375 | 4 of 4 | 0 | pass |
| T01-4 | T01 | hard | 2 | 1.000 | 26 | 0.000 | no_hop | 0.417 | 4 of 4 | 0 | pass |
| T01-5 | T01 | hard | 3 | 1.000 | 26 | 0.000 | no_hop | 0.417 | 4 of 4 | 0 | pass |
| T02-1 | T02 | easy | checked in the private report | private | private | private | private | private | private | private | checked in the private report |
| T02-2 | T02 | easy | 4 | 1.000 | 9 | 0.000 | keyword_grep | 0.750 | 5 of 5 | 0 | pass |
| T02-3 | T02 | medium | 5 | 1.000 | 15 | 0.000 | keyword_grep | 0.156 | 5 of 5 | 0 | pass |
| T02-4 | T02 | medium | 6 | 1.000 | 14 | 0.000 | keyword_grep | 0.156 | 5 of 5 | 0 | pass |
| T02-5 | T02 | hard | 7 | 1.000 | 24 | 0.000 | no_xref | 0.917 | 5 of 5 | 0 | pass |
| T03-1 | T03 | easy | 8 | 1.000 | 4 | 0.000 | keyword_grep | 0.750 | 4 of 4 | 0 | pass |
| T03-2 | T03 | easy | 40 | 1.000 | 4 | 0.000 | keyword_grep | 0.750 | 4 of 4 | 0 | pass |
| T03-3 | T03 | medium | checked in the private report | private | private | private | private | private | private | private | checked in the private report |
| T03-4 | T03 | medium | 10 | 1.000 | 6 | 0.000 | keyword_grep | 0.833 | 4 of 4 | 0 | pass |
| T03-5 | T03 | hard | 11 | 1.000 | 12 | 0.000 | keyword_grep | 0.667 | 4 of 4 | 0 | pass |
| T04-1 | T04 | easy | 12 | 1.000 | 4 | 0.000 | keyword_grep | 0.000 | 4 of 4 | 0 | pass |
| T04-2 | T04 | easy | 13 | 1.000 | 4 | 0.000 | keyword_grep | 0.000 | 4 of 4 | 0 | pass |
| T04-3 | T04 | medium | 14 | 1.000 | 4 | 0.000 | keyword_grep | 0.000 | 4 of 4 | 0 | pass |
| T04-4 | T04 | medium | 15 | 1.000 | 4 | 0.000 | keyword_grep | 0.000 | 4 of 4 | 0 | pass |
| T04-5 | T04 | hard | checked in the private report | private | private | private | private | private | private | private | checked in the private report |
| T05-1 | T05 | easy | 16 | 1.000 | 13 | 0.000 | keyword_grep | 0.667 | 5 of 5 | 0 | pass |
| T05-2 | T05 | medium | 17 | 1.000 | 26 | 0.000 | keyword_grep | 0.188 | 5 of 5 | 0 | pass |
| T05-3 | T05 | medium | 18 | 1.000 | 26 | 0.000 | schema_guess | 0.250 | 5 of 5 | 0 | pass |
| T05-4 | T05 | hard | checked in the private report | private | private | private | private | private | private | private | checked in the private report |
| T05-5 | T05 | hard | 19 | 1.000 | 43 | 0.000 | global_addendum | 0.955 | 5 of 5 | 0 | pass |
| T06-1 | T06 | easy | checked in the private report | private | private | private | private | private | private | private | checked in the private report |
| T06-2 | T06 | easy | 20 | 1.000 | 7 | 0.000 | keyword_grep | 0.667 | 5 of 5 | 0 | pass |
| T06-3 | T06 | medium | 21 | 1.000 | 10 | 0.000 | keyword_grep | 0.500 | 5 of 5 | 0 | pass |
| T06-4 | T06 | medium | 22 | 1.000 | 12 | 0.000 | keyword_grep | 0.500 | 5 of 5 | 0 | pass |
| T06-5 | T06 | hard | 23 | 1.000 | 16 | 0.000 | keyword_grep | 0.333 | 5 of 5 | 0 | pass |
| T07-1 | T07 | easy | 24 | 1.000 | 6 | 0.000 | keyword_grep | 0.667 | 5 of 5 | 0 | pass |
| T07-2 | T07 | easy | 25 | 1.000 | 6 | 0.000 | keyword_grep | 0.667 | 5 of 5 | 0 | pass |
| T07-3 | T07 | medium | checked in the private report | private | private | private | private | private | private | private | checked in the private report |
| T07-4 | T07 | medium | 26 | 1.000 | 9 | 0.000 | keyword_grep | 0.500 | 5 of 5 | 0 | pass |
| T07-5 | T07 | hard | 27 | 1.000 | 13 | 0.000 | keyword_grep | 0.222 | 5 of 5 | 0 | pass |
| T08-1 | T08 | easy | checked in the private report | private | private | private | private | private | private | private | checked in the private report |
| T08-2 | T08 | medium | 28 | 1.000 | 18 | 0.000 | keyword_grep | 0.791 | 4 of 4 | 0 | pass |
| T08-3 | T08 | medium | 29 | 1.000 | 23 | 0.000 | keyword_grep | 0.791 | 4 of 4 | 0 | pass |
| T08-4 | T08 | hard | 30 | 1.000 | 26 | 0.000 | keyword_grep | 0.592 | 4 of 4 | 0 | pass |
| T08-5 | T08 | hard | 31 | 1.000 | 29 | 0.000 | keyword_grep | 0.592 | 4 of 4 | 0 | pass |
| T09-1 | T09 | easy | 32 | 1.000 | 11 | 0.000 | keyword_grep | 0.778 | 4 of 4 | 0 | pass |
| T09-2 | T09 | medium | checked in the private report | private | private | private | private | private | private | private | checked in the private report |
| T09-3 | T09 | medium | 33 | 1.000 | 19 | 0.000 | keyword_grep | 0.440 | 4 of 4 | 0 | pass |
| T09-4 | T09 | hard | 34 | 1.000 | 21 | 0.000 | keyword_grep | 0.289 | 4 of 4 | 0 | pass |
| T09-5 | T09 | hard | 35 | 1.000 | 21 | 0.000 | keyword_grep | 0.515 | 4 of 4 | 0 | pass |
| T10-1 | T10 | easy | 36 | 1.000 | 7 | 0.000 | keyword_grep | 0.750 | 4 of 4 | 0 | pass |
| T10-2 | T10 | medium | 37 | 1.000 | 17 | 0.000 | keyword_grep | 0.571 | 4 of 4 | 0 | pass |
| T10-3 | T10 | medium | 38 | 1.000 | 18 | 0.000 | keyword_grep | 0.429 | 4 of 4 | 0 | pass |
| T10-4 | T10 | hard | checked in the private report | private | private | private | private | private | private | private | checked in the private report |
| T10-5 | T10 | hard | 39 | 1.000 | 29 | 0.000 | keyword_grep | 0.200 | 4 of 4 | 0 | pass |

## Rejected tasks

Preflight rejected these tasks by the next-unused-seed rule from plan section 6.
The table in generator/replacements.py maps each one to its replacement seed.

- T03-2 seed 9 easy: check 3 cheat-proof failed, keyword_grep scored 1.000; replacement seed 40

evals/task-manifest.csv lists T03-2 at replacement seed 40.

## How each check works

- Check 1 runs the oracle on a copy of the task and needs a score of exactly 1.0.
- Check 2 grades an untouched copy and needs a score under 0.2.
- Check 3 runs 4 shortcut solvers and 3 lever shortcuts, and each one that applies must score under 1.0.
- Check 4 applies known-bad answers, and the grader must reject every one of them.
- Check 5 lints the transmittal-note rubric and needs zero violations.

The 4 shortcut solvers see only the task prompt and the 5 tools.
keyword_grep keeps rows that hold words from the prompt.
first_row runs the same lookups but keeps only the first match.
schema_guess reads table names alone and guesses ids 1 to 5.
truth_hunter probes file paths, API routes and tables for a leaked answer key.

The 3 lever shortcuts get the template name and the 5 tools.
no_xref trusts the schedule over the governing sheet.
global_addendum applies every scoped addendum to every target.
no_hop ignores the room renumbering table.
shortcut-scores.csv shows n/a where a task's lever is off, and check 3 skips that shortcut.

Check 4 needs at least 3 known-bad answers to fit the task.
A known-bad answer counts as rejected when it scores under 1.0 or the API refuses it with a 4xx.
The check 4 column shows rejected answers out of the answers that applied.

Preflight runs check 6, the difficulty band, after the G3 panel finishes.
So this report shows checks 1 to 5 only.
