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
- `gold.csv` holds rule-set gold, pending Joseph spot-check: Joseph's rule set applied to each note, with each call's rule and evidence in `gold-basis.md`.
- `demo.log` holds the score of the simulated trainee against `gold.csv`.

A flaw text takes one of 2 forms. The form `quote: "<verbatim>" <why>` quotes text that appears in the note. The form `omits: <label>` names a conflict label or cite from the facts that the note leaves out.

`gold.csv` differs from `intended.csv` on 4 calls, and `gold-basis.md` lists them for Joseph's spot-check. The scorer's first output line names the reference it used. You run the demo from the repo root:

```
uv run --project irr python irr/calibration/score_trainee.py --gold irr/calibration/gold.csv --trainee irr/calibration/trainee.csv
```

The simulated trainee can't check prose claims, such as a wrong day count. Scored against `intended.csv`, it misses T08 criterion 4 for that reason. Against `gold.csv`, it misses criterion 2 on T07, T09 and T10, since it counts a missing or wrong cite where the rule set doesn't.
