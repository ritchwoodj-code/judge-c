# 05 Local probe

`process/make-tables.mjs` wrote this note from `summary.json`. The author typed no score.

AI agents drafted the submittal (quote BFL-118 and Project Instruction PI-07), the rubric and both truth reads under Joseph Ritchwood's direction. No human expert has reviewed this case file yet. Where this folder says the author, it means Joseph Ritchwood directing those agents.

## Setup

The author ran the Claude models opus, sonnet and haiku on a local command-line harness with vision. Each model had three tools: `Bash`, `Read` and `Write`. It saw the files that `sample-task/prompt.md` lists.

The harness put this text before the prompt on every run, and a blank line separated the two.

> You are to complete that task using the tools provided in 30 steps. Work only from the files in the current directory. Do not read anything outside it. Write your final deliverable to answer.md in the current directory.

The run record gives each run a limit of 30 steps. 0 of these 9 runs ended at that limit. The command line's turn counter isn't the step count, because it passed 30 on the completed opus and haiku runs. This note claims no definition of a step.

The author set the step-limit rule on 24 Nov 2026 at 16:10, after 2 such runs on another case file. The rule counts a run that ends at the limit at the score of the answer it left, or 0 with no answer. The author never retries such a run after that rule. Because the rule came after those 2 runs, this note gives each mean both ways.

Sonnet run 3 had two tries. The audit voided the first try because it used a shared temp entry that already existed. That try left null in every number field. The first try isn't in the summary, and the second try counts.

## Every run

The probe finished 9 of 9 planned runs. The summary has an empty grader detail for 2 runs. Those runs left no `answer.json`, and they score 0.

The probe ran on revision 2, which had 48 points. On 29 Nov 2026 the author rescored the saved answers on revision 3 and ran no model again. Revision 3 has 45 points. Each run keeps its revision 2 score beside its revision 3 score.

| Model | Run | Outcome | Score rev 2 | Rows failed on rev 2 | Score rev 3 | Rows failed on rev 3 |
| --- | --- | --- | --- | --- | --- | --- |
| opus | 1 | completed | 81.3 | Q1, Q6, Q8, Q9 | 86.7 | Q6, Q8, Q9a, Q9b, Q9c |
| opus | 2 | completed | 85.4 | Q1, Q8, Q9 | 91.1 | Q8, Q9a, Q9b, Q9c |
| opus | 3 | completed | 81.3 | Q1, Q6, Q8, Q9 | 86.7 | Q6, Q8, Q9a, Q9b, Q9c |
| sonnet | 1 | completed | 0 | all 19 rows | 0 | all 20 rows |
| sonnet | 2 | completed | 0 | no graded answer | 0 | no graded answer |
| sonnet | 3 | completed | 0 | no graded answer | 0 | no graded answer |
| haiku | 1 | completed | 0 | all 19 rows | 0 | all 20 rows |
| haiku | 2 | completed | 0 | all 19 rows | 0 | all 20 rows |
| haiku | 3 | completed | 0 | all 19 rows | 0 | all 20 rows |

## Per-model means

Under each revision, the first mean counts a step-limit run at its score. The second mean leaves step-limit runs out.

| Model | Runs | Step-limit runs | Scores rev 2 | Mean rev 2, all runs | Mean rev 2 without step-limit runs | Scores rev 3 | Mean rev 3, all runs | Mean rev 3 without step-limit runs |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| opus | 3 | 0 | 81.3, 85.4, 81.3 | 82.7 | 82.7 | 86.7, 91.1, 86.7 | 88.2 | 88.2 |
| sonnet | 3 | 0 | 0, 0, 0 | 0.0 | 0.0 | 0, 0, 0 | 0.0 | 0.0 |
| haiku | 3 | 0 | 0, 0, 0 | 0.0 | 0.0 | 0, 0, 0 | 0.0 | 0.0 |
