# Rater agreement tools

These tools pull the notes, draw the sample, build the grading packets, run the judges and compute the agreement. The tests run on SYNTHETIC files only. The folder `calibration/` holds a separate training kit with its own README.

The tools take 3 raters: rater J, Judge A and Judge B. Each rater grades the same 40 transmittal notes on the 5 criteria below. Rater J is Joseph's rule set in `irr/rules/joseph-rule-set.md`, applied note by note. Its grades sit in `irr/grades/rater-j.json`, labeled "graded with Joseph's rule set, spot-checked by Joseph". Joseph's spot check of 10 of them sits in `irr/grades/joseph-spotcheck.md`. He agreed with all 50 calls there on 2 Dec 2026, and a blind second check agreed with all 50. The tools read the criteria text from `irr/criteria.py`, so none needs the private preflight package.

1. c1 names each conflict by ID
2. c2 cites the table or row evidence
3. c3 states the required action
4. c4 makes no claim the data doesn't support
5. c5 is addressed to the correct party

A grade is 1 when the note meets the criterion and 0 when it doesn't. For c4, a 1 means the note makes no unsupported claim.

You run every command from the repo root on Linux or WSL.

## Pull the notes

```
uv run --frozen --project irr python irr/notes.py --kept <kept root> --out <notes folder>
```

The v1 tasks never ask for a separate transmittal note, so the note is each rollout's closing report. `irr/notes.py` reads it from the raw transcripts the runner keeps outside the repo, one per public rollout in `evals/runs/full/status.json`. The public traces hold no note text. The run log is `irr/key/notes.log`.

## Draw the notes

```
uv run --frozen --project irr python irr/sample.py --notes <notes folder> --sheet irr/sample/sheet.csv --key irr/key/key.csv
```

The sampler reads each note from `<notes folder>/<model>/<task_id>/<rollout>/note.md`. The sampler accepts public tasks only and refuses a folder with fewer than 40 notes. The draw log is `irr/key/draw.log`.

The sampler groups the notes by model and difficulty tier. It takes one note per group per round until it holds 40, and it skips empty groups. It prints its fixed seed, 63, so a second run on the same notes gives the same sheet. No flag changes the seed.

The sheet hides the model name. It holds the note id, the task id, the note text and 5 blank grade columns. The sampler replaces model names in the note text with `[model name removed]` and prints how many it replaced. That rule can also hit a normal word such as "opus".

Graders get the sheet and never the key. The key maps each note id to its model, tier, task and rollout. The sampler refuses a key inside the sheet's folder. Keep the sampler's printed output with the key, since its group counts name the models. The sampler never overwrites a file, so a rerun can't erase grades.

A file named `SYNTHETIC` in the notes folder marks every note id and the printed output as SYNTHETIC.

## Build the grading packets

```
uv run --frozen --project environments/judge_c_construction python -I irr/packets.py --key irr/key/key.csv --out irr/sample/packets.json --work <empty folder>
```

The script regenerates each sampled public task from its manifest seed and writes one packet per note: the prompt, the truth file, the correct party, the required action and the id-to-number lookups. Every rater gets the same packet. The log is `irr/key/packets.log`.

## Run the judges

```
python irr/raters.py --rater A --notes all --out irr/grades/rater-a.json
python irr/raters.py --rater B --notes all --out irr/grades/rater-b.json
```

Judge A is `claude-sonnet-5-5` through the Claude Code CLI, in an empty folder with no tools and no instruction files. Judge B is `gemini-3.8-flash` on the OpenAI-compatible endpoint, with `gemini-3.6-flash` as the fallback. Judge B reads `GEMINI_API_KEY` from the environment or the Windows user environment and never prints it. Both judges get the same prompt, built from the rule set, the packet and the note. The script needs only the Python standard library. The one-note smoke runs sit in `irr/grades/smoke/`.

The grade file keeps the served model and the fallback flag for each call. The script writes tokens and cost to a private sidecar under `ops/state/irr-usage/` instead, so no public file carries them. Its stdout names the note count and the served models only. Judge B gets no file that `ops/release-allowlist.txt` leaves out, since a free tier may train on what it reads. An older run's grade file still holds them, and `--strip` moves them out with the grades unchanged:

```
python irr/raters.py --strip irr/grades/rater-b.json
```

## Build the spot-check sheet

The script picks 10 of rater J's 40 notes for Joseph's second look. Each model and tier stratum gives the note with the most 0 calls. The sheet hides the model name and leaves a blank box to agree or change each call. The script never overwrites the output file.

