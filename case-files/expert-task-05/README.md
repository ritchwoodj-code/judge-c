# Case file 05: fire pump submittal with unit conversions

PUBLISHED AS MEASURED ON 30 NOV 2026

The author published this case file as measured on 30 Nov 2026, so any fix goes to v2. No outside reviewer has accepted it.

AI agents drafted the submittal, the rubric and both truth reads under Joseph Ritchwood's direction. No human expert has reviewed this case file yet. Where this folder says the author, it means Joseph Ritchwood directing those agents.

Public notice: https://sam.gov/opp/aecb0764100d49b2b616f177dac02ed0/view

## The task

A model acts as a construction administrator on a fire pump replacement. It checks a contractor's submittal against 7 drawing sheets, 2 spec sections and an amendment. It writes a review and an `answer.json`, and the grader scores only `answer.json`.

The project is Replace Fire Pumps, VA project 503-19-109, in Altoona, Pennsylvania.

AI agents drafted submittal FP-07 for this task under Joseph Ritchwood's direction. Its contractor is fictional. The package holds no other authored instruction besides the prompt. This folder ships text only, and `LICENSE-NOTE.md` lists the public pages a reader needs.

## What the scores show

<!-- scores: make-tables.mjs writes this block -->

| Model | Runs | Step-limit runs | Scores | Mean, all runs | Mean without step-limit runs | Runs in the second mean |
| --- | --- | --- | --- | --- | --- | --- |
| opus | 3 | 0 | 100, 100, 100 | 100.0 | 100.0 | 3 |
| sonnet | 3 | 0 | 100, 100, 100 | 100.0 | 100.0 | 3 |
| haiku | 3 | 0 | 100, 100, 100 | 100.0 | 100.0 | 3 |

The opus model scored 100 on 3 of 3 runs, with a mean of 100.0 over all runs. The sonnet model scored 100 on 3 of 3 runs, with a mean of 100.0 over all runs. The haiku model scored 100 on 3 of 3 runs, with a mean of 100.0 over all runs.

No run hit the step limit, so both means match. Every model solved the task with a full score on every run. The task doesn't separate these models, and the scores don't support calling it hard.

The largest share of points one named mistake can cost is 60.0%. That is above the author's 30% line. With the output format right, the largest share is 32.0%, which is above that line. The largest share for named skipped work is 84.0%, which is above that line.

<!-- scores end -->

## Known limits

- Some single mistakes cost more points than the author's line allows. `process/07-rubric-and-cascade.md` gives each share, and the author published those shares as measured on 30 Nov 2026, so any fix goes to v2.
- A model can pass R1 by copying the FP-07 value, as `process/07-rubric-and-cascade.md` records.
- AI agents did both truth reads and the blind solve. Four AI agents ran a blind mock review on 27 Nov 2026, and `process/04-blind-solve-and-review.md` gives each finding.
- Reader 2 had read the author's candidate list, which printed some of the graded facts. `process/03-truth-reads.md` lists them.
- Reader 2 solved revision 1, and nobody ran a blind solve of revision 2.
- The prompt asks for `review.md`, but the grader doesn't score it or the action on each submittal line.
- The harness line before the prompt names `answer.md`, but the grader reads `answer.json`, and every run that had answers wrote `answer.json`.
- FP-07 prints the right value for R1, R5, R7 and R10.

## What is in this folder

- `sample-task/` holds the prompt, the submittal, the rubric table and the golden answer.
- `grader/` holds the grader, its rubric file and its tests.
- `process/` holds the trail from source to gates.

To run the tests, use `node --test grader/grade.test.mjs`. To check the generated tables, use `node process/make-tables.mjs --check`.
