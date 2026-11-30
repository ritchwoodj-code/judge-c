# 06 Gates

AI agents drafted the submittal, the rubric and both truth reads under Joseph Ritchwood's direction. No human expert has reviewed this case file yet. Where this folder says the author, it means Joseph Ritchwood directing those agents.

This note holds only checks that the build ran, with their output. The build left out test durations.

## Grader test

`node --test grader/grade.test.mjs`

```text
22 passed, 0 failed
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
✔ weights sum to total_points
✔ golden keys equal rubric keys
✔ the prompt names every key
✔ case, outer spaces and underscores do not change a match
✔ a changed word fails
✔ the command line prints 21/21 = 100.0% for golden
ℹ tests 22
ℹ pass 22
ℹ fail 0
```

## Grader parity

The build ran the package grader and `grader/grade.mjs` on 6 answer files and compared the output.

```text
identical golden: 21/21 = 100.0%
identical empty: 0/21 = 0.0%
identical section-side-misread: 15/21 = 71.4%
identical m102-trusted: 19/21 = 90.5%
identical units-in-place: 19/21 = 90.5%
identical text-only: 7/21 = 33.3%
```

## Byte compares

The build compared each copied file and text block with its source.

```text
identical grader/rubric.json
identical sample-task/golden.json
identical process/summary.json
identical text block in prompt.md
identical text block in submittal-ES-03.md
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

`python -I ops/nda-scan.py case-files/expert-task-04`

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
sample-task/submittal-ES-03.md
```