```
uv run --frozen --project irr python irr/spotcheck.py --sheet irr/sample/sheet.csv --key irr/key/key.csv --grades irr/grades/rater-j.json --out irr/grades/joseph-spotcheck.md
```

## Compute kappa

Each rater's grade file is a CSV with the note column and c1 to c5, or a rater JSON file in the `rater-j.json` shape.

```
uv run --frozen --project irr python irr/kappa.py --rater-j irr/grades/rater-j.json --judge-a irr/grades/rater-a.json --judge-b irr/grades/rater-b.json
```

The script prints Cohen's kappa for each criterion and each of the 3 rater pairs. It prints n and the raw agreement beside each kappa. It then lists every note and criterion where the raters split.

The script prints `undefined` instead of a number when either rater used one label only. Such a rater gives kappa nothing to measure, and the raw agreement still prints.

The script exits 2 on a blank grade, a value other than 0 or 1, a repeated note or different note sets. It also refuses one file given for two raters.

## Rubric v2: rebuild, regrade and compare

Rubric v2 gives the judges the task's data rows and adds Joseph's 3 Dec rulings. [disagreements.md](disagreements.md) explains why, and [kappa/before-after.md](kappa/before-after.md) gives the result.

Build the v2 packets in WSL. The script rebuilds each task and refuses to write when any v1 field differs from `packets.json`:

```
uv run --frozen --project environments/judge_c_construction python -I irr/packets.py --key irr/key/key.csv --data --match-v1 irr/sample/packets.json --out irr/sample/packets-v2.json --work <scratch folder outside the repo>
```

Run each judge on the v2 rules and packets. Judge B is pinned to one model, so every note gets the same rater:

```
python irr/raters.py --rater A --notes all --rules irr/rules/joseph-rule-set-v2.md --packets irr/sample/packets-v2.json --out irr/grades/rater-a-v2.json
python irr/raters.py --rater B --notes all --rules irr/rules/joseph-rule-set-v2.md --packets irr/sample/packets-v2.json --out irr/grades/rater-b-v2.json --model gemini-2.5-flash
```

The `-v2-nodata` files come from the same commands with `--packets irr/sample/packets.json` and `--out irr/grades/rater-a-v2-nodata.json` or `rater-b-v2-nodata.json`. The `-retest` files rerun v1 unchanged:

```
python irr/raters.py --rater A --notes all --out irr/grades/rater-a-retest.json
python irr/raters.py --rater B --notes all --out irr/grades/rater-b-retest.json --model gemini-2.5-flash
```

Score each set with `kappa.py`:

```
uv run --frozen --project irr python irr/kappa.py --rater-j irr/grades/rater-j-v2.json --judge-a irr/grades/rater-a-v2.json --judge-b irr/grades/rater-b-v2.json > irr/kappa/v2.log
uv run --frozen --project irr python irr/kappa.py --rater-j irr/grades/rater-j-v2.json --judge-a irr/grades/rater-a-v2-nodata.json --judge-b irr/grades/rater-b-v2-nodata.json > irr/kappa/v2-nodata.log
```

Then `irr/retest.py` measures each judge's run-to-run noise, and `irr/compare.py` builds the before and after table:

```
uv run --frozen --project irr python irr/retest.py --pair "Judge A" irr/grades/rater-a.json irr/grades/rater-a-retest.json --pair "Judge B" irr/grades/rater-b.json irr/grades/rater-b-retest.json
uv run --frozen --project irr python irr/compare.py --set v1 irr/grades/rater-j.json irr/grades/rater-a.json irr/grades/rater-b.json --set v2-rules-only irr/grades/rater-j-v2.json irr/grades/rater-a-v2-nodata.json irr/grades/rater-b-v2-nodata.json --set v2 irr/grades/rater-j-v2.json irr/grades/rater-a-v2.json irr/grades/rater-b-v2.json
```

`compare.py` prints one row per criterion and rater pair, a column per set, and the closed and new splits. Rater J's v2 grades come from a blind pass and a recorded diff, in [grades/rater-j-v2-diff.md](grades/rater-j-v2-diff.md).

## Draw the failure sample

```
python taxonomy/sample.py --run <run folder>
```

The script lists the rollouts with a score below 1.0 and draws 20 percent of them, rounded up. `taxonomy/RULES.md` holds the label rules.

## Run the tests

```
cd irr && uv run --frozen pytest -q --basetemp /tmp/judgec-irr-pytest
```

The tests check hand-computed kappas of 1.0, 0.0 and -0.333, plus the undefined case, from CSV and from rater JSON files.
