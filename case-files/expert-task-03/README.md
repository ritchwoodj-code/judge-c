# Case file 03: door hardware and hold-open devices

PUBLISHED AS MEASURED ON 30 NOV 2026

The author published this case file as measured on 30 Nov 2026, so any fix goes to v2. No outside reviewer has accepted it.

AI agents drafted the submittal, the rubric and both truth reads under Joseph Ritchwood's direction. No human expert has reviewed this case file yet. Where this folder says the author, it means Joseph Ritchwood directing those agents.

## The task

A model acts as a construction administrator on a fire and smoke door upgrade. It checks a contractor's submittal against 34 drawing sheets, a spec section and an amendment. It writes a review and an `answer.json`, and the grader scores only `answer.json`.

The project is Upgrade Fire Systems and Doors, VA project 504-19-102, in Amarillo, Texas. The public notice is https://sam.gov/opp/cf73ded15f4541b9b51439e8c751cfb3/view.

AI agents drafted submittal DH-04 for this task under Joseph Ritchwood's direction. Its contractor is fictional. The package holds no other authored instruction besides the prompt. This folder ships text only, and `LICENSE-NOTE.md` lists the public pages a reader needs.

## What the scores show

<!-- scores: make-tables.mjs writes this block -->

| Model | Runs | Step-limit runs | Scores | Mean, all runs | Mean without step-limit runs | Runs in the second mean |
| --- | --- | --- | --- | --- | --- | --- |
| opus | 3 | 0 | 100, 100, 100 | 100.0 | 100.0 | 3 |
| sonnet | 3 | 2 | 0, 87.5, 0 | 29.2 | 87.5 | 1 |
| haiku | 3 | 0 | 62.5, 62.5, 58.3 | 61.1 | 61.1 | 3 |

The opus model scored 100 on 3 of 3 runs, with a mean of 100.0 over all runs. The sonnet model scored 100 on 0 of 3 runs, with a mean of 29.2 over all runs. The haiku model scored 100 on 0 of 3 runs, with a mean of 61.1 over all runs.

Without its 2 step-limit runs, the sonnet mean is 87.5, and that mean rests on 1 run. The haiku model lost R2, R3, R4 and R6 on every run.

This table shows what each uncounted try would change.

| Model | Reading | Scores | Mean |
| --- | --- | --- | --- |
| sonnet | the counted runs, under the step-limit rule | 0, 87.5, 0 | 29.2 |
| sonnet | try 3 counted as run 1 | 100, 87.5, 0 | 62.5 |
| sonnet | void try 1 counted as run 2 | 0, 66.7, 0 | 22.2 |
| haiku | the counted runs, under the step-limit rule | 62.5, 62.5, 58.3 | 61.1 |
| haiku | void try 1 counted as run 2 | 62.5, 87.5, 58.3 | 69.4 |

The largest share of points one named misread can cost is 20.8%. That is not above the author's 30% line. The largest share for named skipped work is 83.3%, which is above that line.

<!-- scores end -->

The opus model solved the task with a full score on every run. The scores don't support calling this task hard. The zeros in the sonnet row are runs that ended at the step limit with no answer.

Sonnet run 1 needs a disclosure. Its tries 1 and 2 ended at the step limit, and its try 3 finished with a full score. The step-limit rule changed at 16:10 while try 3 was finishing, so try 1 counts as run 1. An earlier internal note wrongly said that the lead stopped try 3. The two later void runs came from the temp folder that try 3 left. The table above gives the mean under each reading, and `process/05-local-probe.md` gives every try and its reason.

## Known limits

- Skipped work can cost more points than the author's line allows. `process/07-rubric-and-cascade.md` gives each share, and the author published those shares as measured on 30 Nov 2026, so any fix goes to v2.
- The author set the step-limit rule after 2 such runs on this case file, so the table gives each mean both ways.
- The prompt asks for `review.md`, but the grader doesn't score it or the action on each submittal line.
- The harness line before the prompt names `answer.md`, but the grader reads `answer.json`, and every run that had answers wrote `answer.json`.
- Spec 2.2.H says "1 inch on pairs", and a reader could take that as 39.5 in per leaf instead of the 39 in that R15 expects.
- Lines 4, 9 and 15 of DH-04 print values that R4, R10 and R16 expect. Line 6 is right for 29-SD1 only.
- AI agents did both truth reads and the blind solve. Four AI agents ran a blind mock review on 27 Nov 2026, and `process/04-blind-solve-and-review.md` gives each finding.

## What is in this folder

- `sample-task/` holds the prompt, the submittal, the rubric table and the golden answer.
- `grader/` holds the grader, its rubric file and its tests.
- `process/` holds the trail from source to gates.

To run the tests, use `node --test grader/grade.test.mjs`. To check the generated tables, use `node process/make-tables.mjs --check`.
