# 06 Gates

AI agents drafted the submittal, the rubric and both truth reads under Joseph Ritchwood's direction. No human expert has reviewed this case file yet. Where this folder says the author, it means Joseph Ritchwood directing those agents.

This note holds only checks that the build ran, with their output. The build left out test durations.

## Grader test

`node --test grader/grade.test.mjs`

```text
27 passed, 0 failed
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
✔ weights sum to 24 over 16 rows
✔ golden keys equal rubric keys
✔ the prompt names every key
✔ null scores 0, including the rows that expect 0
✔ blank text scores 0, including the rows that expect 0
✔ number strings pass
✔ case, spaces and underscores do not change a text match
✔ a number with a unit fails
✔ the command line prints 24/24 = 100.0% for golden
ℹ tests 27
ℹ pass 27
ℹ fail 0
```

## Grader parity

The build ran the package grader and `grader/grade.mjs` on 37 answer files and compared the output. The files are 27 test answers, 9 saved probe answers and the published golden. Two of the saved answers come from voided tries. The probe lines give no score, because every score here comes from `summary.json`.

```text
identical all-nearest-wrong: 0/24 = 0.0%
identical amendment-ignored: 20/24 = 83.3%
identical blank-and-null: 0/24 = 0.0%
identical case-and-space: 24/24 = 100.0%
identical earlier-sheet-copy: 22/24 = 91.7%
identical empty: 0/24 = 0.0%
identical golden: 24/24 = 100.0%
identical keynote-trusted: 19/24 = 79.2%
identical new-existing-ignored: 20/24 = 83.3%
identical number-strings: 24/24 = 100.0%
identical submittal-accepted: 4/24 = 16.7%
identical wrong-R1: 22/24 = 91.7%
identical wrong-R10: 23/24 = 95.8%
identical wrong-R11: 22/24 = 91.7%
identical wrong-R12: 23/24 = 95.8%
identical wrong-R13: 23/24 = 95.8%
identical wrong-R14: 23/24 = 95.8%
identical wrong-R15: 22/24 = 91.7%
identical wrong-R16: 23/24 = 95.8%
identical wrong-R2: 22/24 = 91.7%
identical wrong-R3: 22/24 = 91.7%
identical wrong-R4: 23/24 = 95.8%
identical wrong-R5: 22/24 = 91.7%
identical wrong-R6: 22/24 = 91.7%
identical wrong-R7: 23/24 = 95.8%
identical wrong-R8: 23/24 = 95.8%
identical wrong-R9: 22/24 = 91.7%
identical opus run 1 try 1 answer.json
identical opus run 2 try 1 answer.json
identical opus run 3 try 1 answer.json
identical sonnet run 2 try 1 answer.json
identical sonnet run 2 try 2 answer.json
identical haiku run 1 try 1 answer.json
identical haiku run 2 try 1 answer.json
identical haiku run 2 try 2 answer.json
identical haiku run 3 try 1 answer.json
identical published golden: 24/24 = 100.0%
```

## Byte compares

The build compared each copied file and text block with its source.

```text
identical grader/rubric.json
identical sample-task/golden.json
identical text block in prompt.md
identical text block in submittal-DH-04.md
```

The first build also compared `process/summary.json` with its source, when it held only the 9 counted runs. A later fix then rewrote the detail of sonnet run 1 and added 4 uncounted tries. So the file no longer matches that source byte for byte.

## Truth reads

A script compared both readers in `03-truth-reads.md` with the rubric.

```text
both reader values equal the rubric on 16 of 16 rows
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

`python -I ops/nda-scan.py case-files/expert-task-03`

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
sample-task/submittal-DH-04.md
```
