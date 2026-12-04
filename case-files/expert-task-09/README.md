# Case file 09: hydraulic elevator submittal and cross-sheet questions

PUBLISHED AS MEASURED ON 3 DEC 2026

The author published this case file as measured on 3 Dec 2026, so any fix goes to v2. No outside reviewer has accepted it.

AI agents drafted the specification excerpt, the submittal, the prompt, the golden memo, the rubric, the cascade check and the crux under Joseph Ritchwood's direction. The agents rebuilt the task on a public SAM.gov drawing set. AI agents also ran the blind reviews and graded the runs. No human expert has reviewed this case file yet. Where this folder says the author, it means Joseph Ritchwood directing those agents.

Public notice: https://sam.gov/opp/c4410b042e324df3b093096a572980a0/view

## The task

A model acts as the architect's construction administrator on a visitor center rehabilitation. It reviews an elevator installer's product data and layout submittal against 32 drawing sheets and a specification excerpt. It writes its review as `elevator-submittal-review.docx`.

The project is the rehabilitation of the visitor center at Fort Donelson National Battlefield in Dover, Tennessee. The National Park Service posted the bid set.

The model has to read the elevator sheet well enough to see a walk-through car. It then lists four open questions at the hoistway that sit on structural, mechanical, plumbing and electrical sheets. `sample-task/crux.md` explains why no single sheet shows any of them.

AI agents drafted the specification excerpt and the submittal for this task under Joseph Ritchwood's direction. Bramblegate Elevator Company, LLC is a fictional company. `LICENSE-NOTE.md` lists the public pages a reader needs.

## What the scores show

An Opus model scored 30.0, 30.0 and 30.0 on three runs. The mean is 30.0.

The author measured the runs with a local command-line harness. Each run had 30 steps, vision on, and its own private copy of the 9 reference files. A separate AI grading agent graded each run's review text against `sample-task/rubric.md`. `results.md` gives the per-row table and the arithmetic.

- Every run passed the action and the walk-through car, rows 1 and 2.
- Every run missed all four cross-sheet RFIs, rows 3 to 6.
- No run fired the deduction in row 7.

Run 1 had one close call, on row 4. The most lenient reading gives 50.0, 30.0 and 30.0, a mean of 36.7. `results.md` explains it.

## Known limits

- Rows 1 and 2 carry 3 of 10 points (30.0%), and every run passed them. All three measured scores equal that floor.
- `sample-task/cascade-check.md` records one single mistake that costs exactly 3 of 10 (30.0%), at the author's line.
- An AI agent graded each run, and no second grader checked those grades.
- Amendment 0003 answers two questions a reviewer might raise. `LICENSE-NOTE.md` records that the rubric no longer grades either one.

## What is in this folder

- `sample-task/` holds the prompt, the golden memo, the rubric, the crux and the cascade check.
- `references/` holds the two Word files that AI agents drafted under Joseph Ritchwood's direction, which the model got as references.
- `results.md` holds the three scores and the per-row pass and fail table.
- `LICENSE-NOTE.md` says where the drawings came from and how to get them.
