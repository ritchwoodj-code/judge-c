# Taxonomy spot-check sheet

Joseph checks 7 of the 31 labels in `taxonomy/labels.csv`. `taxonomy/sample.py` drew these 7 with its fixed seed 63, and `taxonomy/draw-log.txt` holds that draw. The rule-set judge assigned every label. Joseph read all 7 on 2 Dec 2026 at 14:45 PST and agreed with each one. He asked for a team double-check.

## How to check a label

1. Open the row for the failure in `taxonomy/labels.csv` and read its evidence refs.
2. Apply `taxonomy/RULES.md` in its precedence order: 6, 2, 4, 3, 1, 5, 7.
3. Write `agree` in the last column when the first rule that holds matches the label.
4. Write `change to N` with the right category number when it doesn't, plus one short reason.
5. The T09 row carries `no match`. Write `agree` if no rule holds, or name the category that does.

## The 7 drawn failures

| # | failure_id | score (fraction or decimal) | rule-set label | agree / change |
|---|---|---|---|---|
| 1 | claude-haiku-5-5/T02-5/4 | 11/12 | 6. no error recovery | agree (Joseph, 2 Dec 2026 14:45 PST) |
| 2 | claude-haiku-5-5/T08-3/1 | 0.0 | 2. wrong tool or bad tool call | agree (Joseph, 2 Dec 2026 14:45 PST) |
| 3 | claude-haiku-5-5/T08-4/1 | 0.0 | 2. wrong tool or bad tool call | agree (Joseph, 2 Dec 2026 14:45 PST) |
| 4 | claude-haiku-5-5/T08-5/5 | 0.0 | 2. wrong tool or bad tool call | agree (Joseph, 2 Dec 2026 14:45 PST) |
| 5 | claude-haiku-5-5/T10-2/1 | 0.5 | 2. wrong tool or bad tool call | agree (Joseph, 2 Dec 2026 14:45 PST) |
| 6 | claude-opus-5-5/T09-3/3 | 0.95 | no match | agree (Joseph, 2 Dec 2026 14:45 PST) |
| 7 | claude-sonnet-5-5/T08-5/1 | 0.95 | 2. wrong tool or bad tool call | agree (Joseph, 2 Dec 2026 14:45 PST) |

Row 3 also fits category 4, since the run posted 1 note for 20 overdue submittals. The judge chose category 2 because category 2 comes first in the order and the field name alone zeroed every note.

## Second check

A second check re-derived each drawn label from public files on 2 Dec 2026. It couldn't be blind, since this sheet prints each label beside its failure. It confirmed rows 2, 3, 4, 5 and 7 from `evals/full/undeclared-body-fields.csv`, the app's note route and the grader. It contradicted no row.

Public files can't confirm row 1. Its label rests on HTTP 500 replies in the private run transcript, which the second check couldn't re-read. The cited `tools.jsonl` lines log status ok for any call that didn't throw.

Public files can't confirm row 6 either. The `no match` call rests on the agent's reads in the private run transcript.
