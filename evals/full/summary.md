# Judge-C v1 results

`evals/summarize.py` writes this file and `summary.json` from `evals/runs/full`. Edit the script, not this file.

## Models

<!-- results:models -->
| Model | Rollouts | Passes | `pass_at_1` | `pass_at_5` | `mean_reward` | Source |
|---|---|---|---|---|---|---|
| claude-haiku-5-5 | 200 | 179 | 0.895 | 1.0 | 0.937 | [summary.json](https://github.com/ritchwoodj-code/judge-c/blob/main/evals/full/summary.json) |
| claude-sonnet-5-5 | 200 | 191 | 0.955 | 1.0 | 0.993 | [summary.json](https://github.com/ritchwoodj-code/judge-c/blob/main/evals/full/summary.json) |
| claude-opus-5-5 | 200 | 199 | 0.995 | 1.0 | 1.0 | [summary.json](https://github.com/ritchwoodj-code/judge-c/blob/main/evals/full/summary.json) |
<!-- /results:models -->

## Templates

<!-- results:templates -->
Each cell counts passes out of 20 rollouts for one model and template ([summary.json](https://github.com/ritchwoodj-code/judge-c/blob/main/evals/full/summary.json)).

| Template | claude-haiku-5-5 | claude-sonnet-5-5 | claude-opus-5-5 | Source |
|---|---|---|---|---|
| T01 | 20 | 20 | 20 | [summary.json](https://github.com/ritchwoodj-code/judge-c/blob/main/evals/full/summary.json) |
| T02 | 17 | 20 | 20 | [summary.json](https://github.com/ritchwoodj-code/judge-c/blob/main/evals/full/summary.json) |
| T03 | 20 | 20 | 20 | [summary.json](https://github.com/ritchwoodj-code/judge-c/blob/main/evals/full/summary.json) |
| T04 | 20 | 20 | 20 | [summary.json](https://github.com/ritchwoodj-code/judge-c/blob/main/evals/full/summary.json) |
| T05 | 20 | 20 | 20 | [summary.json](https://github.com/ritchwoodj-code/judge-c/blob/main/evals/full/summary.json) |
| T06 | 18 | 20 | 20 | [summary.json](https://github.com/ritchwoodj-code/judge-c/blob/main/evals/full/summary.json) |
| T07 | 20 | 20 | 20 | [summary.json](https://github.com/ritchwoodj-code/judge-c/blob/main/evals/full/summary.json) |
| T08 | 10 | 11 | 20 | [summary.json](https://github.com/ritchwoodj-code/judge-c/blob/main/evals/full/summary.json) |
| T09 | 20 | 20 | 19 | [summary.json](https://github.com/ritchwoodj-code/judge-c/blob/main/evals/full/summary.json) |
| T10 | 14 | 20 | 20 | [summary.json](https://github.com/ritchwoodj-code/judge-c/blob/main/evals/full/summary.json) |
<!-- /results:templates -->

## Tiers

<!-- results:tiers -->
Each cell counts passes for one model across every public task with that tier label ([summary.json](https://github.com/ritchwoodj-code/judge-c/blob/main/evals/full/summary.json)).

| Tier | Rollouts per model | claude-haiku-5-5 | claude-sonnet-5-5 | claude-opus-5-5 | Source |
|---|---|---|---|---|---|
| easy | 60 | 60 | 60 | 60 | [summary.json](https://github.com/ritchwoodj-code/judge-c/blob/main/evals/full/summary.json) |
| medium | 80 | 71 | 76 | 79 | [summary.json](https://github.com/ritchwoodj-code/judge-c/blob/main/evals/full/summary.json) |
| hard | 60 | 48 | 55 | 60 | [summary.json](https://github.com/ritchwoodj-code/judge-c/blob/main/evals/full/summary.json) |

The same view with the T08 tasks left out ([summary.json](https://github.com/ritchwoodj-code/judge-c/blob/main/evals/full/summary.json)).

| Tier | Rollouts per model | claude-haiku-5-5 | claude-sonnet-5-5 | claude-opus-5-5 | Source |
|---|---|---|---|---|---|
| easy | 60 | 60 | 60 | 60 | [summary.json](https://github.com/ritchwoodj-code/judge-c/blob/main/evals/full/summary.json) |
| medium | 70 | 65 | 70 | 69 | [summary.json](https://github.com/ritchwoodj-code/judge-c/blob/main/evals/full/summary.json) |
| hard | 50 | 44 | 50 | 50 | [summary.json](https://github.com/ritchwoodj-code/judge-c/blob/main/evals/full/summary.json) |
<!-- /results:tiers -->

## Infra

<!-- results:infra -->
- The public run scored 600 rollouts, 5 for each task and model ([summary.json](https://github.com/ritchwoodj-code/judge-c/blob/main/evals/full/summary.json)).
- The status files record 2 reruns after a fault: 2 after a void_infra fault ([summary.json](https://github.com/ritchwoodj-code/judge-c/blob/main/evals/full/summary.json)).
- 10 rollouts keep 25 archived launches, and 25 of them have null token counts ([summary.json](https://github.com/ritchwoodj-code/judge-c/blob/main/evals/full/summary.json)).
- The longest archived launch ran 0.704 seconds ([summary.json](https://github.com/ritchwoodj-code/judge-c/blob/main/evals/full/summary.json)).
<!-- /results:infra -->
