# Case file 02: fire alarm device quote

PUBLISHED AS MEASURED ON 30 NOV 2026

The author published this case file as measured on 30 Nov 2026, so any fix goes to v2. No outside reviewer has accepted it.

AI agents drafted the submittal (quote BFL-118 and Project Instruction PI-07), the rubric and both truth reads under Joseph Ritchwood's direction. No human expert has reviewed this case file yet. Where this folder says the author, it means Joseph Ritchwood directing those agents.

## The task

A model acts as a construction administrator on a fire alarm upgrade. It checks a subcontractor's device quote against 18 plan sheets, Section 28 31 00 and an authored project instruction. It writes a memo and an `answer.json`, and the grader scores only `answer.json`.

The project is Temple Upgrade Fire Alarm Phase II, VA project 674-22-801, at the Olin E. Teague VAMC in Temple, Texas. The public notice is https://sam.gov/opp/7f36ee35fe474dc9979f1e6865724f01/view.

AI agents drafted quote BFL-118 and Project Instruction PI-07 for this task under Joseph Ritchwood's direction. Both are fictional, and the VA issued neither one. This folder ships text only, and `LICENSE-NOTE.md` lists the public pages a reader needs.

## What the scores show

<!-- scores: make-tables.mjs writes this block -->

| Model | Runs | Scores rev 2 | Mean rev 2 | Scores rev 3 | Mean rev 3 |
| --- | --- | --- | --- | --- | --- |
| opus | 3 | 81.3, 85.4, 81.3 | 82.7 | 86.7, 91.1, 86.7 | 88.2 |
| sonnet | 3 | 0, 0, 0 | 0.0 | 0, 0, 0 | 0.0 |
| haiku | 3 | 0, 0, 0 | 0.0 | 0, 0, 0 | 0.0 |

The probe ran on revision 2. On 29 Nov 2026 the author rescored the saved answers on revision 3 and ran no model again.

No model scored 100 on any of the 9 runs under either revision. The opus mean is 82.7 on revision 2 and 88.2 on revision 3. The sonnet mean is 0.0 on revision 2 and 0.0 on revision 3. The haiku mean is 0.0 on revision 2 and 0.0 on revision 3. 0 runs ended at the step limit.

The opus model passed every number row on 3 of 3 runs. Every point it lost was on a question row. On revision 2 it lost Q1, Q8, Q9 on all 3 runs. On revision 3 it lost Q8, Q9a, Q9b, Q9c on all 3 runs.

The largest share of points one named mistake can cost is 57.8%. That is above the author's 30% line. On revision 2 that share was 60.4%.

<!-- scores end -->

The zeros are mostly unfinished work, not wrong counts. No run hit the step limit. Each zero run's closing message gives its own reason.

- Sonnet run 1 left null in every number field and an empty question list. It reviewed 2 sheets. It said it couldn't count small symbols by eye without guessing, and its symbol matching failed.
- Sonnet run 2 left no `answer.json` and stopped at 14 turns. It said it got through one sheet at reduced size and couldn't count reliably. It asked for a session with enough steps to go sheet by sheet.
- Sonnet run 3 left no `answer.json` and stopped at 7 turns. It said the counting "doesn't fit in 30 steps".
- Haiku run 1 left null in every number field and an empty question list. It said it couldn't reliably count the devices on all 18 sheets.
- Haiku run 2 repeated the quoted quantities and the quoted total. Its memo says it hadn't verified any quantity. It said it couldn't count reliably at the scale it could view.
- Haiku run 3 left null in every number field and sent 4 questions. None of them matches a rubric row. It blamed the resolution at which the full sheets display.

These zeros don't show that the counting is beyond a model, because opus counted every line under the same setup. The scores for sonnet and haiku mostly measure whether they finished.

## Known limits

- One mistake can cost more points than the author's line allows. `process/07-rubric-and-cascade.md` gives each share, and the author published those shares as measured on 30 Nov 2026, so any fix goes to v2.
- H1 sums nine lines, and several number rows share one split. So the rows aren't independent.
- Revision 3 checks the Q7 and Q11 count patterns against the `question` field alone. A paragraph number such as 3.2.F in `sheet_b` no longer supplies a count.
- The question matchers are text patterns, so a correct question that leaves out the room number can fail.
- A long question list carries no penalty.
- The author's own fairness check called Q9 doubtful, because PI-07 item 5 already settles the price.
- The bid general notes say not to use the drawings for device counts. PI-07 item 1 overrides that for this review.
- The prompt asks for `review_memo.md`, but the grader doesn't score it.
- The harness line before the prompt names `answer.md`, but the grader reads `answer.json`, and every run that had answers wrote `answer.json`.
- Four AI agents ran a blind mock review of revision 2 on 27 Nov 2026 and returned REVISE. `process/04-blind-solve-and-review.md` gives each finding and the lead's ruling on it.
- AI agents did both truth reads.

## What is in this folder

- `sample-task/` holds the prompt, the quote, the project instruction, the rubric table and the golden answer.
- `grader/` holds the grader, its rubric file and its tests.
- `process/` holds the trail from source to gates.

To run the tests, use `node --test grader/grade.test.mjs`. To check the generated tables, use `node process/make-tables.mjs --check`.
