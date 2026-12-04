# Judge-C

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24735717.svg)](https://doi.org/10.5281/zenodo.24735717)

Judge-C is a public AI-evaluation environment for construction document control. An agent works inside a Dockerized document-control app through 5 tools: `read_file`, `write_file`, `sql_query`, `api_get` and `api_post`. The agent completes 50 procedurally generated tasks from 10 templates, T01 to T10. A deterministic Python grader scores each result. A task passes only when its outcome score equals 1.0. The files [evals/task-manifest.csv](evals/task-manifest.csv) and [evals/preflight/report.md](evals/preflight/report.md) list those tasks and that pass rule. The manifest [evals/task-manifest.csv](evals/task-manifest.csv) labels 15 tasks easy, 20 medium and 15 hard. A formula over knobs sets the tier labels, and [the difficulty probe](docs/difficulty-probe.md) does not support them as a difficulty ranking for Opus. The name comes from C, the interrogator in Turing's imitation game.

The chart below shows pass@1 per model and tier. The script `evals/chart.py` draws it from [summary.json](evals/full/summary.json).

![pass@1 per model and tier](evals/chart.svg)

## The board predictor

Joseph built a local predictor that scores a task package before an outside multi-model review board does. With a local read under 50, the board scored those packages 7.2 points higher on average, higher on 7 of 12. A sign test finds that lean not significant (p = 0.549), per [accuracy.json](evals/predictor/accuracy.json).

It estimates the board's strongest Claude model's score (average miss 11.9 points) and does not predict its non-Claude model. That figure comes from [accuracy.json](evals/predictor/accuracy.json).

In Joseph's words, case files `expert-task-01` to `expert-task-05` were "built and measured with my predictor; it read them over my bar; published as measured." The method, the full accuracy numbers and the selection effects live in [docs/predictor.md](docs/predictor.md).

## Author

Joseph Ritchwood built Judge-C and works as an Expert AI Trainer authoring multimodal evaluation tasks.
Joseph authored 69 evaluation tasks and evaluated 112; 81 reached final QA sign off.
Of the sign-offs with dated records, half were approved within 2 days of submission.
Those tasks span 4 projects, 15 occupations and 8 industry sectors.
Joseph advanced from a pool of 1,000+ contributors to an 11 person multimodal evaluation team.
Joseph's tasks consistently score below 25% against four leading models inside the target difficulty band.
Joseph writes rubrics with 35 to 40+ criteria, and a cited source backs each criterion.
Joseph put a single task through a 32 judge, 5 round blind validation.
A 47 dimension human QC process reviews Joseph's work.
Joseph served in the USMC as MOS 0351, Infantry Assaultman.
Joseph was an infantry Squad Leader from Jul 2009 to Aug 2013, Sangin Valley Afghanistan, and led 12 personnel.
Joseph worked as a Development Instructor (Jun 2019 to Sep 2021: weekly training sessions) and holds an MBA.
[Joseph's LinkedIn profile](https://www.linkedin.com/in/josephrich1990) holds the source for every number here except the MOS code and the sign-off timing, which Joseph confirmed himself.

## Scaffold

The project scaffolds with `uv init`, because Prime CLI version 0.21.0 has no `env init` command. Anyone can check that gap with this command:

```
uvx --from prime==0.21.0 prime env --help
```

That output lists the subcommands `list`, `status`, `info`, `inspect`, `push`, `pull`, `install`, `uninstall`, `delete`, `secret`, `var` and `version`. It lists no subcommand named `init`. The file `prime_cli/commands/env.py` in the same package registers nine commands and four sub-groups. The help hides one sub-group, the deprecated `action` group, and no command or group is `init`.

The package came from this command:

```
uv init --lib --build-backend hatch
```

The file `environments/judge_c_construction/pyproject.toml` records the result:

- The package name is `judge-c-construction`, and the module is `judge_c_construction`.
- The package needs Python `>=3.12,<3.14`.
- The dependencies are `verifiers>=0.4.1`, `fastapi` and `uvicorn`.
- Hatchling builds the wheel from a flat layout through `hatchling.build`.
- The package's `__all__` exports exactly one Taskset.

## Install

You install Judge-C inside WSL Ubuntu with Python 3.12 and a user-level `uv`. You never need sudo for any step.

```
cd environments/judge_c_construction
uv sync
uv run pytest tests
```

Preflight ran in the private build and gate system, so this repo ships its outputs and not its package. The preflight report and scores live in `evals/preflight/`. The leakage and template demos live in `tools/preflight/demo/`.

## Run

You run Judge-C locally with `vf-run` and the Docker runtime. The local run uses the `null` harness, so the agent's only tools are Judge-C's own.

You install the package from the Prime Environments Hub with one command:

```
prime env install judge-c/judge-c-construction
```

You build the task image once, from the repo root, before the first local run. The package starts every task container from the local tag `judge-c-construction:dev`. The Hub install ships the Python package but not that image.

```
docker build -f environments/judge_c_construction/image/Dockerfile -t judge-c-construction:dev environments/judge_c_construction/app
```

```
vf-run judge-c-construction -m <model> -n <tasks> -r <rollouts> --env.agent.runtime.type docker
```

The `--env.agent.runtime.type docker` flag matters, because `vf-run` picks the `prime` runtime by default.

You run a hosted evaluation from the repo root with `prime eval run` and its required `--hosted` flag:

```
prime eval run judge-c-construction --hosted -m <model> -n <tasks> -r <rollouts>
```

The hosted command needs the environment published on the Prime Environments Hub. It also needs a Prime balance or a provider API key. The command `prime eval run --help` prints these flags. Neither command produced the v1 results, and the Results section names the harness that did.

## Results

Claude Code ran every v1 rollout headless through `runners/claude_mcp_runner.sh`, not through `vf-run`. The runner sets the turn cap for each solve with `MAX_TURNS="${MAX_TURNS:-60}"` in `runners/claude_mcp_runner.sh`. A public user must set `BANNED_FILE` before running that runner, and the Known issues in `CHANGELOG.md` explain how. The file `evals/summarize.py` wrote every table below from the run traces.

<!-- results:models -->
| Model | Rollouts | Passes | `pass_at_1` | `pass_at_5` | `mean_reward` | Source |
|---|---|---|---|---|---|---|
| claude-haiku-5-5 | 200 | 179 | 0.895 | 1.0 | 0.937 | [summary.json](https://github.com/ritchwoodj-code/judge-c/blob/main/evals/full/summary.json) |
| claude-sonnet-5-5 | 200 | 191 | 0.955 | 1.0 | 0.993 | [summary.json](https://github.com/ritchwoodj-code/judge-c/blob/main/evals/full/summary.json) |
| claude-opus-5-5 | 200 | 199 | 0.995 | 1.0 | 1.0 | [summary.json](https://github.com/ritchwoodj-code/judge-c/blob/main/evals/full/summary.json) |
<!-- /results:models -->

The public run saturates near the top. Opus passed 199 of 200 public rollouts, as [summary.json](evals/full/summary.json) records. T08 is the only template where Sonnet missed a rollout: Sonnet passed 11 of 20 there, as [summary.json](evals/full/summary.json) shows. Opus passed 20 of 20 T08 rollouts, and Haiku passed 10 of 20, as [summary.json](evals/full/summary.json) shows. Part of that T08 gap comes from a field-name artifact, which [the T08 section of docs/grader.md](docs/grader.md#t08-field-name-artifact-in-v1) describes.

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

The tier labels don't predict difficulty for Opus. Opus passed 79 of 80 medium rollouts and 60 of 60 hard ones, as [summary.json](evals/full/summary.json) records. With T08 left out, Opus passed 69 of 70 medium rollouts and 50 of 50 hard ones, as [summary.json](evals/full/summary.json) records.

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

The status files show which rollouts the runner reran after a fault. The public run reran 2 rollouts after a void_infra fault, as [summary.json](evals/full/summary.json) records. The 25 archived launches all have null token counts, so none of them reached a model, as [summary.json](evals/full/summary.json) records. The holdout run reran 9 rollouts after a fault, as [holdout-summary.json](evals/full/holdout-summary.json) records.

<!-- results:infra -->
- The public run scored 600 rollouts, 5 for each task and model ([summary.json](https://github.com/ritchwoodj-code/judge-c/blob/main/evals/full/summary.json)).
- The status files record 2 reruns after a fault: 2 after a void_infra fault ([summary.json](https://github.com/ritchwoodj-code/judge-c/blob/main/evals/full/summary.json)).
- 10 rollouts keep 25 archived launches, and 25 of them have null token counts ([summary.json](https://github.com/ritchwoodj-code/judge-c/blob/main/evals/full/summary.json)).
- The longest archived launch ran 0.704 seconds ([summary.json](https://github.com/ritchwoodj-code/judge-c/blob/main/evals/full/summary.json)).
<!-- /results:infra -->

The holdout results stay aggregate per model. On the 10 holdout tasks, Haiku passed 44 of 50 rollouts, as [holdout-summary.json](evals/full/holdout-summary.json) records. Sonnet passed 48 of 50 holdout rollouts, and Opus passed 50 of 50, as [holdout-summary.json](evals/full/holdout-summary.json) records.

The results cover Anthropic models only, because no other model family ran on v1. Preflight check 6, the difficulty band, never ran as a gate in v1, and [evals/preflight/report.md](evals/preflight/report.md) defers it.

Version 1.1.0 adds the v2 Stage A finding, which [docs/v2-stage-a.md](docs/v2-stage-a.md) reports. T11 documents its write contract strictly and sets no field-name trap. Haiku, Sonnet and Opus all scored 1.0 on all 18 T11 rollouts, as [spike-summary.json](evals/v2/spike-summary.json) records. So T11 fails its kill gate. That result fits the field-name artifact explaining most of the v1 T08 gap. Of the 19 T08 rollouts below 1.0, 18 posted note fields the app dropped, as [undeclared-body-fields.csv](evals/full/undeclared-body-fields.csv) shows.

## Preflight

Preflight scores every task before it ships. The private `judgec_preflight` package ran checks 1 to 5 on every public task. Check 1 runs the oracle on a copy of the task and needs a score of exactly 1.0. Check 2 grades an untouched copy and needs a score under 0.2. Check 3 runs 4 shortcut solvers plus 3 lever shortcuts, and each one that applies must score under 1.0. Check 4 applies known-bad answers, and the grader must reject every one of them. Check 5 lints the transmittal-note rubric and needs zero violations. The report in [evals/preflight/report.md](evals/preflight/report.md) states each of these rules.

The report in [evals/preflight/report.md](evals/preflight/report.md) says 40 of 40 public tasks passed all 5 checks. Preflight first rejected T03-2 at seed 9, because the `keyword_grep` shortcut solver scored 1.000 on it. The replacement table in `generator/replacements.py` maps T03-2 to replacement seed 40. Check 6, the difficulty band, never ran as a gate in v1, and the report defers it, as [evals/preflight/report.md](evals/preflight/report.md) states. A formula over knobs sets the tier labels, and [the difficulty probe](docs/difficulty-probe.md) does not support them as a difficulty ranking for Opus.

## Holdout

Judge-C keeps 10 of its 50 tasks as a holdout, as [evals/task-manifest.csv](evals/task-manifest.csv) and [evals/preflight/report.md](evals/preflight/report.md) show. The holdout's seeds live in a private file outside the public package. The file `evals/task-manifest.csv` shows each holdout row's template and tier, and it marks the seed `private`. A formula over knobs sets the tier labels, and [the difficulty probe](docs/difficulty-probe.md) does not support them as a difficulty ranking for Opus. The generator is public, so the holdout protects instances, not the distribution. The per-model holdout results live in [holdout-summary.json](evals/full/holdout-summary.json), and the Results section quotes them.

## Independence

Joseph Ritchwood built Judge-C independently, as a personal public project. Judge-C uses only public tools and public-domain or synthetic data. Every claim in the public files traces to this repo, a public tool, or public-domain or synthetic data. A private build and gate system produced and checked the tasks. The file [docs/independence.md](docs/independence.md) lists the controls that keep private material out of this repo.

## Longevity

The v1.0.0 release is frozen, and `scripts/reproduce.sh` lets anyone rebuild it. The script rebuilds one git ref from a clean clone and checks it against the evidence committed at that ref.

## Layout

The repo keeps each part of Judge-C in its own folder.

- `environments/judge_c_construction/` holds the package: the app, generator, oracle, grader, toolset and tests.
- `tools/preflight/demo/` holds the preflight leakage and template demos.
- `runners/` holds the Claude MCP runner and the eval driver scripts.
- `evals/` holds the task manifest, the preflight outputs, the v1 run traces, the results summaries, the scripts that write them and the board predictor's accuracy aggregates.
- `validation/` holds the grader validation cases, their scores and the validation report.
- `case-files/` holds the expert task case files, from `expert-task-01/` to `expert-task-09/`, with their public references and blind runs. An Opus model's measured means over three runs each are 30.3 on [expert-task-06](case-files/expert-task-06/results.md), 31.5 on [expert-task-07](case-files/expert-task-07/results.md), 28.6 on [expert-task-08](case-files/expert-task-08/results.md) and 30.0 on [expert-task-09](case-files/expert-task-09/results.md).
- `irr/` holds the rater agreement tools and the grader calibration kit.
- `taxonomy/` holds the failure label rules and the failure sampler.
- `docs/` holds the grader, independence, difficulty-probe and board predictor write-ups.
- `scripts/` holds the reproduce script and the Docker validation script for the Judge-C image.
- `video/` holds the video pipeline, its fonts and its scene scripts.

[REPORT.md](REPORT.md) gives the full write-up of the method, environment, grader and preflight.
