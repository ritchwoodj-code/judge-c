# Trainer guide: writing rubric criteria for transmittal notes

This guide teaches you to write rubric rows that a grader can answer without a judgment call. Every rule here comes from Joseph's method for writing grader checks. A linter in Judge-C's private build system enforces each rule. One idea sits behind them all: each check makes one decision, so one error costs exactly one check. A rubric row follows the same idea that a grader check does.

Judge-C scores each transmittal note on 5 binary criteria. `irr/criteria.py` lists them:

1. The note names each conflict by ID.
2. The note cites the table or row evidence.
3. The note states the required action.
4. The note makes no claim the data doesn't support.
5. The note is addressed to the correct party.

## How a rubric row looks

A rubric row is one JSON object with 6 fields. Judge-C's build system writes these rows for every public task. Here are 2 real rows that it built for task T01-1:

```json
{"id": "R1", "criterion": 1, "text": "The note names room 104.", "answers": ["yes", "no"], "points": 1, "evidence": ["rooms:4"]}
{"id": "R5", "criterion": 5, "text": "The note is addressed to Ironwood Construction.", "answers": ["yes", "no"], "points": 1, "evidence": ["projects:1"]}
```

The `text` field asks one question. The `answers` field offers yes or no. The `evidence` field cites the rows that settle the answer, each as `<source>:<locator>`. The `criterion` field maps the row to one of the 5 criteria. The `points` field scores the row, and a negative value marks a penalty.

Each section below covers one lint rule. Each one shows a bad row, the rule it breaks and the fixed row. `irr/calibration/guide_examples.json` holds every pair. The test `irr/tests/test_guide_examples.py` runs the private linter on each pair where that linter is installed, and it skips elsewhere.

## Rule 1: keep each row atomic

An atomic row checks one thing. The `atomic` rule flags a row that joins two checks in one sentence. A grader can't answer a joined row with one yes or no when only half of it holds. One error should cost exactly one check.

Task T05-1 has 2 rejected door hardware submittals. This bad row asks about both at once:

```json
{"id": "R1", "criterion": 1, "text": "The note names submittal 08 71 00-004 and submittal 08 71 00-006.", "answers": ["yes", "no"], "points": 1, "evidence": ["submittal_log:4", "submittal_log:6"]}
```

The linter reports `atomic` for R1 because the row asks about two submittals at once. A note that names only one submittal leaves the grader stuck between yes and no.

The fix splits the row into one row per submittal. These are the real rows that the build system wrote for T05-1:

```json
{"id": "R1", "criterion": 1, "text": "The note names submittal 08 71 00-004.", "answers": ["yes", "no"], "points": 1, "evidence": ["submittal_log:4"]}
{"id": "R2", "criterion": 1, "text": "The note names submittal 08 71 00-006.", "answers": ["yes", "no"], "points": 1, "evidence": ["submittal_log:6"]}
```

## Rule 2: give each row one answer

A row has exactly 2 answers, yes and no. The `one_answer` rule flags any row whose answers differ from `["yes", "no"]`. A third answer such as "partly" forces the grader to judge degree. Two graders then split on the same note, and agreement drops.

This bad row for T01-1 adds a partial answer:

```json
{"id": "R1", "criterion": 1, "text": "The note names room 104.", "answers": ["yes", "no", "partly"], "points": 1, "evidence": ["rooms:4"]}
```

The linter reports `one_answer` for R1, since it offers more than yes and no. You fix it by keeping the binary answers. Write a second row if the partial case matters on its own.

```json
{"id": "R1", "criterion": 1, "text": "The note names room 104.", "answers": ["yes", "no"], "points": 1, "evidence": ["rooms:4"]}
```

## Rule 3: cite the evidence

Every row cites at least one data row as `<source>:<locator>`. The `cited_evidence` rule flags a row with no cites or with a cite in any other shape. A cite tells the grader exactly which row settles the answer. A check should need no judgment call, and a cite removes the search.

This bad row for T01-1 points at a whole schedule in plain words:

```json
{"id": "R3", "criterion": 3, "text": "The note states the required action: revise the access-panel count.", "answers": ["yes", "no"], "points": 1, "evidence": ["the room schedule"]}
```

The linter reports `cited_evidence` for R3, since "the room schedule" isn't a `<source>:<locator>` cite. The fix names the table and the row id, as the build system does:

```json
{"id": "R3", "criterion": 3, "text": "The note states the required action: revise the access-panel count.", "answers": ["yes", "no"], "points": 1, "evidence": ["rooms:4"]}
```

## Rule 4: never penalize one error twice

