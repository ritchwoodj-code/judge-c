# Case file 06: sprinkler head submittal typed by the ceiling plan

PUBLISHED AS MEASURED ON 3 DEC 2026

The author published this case file as measured on 3 Dec 2026, so any fix goes to v2. No outside reviewer has accepted it.

AI agents drafted the specification supplement, the submittal, the prompt, the golden memo, the rubric, the cascade check and the crux under Joseph Ritchwood's direction. The agents rebuilt the task on a public SAM.gov drawing set. AI agents also ran the blind reviews and graded the runs. No human expert has reviewed this case file yet. Where this folder says the author, it means Joseph Ritchwood directing those agents.

Public notice: https://sam.gov/opp/552083cd37cc43d4b2300c7b6d52b729/view

## The task

A model acts as the architect's construction administrator on a locker room repair. It reviews a subcontractor's sprinkler head submittal against 29 drawing sheets and a specification supplement. It writes its review as `head-submittal-review.docx`.

The project is the repair and renovation of Building 27 at the Defense Supply Center Columbus in Columbus, Ohio. The US Army Corps of Engineers, Louisville District, posted the bid set.

The model has to type each of 53 new heads by the ceiling drawn above it on the reflected ceiling plan. It then prices the corrected schedule and lists three open questions for the design team. `sample-task/crux.md` explains why the plan symbols point the wrong way at five heads.

AI agents drafted the specification supplement and the submittal for this task under Joseph Ritchwood's direction. Hollins Ridge Fire Protection, Inc. is a fictional company. `LICENSE-NOTE.md` lists the public pages a reader needs.

## What the scores show

An Opus model scored 36.4, 27.3 and 27.3 on three runs. The mean is 30.3.

The author measured the runs with a local command-line harness. Each run had 30 steps, vision on, and its own private copy of the 8 reference files. A separate AI grading agent graded each run's review text against `sample-task/rubric.md`. `results.md` gives the per-row table and the arithmetic.

- All three runs missed rows 6, 7 and 8, the three RFIs.
- Two of three runs missed the Storage 1301 heads and the corrected total.
- No run fired the deduction in row 9.

Two runs had close calls. The most lenient reading gives 54.5, 45.5 and 27.3, a mean of 42.4. `results.md` explains each one.

## Known limits

- The author measured an earlier version of the prompt first. Its runs scored 18.2, 9.1 and 36.4, a mean of 21.2. The author changed one scope sentence that conflicted with row 6, and those runs don't count.
- Three earlier runs escaped their folder with a relative path and read files outside it, so the author voided them. A fourth run stopped when the machine ran low on memory. None of them counts.
- An AI agent graded each run, and no second grader checked those grades.
- The model got the Plans-0000 sheets. Amendment 003 later reissued five of them, and `LICENSE-NOTE.md` records why no graded fact changed.
- Three runs give a wide margin of error. One close call on row 6 decides whether run 1 lands under 50.

## What is in this folder

- `sample-task/` holds the prompt, the golden memo, the rubric, the crux and the cascade check.
- `references/` holds the two Word files that AI agents drafted under Joseph Ritchwood's direction, which the model got as references.
- `results.md` holds the three scores and the per-row pass and fail table.
- `LICENSE-NOTE.md` says where the drawings came from and how to get them.
