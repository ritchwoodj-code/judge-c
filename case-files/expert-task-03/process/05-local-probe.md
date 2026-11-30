# 05 Local probe

`process/make-tables.mjs` wrote this note from `summary.json`. The author typed no score.

AI agents drafted the submittal, the rubric and both truth reads under Joseph Ritchwood's direction. No human expert has reviewed this case file yet. Where this folder says the author, it means Joseph Ritchwood directing those agents.

## Setup

The author ran the Claude models opus, sonnet and haiku on a local command-line harness with vision. Each model had three tools: `Bash`, `Read` and `Write`. It saw the files that `sample-task/prompt.md` lists.

The harness put this text before the prompt on every run, and a blank line separated the two.

> You are to complete that task using the tools provided in 30 steps. Work only from the files in the current directory. Do not read anything outside it. Write your final deliverable to answer.md in the current directory.

The run record gives each run a limit of 30 steps. 2 of these 9 runs ended at that limit. The command line's turn counter isn't the step count, because it passed 30 on completed runs. Those are all 3 opus runs, sonnet run 2 and haiku run 2. This note claims no definition of a step.

The author set the step-limit rule on 24 Nov 2026 at 16:10, after 2 such runs. Those 2 runs were tries 1 and 2 of sonnet run 1 on this case file. The rule counts a run that ends at the limit at the score of the answer it left, or 0 with no answer. The author never retries such a run after that rule. Because the rule came after those 2 runs, this note gives each mean both ways.

## Tries left out of the counted score

Sonnet run 1 had three tries, and try 1 counts as run 1. Tries 1 and 2 ended at the step limit with no answer. The author then started try 3 under the retry rule in force at that time. The rule changed at 16:10 while try 3 was finishing. Try 3 finished, it left a full answer, and the audit found no void. An earlier internal note wrongly said that the lead stopped try 3.

So sonnet run 1 try 3 scored 100, and the new rule leaves it out of the counted score. The sonnet mean under the step-limit rule is 29.2. The sonnet mean if try 3 is run 1 is 62.5.

Sonnet run 2 and haiku run 2 each had two tries. The audit voided the first try of each, because it used a shared temp folder named `ocr` that already existed. Try 3 of sonnet run 1 had left that folder behind. The second try counts in both runs. The voided sonnet run 2 try 1 scored 66.7. The sonnet mean with the void try counted is 22.2, and without it the mean is 29.2. The voided haiku run 2 try 1 scored 87.5. The haiku mean with the void try counted is 69.4, and without it the mean is 61.1.

| Model | Run | Try | Outcome | Score | Why the score leaves it out |
| --- | --- | --- | --- | --- | --- |
| sonnet | 1 | 2 | step_limit | 0 | It ended at the step limit with no answer. The run counts at try 1, so this try adds nothing. |
| sonnet | 1 | 3 | completed | 100 | The rule set at 16:10 counts a step-limit ending as the run, so try 1 is run 1. Try 3 started under the earlier retry rule. |
| sonnet | 2 | 1 | void | 66.7 | The audit voided this try, because it used the shared temp folder ocr that sonnet run 1 try 3 left. Try 2 counts as run 2. |
| haiku | 2 | 1 | void | 87.5 | The audit voided this try, because it used the shared temp folder ocr that sonnet run 1 try 3 left. Try 2 counts as run 2. |

## Means under each reading

Each reading swaps one uncounted try in for its own run and keeps the other runs.

| Model | Reading | Scores | Mean |
| --- | --- | --- | --- |
| sonnet | the counted runs, under the step-limit rule | 0, 87.5, 0 | 29.2 |
| sonnet | try 3 counted as run 1 | 100, 87.5, 0 | 62.5 |
| sonnet | void try 1 counted as run 2 | 0, 66.7, 0 | 22.2 |
| haiku | the counted runs, under the step-limit rule | 62.5, 62.5, 58.3 | 61.1 |
| haiku | void try 1 counted as run 2 | 62.5, 87.5, 58.3 | 69.4 |

## Every run

The probe finished 9 of 9 planned runs. 2 runs left no graded answer, and they score 0.

| Model | Run | Outcome | Score | Rows failed |
| --- | --- | --- | --- | --- |
| opus | 1 | completed | 100 | none |
| opus | 2 | completed | 100 | none |
| opus | 3 | completed | 100 | none |
| sonnet | 1 | step_limit | 0 | no graded answer |
| sonnet | 2 | completed | 87.5 | R7, R15 |
| sonnet | 3 | step_limit | 0 | no graded answer |
| haiku | 1 | completed | 62.5 | R2, R3, R4, R6, R15 |
| haiku | 2 | completed | 62.5 | R1, R2, R3, R4, R6 |
| haiku | 3 | completed | 58.3 | R2, R3, R4, R6, R12, R15 |

## Per-model means

The first mean counts a step-limit run at its score. The second mean leaves step-limit runs out.

| Model | Runs | Step-limit runs | Scores | Mean, all runs | Mean without step-limit runs | Runs in the second mean |
| --- | --- | --- | --- | --- | --- | --- |
| opus | 3 | 0 | 100, 100, 100 | 100.0 | 100.0 | 3 |
| sonnet | 3 | 2 | 0, 87.5, 0 | 29.2 | 87.5 | 1 |
| haiku | 3 | 0 | 62.5, 62.5, 58.3 | 61.1 | 61.1 | 3 |

The sonnet second mean rests on 1 run of 3.