A penalty row owns its criterion and its evidence alone. The `no_double_penalty` rule flags a penalty row that scores the same criterion and evidence as another penalty row. Two such rows charge the note twice for one bad claim. One error should cost exactly one check.

This bad pair for T01-1 adds a second penalty on the same room row:

```json
{"id": "R4", "criterion": 4, "text": "The note makes a claim the cited rows don't support.", "answers": ["yes", "no"], "points": -1, "evidence": ["rooms:4"]}
{"id": "R6", "criterion": 4, "text": "The note misstates the access-panel count for room 104.", "answers": ["yes", "no"], "points": -1, "evidence": ["rooms:4"]}
```

The linter reports `no_double_penalty` on R4 and on R6. Both rows score the same evidence under the same criterion. A note with a wrong count would lose 2 points for 1 error.

The fix keeps the single criterion 4 penalty row that the build system writes:

```json
{"id": "R4", "criterion": 4, "text": "The note makes a claim the cited rows don't support.", "answers": ["yes", "no"], "points": -1, "evidence": ["rooms:4"]}
```

## Rule 5: map each row to one criterion

Each row belongs to exactly one of the 5 criteria. The `no_stacked_criteria` rule flags a row whose criterion is a list of several values. A stacked row counts one answer toward 2 criteria. The per-criterion scores then stop meaning what their labels say.

This bad row for T01-1 claims both criterion 2 and criterion 5:

```json
{"id": "R5", "criterion": [2, 5], "text": "The note is addressed to Ironwood Construction.", "answers": ["yes", "no"], "points": 1, "evidence": ["projects:1"]}
```

The linter reports `no_stacked_criteria` for R5, since `[2, 5]` isn't exactly one criterion. The addressee question belongs to criterion 5 alone:

```json
{"id": "R5", "criterion": 5, "text": "The note is addressed to Ironwood Construction.", "answers": ["yes", "no"], "points": 1, "evidence": ["projects:1"]}
```

## Rule 6: never repeat a row

The linter enforces one more rule beyond the 5 above. The `no_duplicates` rule flags 2 rows that say the same thing. A repeated row counts one fact twice.

This bad pair for T05-1 repeats R1 with a lowercase start and no period:

```json
{"id": "R1", "criterion": 1, "text": "The note names submittal 08 71 00-004.", "answers": ["yes", "no"], "points": 1, "evidence": ["submittal_log:4"]}
{"id": "R2", "criterion": 1, "text": "the note names Submittal 08 71 00-004", "answers": ["yes", "no"], "points": 1, "evidence": ["submittal_log:4"]}
```

The linter reports `no_duplicates` for R2, since it asks the same question as row R1. The fix points R2 at the second submittal, as the real T05-1 rubric does:

```json
{"id": "R1", "criterion": 1, "text": "The note names submittal 08 71 00-004.", "answers": ["yes", "no"], "points": 1, "evidence": ["submittal_log:4"]}
{"id": "R2", "criterion": 1, "text": "The note names submittal 08 71 00-006.", "answers": ["yes", "no"], "points": 1, "evidence": ["submittal_log:6"]}
```

## Practice: grade the 10 calibration notes

The calibration kit gives you 10 transmittal notes to grade, one per template. Each note lives in `irr/calibration/outputs/`, from `T01.md` to `T10.md`. Each note uses the data of the first public task for its template. The notes vary in quality on purpose across the 5 criteria.

You grade each note with a 1 when it meets a criterion and a 0 when it doesn't. For criterion 4, you write 1 when the note makes no unsupported claim. You save your grades as a CSV with the columns `note,c1,c2,c3,c4,c5`. The file `irr/calibration/trainee.csv` shows the format.

You then score your grades against the reference with this command:

```
uv run --project irr python irr/calibration/score_trainee.py --gold irr/calibration/intended.csv --trainee my-grades.csv
```

The script prints Cohen's kappa for each criterion, plus your agreement count out of 10. A kappa of 1.000 means you matched the reference on every note. The script then lists each note and criterion where your grade differs from the reference. Read the note again for each missed row, then check the matching rule above.

The script prints `undefined` instead of a number when either column holds one class. Say you graded every note 1 on criterion 3. Kappa then divides by zero, so the script reports `undefined` with your agreement count. Your count still tells you how many notes you matched.

The reference file `intended.csv` holds the labels the author built into each note. Each 0 label names its deliberate flaw beside it. The file `gold.csv` holds rule-set gold, spot-checked by Joseph, with T08 criterion 4 and 4 criterion 2 calls corrected after his check, which he then agreed with. Claude applied Joseph's rule set in `irr/rules/joseph-rule-set.md` to each note, and `gold-basis.md` names the rule behind every call. You can score against either file with `--gold`.
