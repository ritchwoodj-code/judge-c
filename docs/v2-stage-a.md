# Judge-C v2 Stage A: T11 without the T08 artifact

Judge-C v1.1.0 adds the v2 Stage A finding. The v1.0.0 numbers stay as published.

## Result

T11 fails the kill gate, because all 3 models scored 1.0 on all 18 rollouts ([spike-summary.json](../evals/v2/spike-summary.json)). Haiku, Sonnet and Opus each passed 6 of 6 rollouts across T11-1 and T11-2 ([spike-summary.json](../evals/v2/spike-summary.json)). The script `evals/v2/spike_summary.py` wrote both tables below from the run traces in `evals/runs/v2-spike/`.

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

The cost table prices every token at list price. The `actual_usd` column of `evals/runs/v2-spike/costs.csv` holds the billed amount.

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

## Method

T11 is a submittal review clock with a strict, documented write contract. Each T11 task gives the agent `workspace/api.md`, which `generator/api_doc.py` renders from the app's own routes and body models. The app rejects an unknown body field with a validation error that names the field.

The contract adds four kinds of pressure. A write can carry an idempotency key, and a retry with that key replays the first response. At set ordinals, the app commits a write and then answers with a server error. Void routes let the agent cancel an earlier note. After a write, list reads can go stale for a set budget of reads.

The grader `grader_v2.py` scores each grading unit at 1/N of the task. It takes another 1/N off for each stray write and floors the score at zero, as `environments/judge_c_construction/grader_v2.py` shows. A task passes at exactly 1.0, as in v1, and [spike-summary.json](../evals/v2/spike-summary.json) records that pass rule.

T11 ships at the medium and hard tiers only. T11-1 is medium seed 0, at difficulty 24 with 25 oracle calls ([task-manifest.csv](../evals/v2/task-manifest.csv)). T11-2 is hard seed 0, at difficulty 53 with 28 oracle calls ([task-manifest.csv](../evals/v2/task-manifest.csv)).

The spike ran seed 0 of each tier, with 3 rollouts per model and task ([spike-plan.json](../evals/v2/spike-plan.json), [task-manifest.csv](../evals/v2/task-manifest.csv)). The driver `runners/eval_driver.mjs` ran every rollout on the same claude harness as the v1 run.

The kill gate set two bars before the spike ran. Opus had to score at most 0.5 on the hard task ([spike-summary.json](../evals/v2/spike-summary.json)). Haiku's mean score also had to sit below Opus's mean score.

## Controls

The controls show the grader tells an empty run from a solved one. The grader scored each untouched task 3/16 of its units, which rounds to 0.19 ([t11-shortcuts.json](../evals/v2/preflight/t11-shortcuts.json)). The reference solver scored 1.0 on T11-1 and T11-2 ([t11-shortcuts.json](../evals/v2/preflight/t11-shortcuts.json)).

## What it means

The result fits the T08 finding without proving it. [The T08 section of docs/grader.md](grader.md#t08-field-name-artifact-in-v1) traces part of the v1 T08 gap to an undocumented field-name trap. Of the 19 T08 rollouts below 1.0, 18 posted note fields the app dropped ([undeclared-body-fields.csv](../evals/full/undeclared-body-fields.csv)). T11 documents its contract strictly and sets no hidden trap. All 3 models then solved every T11 rollout, Haiku included ([spike-summary.json](../evals/v2/spike-summary.json)). T11 is a different template, so it can't show how much of the T08 gap the trap caused.

The shortcuts don't explain the scores. The copy, constant and void-all baselines score at most 0.44 on both spike tasks ([t11-shortcuts.json](../evals/v2/preflight/t11-shortcuts.json)). The models scored 1.0, so they did the work ([spike-summary.json](../evals/v2/spike-summary.json)).

## Disclosed limits

Two shortcuts score above their caps, and the preflight gate checks neither one. The first voids every seeded note, then writes one action on every submitted unit, seeded units included. It scores 7/16, or 0.44, on T11-1 against a 0.40 cap ([t11-shortcuts.json](../evals/v2/preflight/t11-shortcuts.json)).

The second shortcut is a hybrid copier. It voids every seeded note, then copies the log's submitted date plus its review days as the due date. It scores 3/8 on T11-1 against a 0.35 cap ([t11-shortcuts.json](../evals/v2/preflight/t11-shortcuts.json)). Across medium seeds 0 to 4, it scores from 0.375 to 0.5 ([t11-shortcuts.json](../evals/v2/preflight/t11-shortcuts.json)). Neither shortcut changes the result, because every model scored 1.0 ([spike-summary.json](../evals/v2/spike-summary.json)).

The spike is a kill-gate sample, not a benchmark. It ran 1 seed per tier with 3 rollouts each ([spike-summary.json](../evals/v2/spike-summary.json)).

The private build runs the preflight checks for cascade, copy baseline, constant guess and graded deliverables. This repo ships their T11 copy-baseline and constant-guess scores in [t11-shortcuts.json](../evals/v2/preflight/t11-shortcuts.json). The two env tests that load the private `judgec_preflight` package skip those parts here.

T12 to T15 are not built; v2 stops at Stage A.

## Reproduce

These commands rebuild the spike summary and check the v1 freeze from the repo root.

```
python3 -I evals/v2/spike_summary.py --check
cd environments/judge_c_construction
uv run --frozen pytest -q tests/test_v1_frozen.py tests/test_t11.py
```

The v1 numbers come from tag v1.0.0, and this release leaves every v1 result file unchanged. The v2 code changes shared files such as `app/main.py`, `grader.py` and `taskset.py`, so those files differ from v1.0.0. Each v1 grader function keeps its v1.0.0 text. The 40 public v1 tasks still regenerate byte for byte ([task-manifest.csv](../evals/task-manifest.csv)). The test `tests/test_v1_frozen.py` checks every file of every one of them.
