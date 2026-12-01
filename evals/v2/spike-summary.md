# Judge-C v2 Stage A spike

`evals/v2/spike_summary.py` writes this file and `spike-summary.json` from `evals/runs/v2-spike`. Edit the script, not this file.

## Table

<!-- spike:table -->
| Model | Task | Tier | Rollouts | Passes | Mean score | Turns | Source |
|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | T11-1 | medium | 3 | 3 | 1.0 | 31-32 | [spike-summary.json](https://github.com/ritchwoodj-code/judge-c/blob/main/evals/v2/spike-summary.json) |
| claude-haiku-5-5 | T11-2 | hard | 3 | 3 | 1.0 | 38-41 | [spike-summary.json](https://github.com/ritchwoodj-code/judge-c/blob/main/evals/v2/spike-summary.json) |
| claude-sonnet-5-5 | T11-1 | medium | 3 | 3 | 1.0 | 31-34 | [spike-summary.json](https://github.com/ritchwoodj-code/judge-c/blob/main/evals/v2/spike-summary.json) |
| claude-sonnet-5-5 | T11-2 | hard | 3 | 3 | 1.0 | 36-39 | [spike-summary.json](https://github.com/ritchwoodj-code/judge-c/blob/main/evals/v2/spike-summary.json) |
| claude-opus-5-5 | T11-1 | medium | 3 | 3 | 1.0 | 29-33 | [spike-summary.json](https://github.com/ritchwoodj-code/judge-c/blob/main/evals/v2/spike-summary.json) |
| claude-opus-5-5 | T11-2 | hard | 3 | 3 | 1.0 | 39-43 | [spike-summary.json](https://github.com/ritchwoodj-code/judge-c/blob/main/evals/v2/spike-summary.json) |
<!-- /spike:table -->

## Cost

<!-- spike:cost -->
| Model | List price (USD) | Source |
|---|---|---|
| claude-haiku-5-5 | 0.08 | [spike-summary.json](https://github.com/ritchwoodj-code/judge-c/blob/main/evals/v2/spike-summary.json) |
| claude-sonnet-5-5 | 0.98 | [spike-summary.json](https://github.com/ritchwoodj-code/judge-c/blob/main/evals/v2/spike-summary.json) |
| claude-opus-5-5 | 2.17 | [spike-summary.json](https://github.com/ritchwoodj-code/judge-c/blob/main/evals/v2/spike-summary.json) |
| Total | 3.23 | [spike-summary.json](https://github.com/ritchwoodj-code/judge-c/blob/main/evals/v2/spike-summary.json) |

- The spike scored 18 rollouts, 3 for each task and model ([spike-summary.json](https://github.com/ritchwoodj-code/judge-c/blob/main/evals/v2/spike-summary.json)).
- The status file records 0 voids and 0 retries ([spike-summary.json](https://github.com/ritchwoodj-code/judge-c/blob/main/evals/v2/spike-summary.json)).
<!-- /spike:cost -->
