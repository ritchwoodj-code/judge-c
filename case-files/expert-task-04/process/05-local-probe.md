# 05 Local probe

`process/make-tables.mjs` wrote this note from `summary.json`. The author typed no score.

AI agents drafted the submittal, the rubric and both truth reads under Joseph Ritchwood's direction. No human expert has reviewed this case file yet. Where this folder says the author, it means Joseph Ritchwood directing those agents.

## Setup

The author ran the Claude models opus, sonnet and haiku on a local command-line harness with vision. Each model had three tools: `Bash`, `Read` and `Write`. It saw the files that `sample-task/prompt.md` lists.

The harness put this text before the prompt on every run, and a blank line separated the two.

> You are to complete that task using the tools provided in 30 steps. Work only from the files in the current directory. Do not read anything outside it. Write your final deliverable to answer.md in the current directory.

The run record gives each run a limit of 30 steps. 0 of these 9 runs hit that limit. The command line's turn counter isn't the step count, because it passes 30 on these completed runs. This note claims no definition of a step.

The author set the step-limit rule on 24 Nov 2026 at 16:10, after 2 such runs on another case file. The rule counts a run that ends at the limit at the score of the answer it left, or 0 with no answer. The author never retries such a run after that rule. Because the rule came after those 2 runs, this note gives each mean both ways.

## Every run

The probe finished 9 of 9 planned runs.

| Model | Run | Outcome | Score | Rows failed |
| --- | --- | --- | --- | --- |
| opus | 1 | completed | 100 | none |
| opus | 2 | completed | 100 | none |
| opus | 3 | completed | 100 | none |
| sonnet | 1 | completed | 100 | none |
| sonnet | 2 | completed | 100 | none |
| sonnet | 3 | completed | 100 | none |
| haiku | 1 | completed | 66.7 | R2, R3, R7, R9 |
| haiku | 2 | completed | 100 | none |
| haiku | 3 | completed | 57.1 | R2, R3, R9, R11, R12 |

## Per-model means

The first mean counts a step-limit run at its score. The second mean leaves step-limit runs out.

| Model | Runs | Step-limit runs | Scores | Mean, all runs | Mean without step-limit runs |
| --- | --- | --- | --- | --- | --- |
| opus | 3 | 0 | 100, 100, 100 | 100.0 | 100.0 |
| sonnet | 3 | 0 | 100, 100, 100 | 100.0 | 100.0 |
| haiku | 3 | 0 | 66.7, 100, 57.1 | 74.6 | 74.6 |
