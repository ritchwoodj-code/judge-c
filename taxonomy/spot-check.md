# Taxonomy spot-check sheet

Joseph checks 7 of the 31 labels in `taxonomy/labels.csv`. `taxonomy/sample.py` drew these 7 with its fixed seed 63, and `taxonomy/draw-log.txt` holds that draw. The rule-set judge assigned every label. Joseph hasn't checked any label yet.

## How to check a label

1. Open the row for the failure in `taxonomy/labels.csv` and read its evidence refs.
2. Apply `taxonomy/RULES.md` in its precedence order: 6, 2, 4, 3, 1, 5, 7.
3. Write `agree` in the last column when the first rule that holds matches the label.
4. Write `change to N` with the right category number when it doesn't, plus one short reason.
5. The T09 row carries `no match`. Write `agree` if no rule holds, or name the category that does.

## The 7 drawn failures

| # | failure_id | score (fraction or decimal) | rule-set label | agree / change |
|---|---|---|---|---|
| 1 | claude-haiku-5-5/T02-5/4 | 11/12 | 6. no error recovery | |
| 2 | claude-haiku-5-5/T08-3/1 | 0.0 | 2. wrong tool or bad tool call | |
| 3 | claude-haiku-5-5/T08-4/1 | 0.0 | 2. wrong tool or bad tool call | |
| 4 | claude-haiku-5-5/T08-5/5 | 0.0 | 2. wrong tool or bad tool call | |
| 5 | claude-haiku-5-5/T10-2/1 | 0.5 | 2. wrong tool or bad tool call | |
| 6 | claude-opus-5-5/T09-3/3 | 0.95 | no match | |
| 7 | claude-sonnet-5-5/T08-5/1 | 0.95 | 2. wrong tool or bad tool call | |

Row 3 also fits category 4, since the run posted 1 note for 20 overdue submittals. The judge chose category 2 because category 2 comes first in the order and the field name alone zeroed every note.
