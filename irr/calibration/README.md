# Calibration kit

This kit trains a grader to label transmittal notes on the 5 criteria in `irr/criteria.py`. They are c1 names each conflict by ID, c2 cites the table or row evidence, c3 states the required action, c4 makes no claim the data doesn't support, and c5 is addressed to the correct party. Every label is 1 when the note meets the criterion and 0 when it doesn't. For criterion 4, a 1 means the note makes no unsupported claim.

The files split into 3 layers, and no layer reads another layer's answers.

- `outputs/T01.md` to `outputs/T10.md` hold 10 authored notes, one per template.
- `intended.csv` holds the 5 labels the author built into each note. Each 0 carries its flaw text in the matching `cN_flaw` column.
- `facts/T01.json` to `facts/T10.json` hold each task's conflict labels, cites, required action and party.
- `build_facts.py` wrote the facts files from the first public task per template in `evals/task-manifest.csv`.
- `simulate_trainee.py` labels the notes with fixed rules. It reads only `outputs/` and `facts/`, then writes `trainee.csv`.
- `score_trainee.py` compares any 2 label CSVs and prints Cohen's kappa per criterion, plus the missed rows.
- `guide_examples.json` holds bad and fixed rubric rows, one pair per lint rule.
- `gold.csv` holds rule-set gold, spot-checked by Joseph, with T08 criterion 4 and 4 criterion 2 calls corrected after his check, which he then agreed with: Joseph's rule set applied to each note, with each call's rule and evidence in `gold-basis.md`.
- `t08-day-counts.csv` holds the task rows behind each day count in the T08 note, and `t08_day_counts.py` wrote it.
- `demo.log` holds the score of the simulated trainee against `gold.csv`.

A flaw text takes one of 2 forms. The form `quote: "<verbatim>" <why>` quotes text that appears in the note. The form `omits: <label>` names a conflict label or cite from the facts that the note leaves out.

`gold.csv` differs from `intended.csv` on 6 labels, all on criterion 2. Gold gives T07 c2 and T10 c2 a 1 instead of 0, and T02, T05, T06 and T08 c2 a 0 instead of 1. `gold-basis.md` lists them with T10 c4, which keeps its 0 on a different basis. The scorer's first output line names the reference it used. You run the demo from the repo root:

```
uv run --project irr python irr/calibration/score_trainee.py --gold irr/calibration/gold.csv --trainee irr/calibration/trainee.csv
```

The simulated trainee can't check prose claims, such as a wrong day count. It misses T08 criterion 4 for that reason against either reference. Against `gold.csv`, it also misses criterion 2 on 7 notes, since it checks that a cite exists and not that it names the row proving the conflict.

## Judge A on the calibration notes

Judge A, `claude-sonnet-5-5` through the Claude Code CLI, graded the 10 notes with `irr/raters.py`. It saw the same prompt and rule text it uses for the IRR notes. `build_packets.py` wrote `sheet.csv` and `packets.json` in the IRR packet shape, from the tasks the facts files name. `judge-a.json` holds its grades with each rule and reason, and `judge-a.csv` holds its labels. `demo-judge-a.log` scores it against `gold.csv`:

```
uv run --project irr python irr/calibration/score_trainee.py --gold irr/calibration/gold.csv --trainee irr/calibration/judge-a.csv
```

Judge A matches gold on all 10 notes for criteria 4 and 5, and on 9 of 10 for criterion 2. Its one criterion 2 miss is T09. Judge A wants an addenda or room_renumbering row there and rejects the cite sheets:2, while the rule set accepts each item's own table row. Its T08 criterion 4 call of 0 agrees with gold for the wrong reason. Judge A read truth's overdue value of 8 for submittal_log:8 as 8 days. That value is the id of the governing spec_reqs row, and the true count is 4 days. The packet holds no submittal dates, so Judge A couldn't compute the count.
