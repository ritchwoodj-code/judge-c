# Case file 08: receptacle counts and the demolition plan

PUBLISHED AS MEASURED ON 3 DEC 2026

The author published this case file as measured on 3 Dec 2026, so any fix goes to v2. No outside reviewer has accepted it.

AI agents drafted the specification part, the submittal, the prompt, the golden memo, the rubric, the cascade check and the crux under Joseph Ritchwood's direction. The agents rebuilt the task on a public SAM.gov drawing set. AI agents also ran the blind reviews and graded the runs. No human expert has reviewed this case file yet. Where this folder says the author, it means Joseph Ritchwood directing those agents.

Public notice: https://sam.gov/opp/8f0c90b43099494cb8a8201cd475406f/view

## The task

A model acts as the architect's construction administrator on a clinic renovation. It reviews an electrical subcontractor's receptacle schedule against 26 drawing sheets and a specification part. It writes its review as `receptacle-submittal-review.docx`.

The project is the renovation of wards 2K and 2B for optometry and ophthalmology at the Birmingham VA Medical Center, VA project 521-24-102. The VA posted the bid set.

The model has to count 285 new receptacle symbols in five types on two raster power plans. It then prices the corrected schedule and lists open questions for the design team. `sample-task/crux.md` explains why two graded questions sit on the demolition plan, where a count never sends anyone.

AI agents drafted the specification part and the submittal for this task under Joseph Ritchwood's direction. Ruffner Ridge Electric, LLC is a fictional company. `LICENSE-NOTE.md` lists the public pages a reader needs.

## What the scores show

An Opus model scored 28.6, 28.6 and 28.6 on three runs. The mean is 28.6.

The author measured the runs with a local command-line harness. Each run had 30 steps, vision on, and its own private copy of the 13 reference files. A separate AI grading agent graded each run's review text against `sample-task/rubric.md`. `results.md` gives the per-row table and the arithmetic.

- Every run passed the action and the three RFIs on printed general notes, rows 1, 4, 5 and 6.
- Run 1 gave no corrected quantities, run 2 corrected only the GFCI count, and run 3 miscounted four item types.
- All three runs missed rows 7, 8 and 9.
- No run fired either deduction.

Each run had one close call, on row 9. The most lenient reading gives 42.9 on every run, a mean of 42.9. `results.md` explains it.

## Known limits

- Rows 1, 4, 5 and 6 carry 4 of 14 points (28.6%), and every run passed them. All three measured scores equal that floor.
- Row 9 grades a location-specific fact. Each run raised the missing ground fault device in general terms but never tied it to the OPH Imaging lavatories. A reader could argue for partial credit there.
- An AI agent graded each run, and no second grader checked those grades.
- Addendum No. 001 later reissued several sheets the model got. `LICENSE-NOTE.md` records why no graded fact changed.

## What is in this folder

- `sample-task/` holds the prompt, the golden memo, the rubric, the crux and the cascade check.
- `references/` holds the two Word files that AI agents drafted under Joseph Ritchwood's direction, which the model got as references.
- `results.md` holds the three scores and the per-row pass and fail table.
- `LICENSE-NOTE.md` says where the drawings came from and how to get them.
