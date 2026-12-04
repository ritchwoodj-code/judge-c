# Case file 07: access control devices on a plan with no door marks

PUBLISHED AS MEASURED ON 3 DEC 2026

The author published this case file as measured on 3 Dec 2026, so any fix goes to v2. No outside reviewer has accepted it.

AI agents drafted the specification section, the submittal, the prompt, the golden memo, the rubric, the cascade check and the crux under Joseph Ritchwood's direction. The agents rebuilt the task on a public SAM.gov drawing set. AI agents also ran the blind reviews and graded the runs. No human expert has reviewed this case file yet. Where this folder says the author, it means Joseph Ritchwood directing those agents.

Public notice: https://sam.gov/opp/00d6a747f7054be3841f867c67bc193b/view

## The task

A model acts as the architect's construction administrator on a ranger station replacement. It reviews a security integrator's door device schedule and price against 26 drawing sheets and a specification section. It writes its review as `access-device-submittal-review.docx`.

The project is the BLM Cahuilla Ranger Station Replacement in California. The Bureau of Land Management posted the bid set.

The model has to find ten doors on a security plan that carries no door marks. It reads three small symbols at each door, prices the corrected device list and lists open questions for the design team. `sample-task/crux.md` explains why the hardware set notes point the wrong way at nine of the ten doors.

AI agents drafted the specification section and the submittal for this task under Joseph Ritchwood's direction. Tamarisk Point Security Systems, LLC is a fictional company. `LICENSE-NOTE.md` lists the public pages a reader needs.

## What the scores show

An Opus model scored 11.1, 50.0 and 33.3 on three runs. The mean is 31.5.

The author measured the runs with a local command-line harness. Each run had 30 steps, vision on, and its own private copy of the 8 reference files. A separate AI grading agent graded each run's review text against `sample-task/rubric.md`. `results.md` gives the per-row table and the arithmetic.

- All three runs missed rows 6, 7, 8 and 9, four of the six RFIs.
- One run left out the turned switch symbols and priced $17,404.00, which the rubric fails by name.
- No run fired the deduction in row 10.

Two runs had close calls. The most lenient reading gives 27.8, 50.0 and 38.9, a mean of 38.9. `results.md` explains each one.

## Known limits

- The author measured an earlier version first, and it scored over 50. Its runs scored 72.2, 61.1 and 61.1, a mean of 64.8.
- After that measurement the author changed the rubric. The author merged three count rows into row 2 and added cross-sheet RFI rows. The scores above come from fresh runs on the changed package. A reader should weigh that change, since the author saw scores before revising.
- Run 2 scored exactly 50.0, which sits at the author's line, not under it.
- An AI agent graded each run, and no second grader checked those grades.
- `sample-task/cascade-check.md` records two cases that cost 6 of 18 (33.3%), over the author's 30% line. The author treats both as failed reviews, not single misreads.

## What is in this folder

- `sample-task/` holds the prompt, the golden memo, the rubric, the crux and the cascade check.
- `references/` holds the two Word files that AI agents drafted under Joseph Ritchwood's direction, which the model got as references.
- `results.md` holds the three scores and the per-row pass and fail table.
- `LICENSE-NOTE.md` says where the drawings came from and how to get them.
