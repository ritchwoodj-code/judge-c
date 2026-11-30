# 06 Gates

AI agents drafted the submittal, the rubric and both truth reads under Joseph Ritchwood's direction. No human expert has reviewed this case file yet. Where this folder says the author, it means Joseph Ritchwood directing those agents.

This note holds only checks that the build ran, with their output. The build left out test durations.

## Grader test

`node --test grader/grade.test.mjs`

```text
31 passed, 0 failed
✔ golden scores 100
✔ empty scores 0
✔ R1 wrong alone fails only R1
✔ R2 wrong alone fails only R2
✔ R3 wrong alone fails only R3
✔ R4 wrong alone fails only R4
✔ R5 wrong alone fails only R5
✔ R6 wrong alone fails only R6
✔ R7 wrong alone fails only R7
✔ R8 wrong alone fails only R8
✔ R9 wrong alone fails only R9
✔ R10 wrong alone fails only R10
✔ R11 wrong alone fails only R11
✔ R12 wrong alone fails only R12
✔ R13 wrong alone fails only R13
✔ R14 wrong alone fails only R14
✔ R15 wrong alone fails only R15
✔ R16 wrong alone fails only R16
✔ R17 wrong alone fails only R17
✔ R18 wrong alone fails only R18
✔ weights sum to 25 over 18 rows
✔ golden keys equal rubric keys
✔ the prompt names every key
✔ null scores 0
✔ blank text scores 0
✔ number strings pass
✔ case, spaces and underscores do not change a text match
✔ a unit in a number field loses that row: units on all 12 number rows give 10/25
✔ R4 tolerance is 0.1 both ways
✔ R5 tolerance is 1 both ways
✔ the command line prints 25/25 = 100.0% for golden
ℹ tests 31
ℹ pass 31
ℹ fail 0
```

## Grader parity

The build ran the package grader and `grader/grade.mjs` on 34 answer files and compared the output. The files are 24 test answers, 9 saved probe answers and the published golden. The probe lines give no score, because every score here comes from `summary.json`.

```text
identical empty: 0/25 = 0.0%
identical gc501-trusted: 21/25 = 84.0%
identical golden: 25/25 = 100.0%
identical number-strings: 25/25 = 100.0%
identical submittal-accepted: 4/25 = 16.0%
identical units-in-place: 10/25 = 40.0%
identical wrong-R1: 24/25 = 96.0%
identical wrong-R10: 24/25 = 96.0%
identical wrong-R11: 23/25 = 92.0%
identical wrong-R12: 23/25 = 92.0%
identical wrong-R13: 23/25 = 92.0%
identical wrong-R14: 23/25 = 92.0%
identical wrong-R15: 24/25 = 96.0%
identical wrong-R16: 24/25 = 96.0%
identical wrong-R17: 24/25 = 96.0%
identical wrong-R18: 24/25 = 96.0%
identical wrong-R2: 23/25 = 92.0%
identical wrong-R3: 23/25 = 92.0%
identical wrong-R4: 23/25 = 92.0%
identical wrong-R5: 24/25 = 96.0%
identical wrong-R6: 24/25 = 96.0%
identical wrong-R7: 24/25 = 96.0%
identical wrong-R8: 24/25 = 96.0%
identical wrong-R9: 24/25 = 96.0%
identical opus run 1 try 1 answer.json
identical opus run 2 try 1 answer.json
identical opus run 3 try 1 answer.json
identical sonnet run 1 try 1 answer.json
identical sonnet run 2 try 1 answer.json
identical sonnet run 3 try 1 answer.json
identical haiku run 1 try 1 answer.json
identical haiku run 2 try 1 answer.json
identical haiku run 3 try 1 answer.json
identical published golden: 25/25 = 100.0%
```

## Byte compares

The build compared each copied file and text block with its source.

```text
identical grader/rubric.json
identical sample-task/golden.json
identical process/summary.json
identical text block in prompt.md
identical text block in submittal-FP-07.md
```

## Truth reads

A script compared both readers in `03-truth-reads.md` with the rubric.

```text
both reader values equal the rubric on 18 of 18 rows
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

`python -I ops/nda-scan.py case-files/expert-task-05`

```text
POPULATION files_found=18 scanned=18 skipped_binary=0 unreadable=0
RESULT PASS banned=0 uncleared_4digit=0 unreadable=0
```

## Filler scan

`node ops/placeholder-scan.mjs` on each file in this folder

```text
PLACEHOLDER-SCAN files=18 hits=0 PASS
```

## Files

The folder holds 18 files. 0 of them are an image, a PDF or another binary.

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
sample-task/prompt.md
sample-task/rubric.md
sample-task/submittal-FP-07.md
```
