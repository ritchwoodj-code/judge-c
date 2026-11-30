# Case file 04: elevator car schedule

PUBLISHED AS MEASURED ON 30 NOV 2026

The author published this case file as measured on 30 Nov 2026, so any fix goes to v2. No outside reviewer has accepted it.

AI agents drafted the submittal, the rubric and both truth reads under Joseph Ritchwood's direction. No human expert has reviewed this case file yet. Where this folder says the author, it means Joseph Ritchwood directing those agents.

## The task

A model acts as an architect's construction administrator on an elevator replacement. It checks a contractor's car schedule against drawing sheets, a spec section and two sets of RFI answers. It writes a review and an `answer.json`, and the grader scores only `answer.json`.

The project is Replace Elevators Bldgs 1 and 22, VA project 655-16-110, in Saginaw, Michigan. The public notice is https://sam.gov/opp/49055ddc36a4411f8ac656eb5d1aa92a/view.

AI agents drafted submittal ES-03 for this task under Joseph Ritchwood's direction. Its contractor is fictional. The package holds no other authored instruction. This folder ships text only, and `LICENSE-NOTE.md` lists the public pages a reader needs.

## What the scores show

<!-- scores: make-tables.mjs writes this block -->

| Model | Runs | Scores | Mean |
| --- | --- | --- | --- |
| opus | 3 | 100, 100, 100 | 100.0 |
| sonnet | 3 | 100, 100, 100 | 100.0 |
| haiku | 3 | 66.7, 100, 57.1 | 74.6 |

The opus model scored 100 on 3 of 3 runs, with a mean of 100.0. The sonnet model scored 100 on 3 of 3 runs, with a mean of 100.0. The haiku model scored 100 on 1 of 3 runs, with a mean of 74.6. 0 runs hit the step limit.

The largest share of points one named mistake can cost is 38.1%. That is above the author's 30% line.

<!-- scores end -->

The opus and sonnet models solved the task with a full score on every run. The scores don't support calling this task hard. The haiku runs that lost points lost most of them on which car a section view shows.

## Known limits

- One mistake can cost more points than the author's line allows. `process/07-rubric-and-cascade.md` gives each share, and the author published those shares as measured on 30 Nov 2026, so any fix goes to v2.
- The prompt asks for `review.md`, but the grader doesn't score it, the action on the submittal or the questions for the Contracting Officer.
- The harness line before the prompt names `answer.md`, but the grader reads `answer.json`, and every run that had answers wrote `answer.json`.
- The R11 source is the A-102 and EP103 label key "OLD P22-2 / NEW E" plus P00005 2.a, though the rubric cell cites ED103 and EP103.
- R12 accepts "either", but that answer doesn't settle a mixed set, which is a Contracting Officer question.
- Line 4 of ES-03 prints the value that R9 expects, and some field names hint that sheets conflict.
- A model that copies ES-03 into the fields passes R3, R9 and R13, as `process/07-rubric-and-cascade.md` records.
- A model that answers E on every car field earns 8 of 21 points, as `process/07-rubric-and-cascade.md` records.
- The author didn't read Amendment 0005, and the model's package leaves it out.
- AI agents did both truth reads, the blind solve and the mock review. Four AI agents ran a second, blind mock review on 27 Nov 2026.

## What is in this folder

- `sample-task/` holds the prompt, the submittal, the rubric table and the golden answer.
- `grader/` holds the grader, its rubric file and its tests.
- `process/` holds the trail from source to gates.

To run the tests, use `node --test grader/grade.test.mjs`. To check the generated tables, use `node process/make-tables.mjs --check`.
