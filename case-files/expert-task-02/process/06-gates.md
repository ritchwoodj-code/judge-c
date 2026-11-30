# 06 Gates

AI agents drafted the submittal (quote BFL-118 and Project Instruction PI-07), the rubric and both truth reads under Joseph Ritchwood's direction. No human expert has reviewed this case file yet. Where this folder says the author, it means Joseph Ritchwood directing those agents.

This note holds only checks that the build ran, with their output. The build left out test durations.

## Grader test

`node --test grader/grade.test.mjs`

```text
27 passed, 0 failed
✔ golden scores 100
✔ empty scores 0
✔ H1 wrong alone fails only H1
✔ N1 wrong alone fails only N1
✔ N2 wrong alone fails only N2
✔ N3 wrong alone fails only N3
✔ N4 wrong alone fails only N4
✔ N5 wrong alone fails only N5
✔ N6 wrong alone fails only N6
✔ N7 wrong alone fails only N7
✔ N8 wrong alone fails only N8
✔ N9 wrong alone fails only N9
✔ N10 wrong alone fails only N10
✔ N11 wrong alone fails only N11
✔ Q1 wrong alone fails only Q1
✔ Q3 wrong alone fails only Q3
✔ Q6 wrong alone fails only Q6
✔ Q7 wrong alone fails only Q7
✔ Q8 wrong alone fails only Q8
✔ Q9 wrong alone fails only Q9
✔ Q11 wrong alone fails only Q11
✔ weights sum to 48 over 19 rows
✔ golden numeric fields equal rubric fields
✔ every golden question fills all five fields
✔ the prompt names every numeric field and the five question fields
✔ one entry cannot satisfy two rows
✔ the command line prints 48/48 = 100.0% for golden
ℹ tests 27
ℹ pass 27
ℹ fail 0
```

## Grader parity

The build ran the package grader and `grader/grade.mjs` on 17 answer files and compared the output. The files are 9 test answers, 7 probe answers and the published golden. Sonnet runs 2 and 3 left no answer file.

```text
identical area-door-split: 34/48 = 70.8%
identical duct-split: 34/48 = 70.8%
identical elevator-kept: 38/48 = 79.2%
identical empty: 0/48 = 0.0%
identical golden: 48/48 = 100.0%
identical numbers-only: 34/48 = 70.8%
identical questions-only: 14/48 = 29.2%
identical shaft-kept: 36/48 = 75.0%
identical swap-Q7-Q11: 47/48 = 97.9%
identical opus run 1: 39/48 = 81.3%
identical opus run 2: 41/48 = 85.4%
identical opus run 3: 39/48 = 81.3%
identical sonnet run 1: 0/48 = 0.0%
identical haiku run 1: 0/48 = 0.0%
identical haiku run 2: 0/48 = 0.0%
identical haiku run 3: 0/48 = 0.0%
identical published golden: 48/48 = 100.0%
```

## Compares with the source

The build compared each copied file and text block with its source.

```text
identical text block in prompt.md
identical text block in quote-BFL-118.md
identical text block in project-instruction-PI-07.md
identical process/summary.json
equal rubric.json, after dropping cascade_check, crops and solved_by_opus_screen1
equal golden.json, apart from the filled location and topic
```

## Truth reads

A script compared both readers cell by cell and the totals with the rubric.

```text
per-sheet cells equal: 18 sheets x 11 columns = 198
totals equal the rubric: 125 / 55 / 65 / 40 / 13 / 26 / 6 / 3 / 20 / 8 / 36 and base 132799
```

## Generated tables

`node process/make-tables.mjs --check`

```text
same rubric.md
same 05-local-probe.md
same 07-rubric-and-cascade.md
same README.md
```

## Overlap check

The build checked `keys.json` against a private list.

```text
RESULT PASS
```

## Banned-term and number scan

`python -I ops/nda-scan.py case-files/expert-task-02`

```text
POPULATION files_found=19 scanned=19 skipped_binary=0 unreadable=0
RESULT PASS banned=0 uncleared_4digit=0 unreadable=0
```

## Filler scan

`node ops/placeholder-scan.mjs` on each file in this folder

```text
PLACEHOLDER-SCAN files=19 hits=0 PASS
```

## Files

The folder holds 19 files. 0 of them are an image, a PDF or another binary.

```text
LICENSE-NOTE.md
README.md
grader/grade.mjs
grader/grade.test.mjs
grader/rubric.json
process/01-source-and-sheet-map.md
process/02-concept-card.md
process/03-truth-reads.md
process/04-blind-solve-and-review.md
process/05-local-probe.md
process/06-gates.md
process/07-rubric-and-cascade.md
process/make-tables.mjs
process/summary.json
sample-task/golden.json
sample-task/project-instruction-PI-07.md
sample-task/prompt.md
sample-task/quote-BFL-118.md
sample-task/rubric.md
```
