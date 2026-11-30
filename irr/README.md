# Rater agreement tools

No real grade exists in this repo. These tools draw the notes, build the blank grading sheet and compute the agreement. The tests run on SYNTHETIC files only. The folder `calibration/` holds a separate training kit with its own README.

The tools take 3 raters: Joseph, Judge A and Judge B. Each rater grades 40 transmittal notes on the 5 criteria below. Both tools read the criteria text from `irr/criteria.py`, so neither needs the private preflight package.

1. c1 names each conflict by ID
2. c2 cites the table or row evidence
3. c3 states the required action
4. c4 makes no claim the data doesn't support
5. c5 is addressed to the correct party

A grade is 1 when the note meets the criterion and 0 when it doesn't. For c4, a 1 means the note makes no unsupported claim.

You run every command from the repo root on Linux or WSL.

## Draw the notes

```
uv run --frozen --project irr python irr/sample.py --notes <notes folder> --sheet <sheet csv> --key <key csv>
```

The sampler reads each note from `<notes folder>/<model>/<task_id>/<rollout>/note.md`. The public traces hold no note text, so you supply that folder yourself. The sampler accepts public tasks only and refuses a folder with fewer than 40 notes.

The sampler groups the notes by model and difficulty tier. It takes one note per group per round until it holds 40, and it skips empty groups. It prints its fixed seed, 63, so a second run on the same notes gives the same sheet. No flag changes the seed.

The sheet hides the model name. It holds the note id, the task id, the note text and 5 blank grade columns. The sampler replaces model names in the note text with `[model name removed]` and prints how many it replaced. That rule can also hit a normal word such as "opus".

Graders get the sheet and never the key. The key maps each note id to its model, tier, task and rollout. The sampler refuses a key inside the sheet's folder. Keep the sampler's printed output with the key, since its group counts name the models. The sampler never overwrites a file, so a rerun can't erase grades.

A file named `SYNTHETIC` in the notes folder marks every note id and the printed output as SYNTHETIC.

## Compute kappa

Each rater fills a copy of the same sheet. The filled copy is that rater's grade file.

```
uv run --frozen --project irr python irr/kappa.py --joseph <csv> --judge-a <csv> --judge-b <csv>
```

The script prints Cohen's kappa for each criterion and each of the 3 rater pairs. It prints n and the raw agreement beside each kappa. It then lists every note and criterion where the raters split.

The script prints `undefined` instead of a number when either rater used one label only. Such a rater gives kappa nothing to measure, and the raw agreement still prints.

The script exits 2 on a blank grade, a value other than 0 or 1, a repeated note or different note sets. It also refuses one file given for two raters.

## Draw the failure sample

```
python taxonomy/sample.py --run <run folder>
```

The script lists the rollouts with a score below 1.0 and draws 20 percent of them, rounded up. `taxonomy/RULES.md` holds the label rules.

## Run the tests

```
cd irr && uv run --frozen pytest -q --basetemp /tmp/judgec-irr-pytest
```

The tests check hand-computed kappas of 1.0, 0.0 and -0.333, plus the undefined case.
