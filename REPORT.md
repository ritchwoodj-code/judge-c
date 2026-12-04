# Judge-C report

This report explains how Judge-C works and how a reader can check each part. It covers only the parts that have evidence today. Every number below sits on a line that links the file holding it.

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

## The board predictor

Joseph built a local predictor that scores a task package before an outside multi-model review board does. With a local read under 50, the board scored those packages 7.2 points higher on average, higher on 7 of 12. A sign test finds that lean not significant (p = 0.549), per [accuracy.json](evals/predictor/accuracy.json).

It estimates the board's strongest Claude model's score (average miss 11.9 points) and does not predict its non-Claude model. That figure comes from [accuracy.json](evals/predictor/accuracy.json).

In Joseph's words, case files `expert-task-01` to `expert-task-05` were "built and measured with my predictor; it read them over my bar; published as measured." The method, the full accuracy numbers and the selection effects live in [docs/predictor.md](docs/predictor.md).

## What was built

Judge-C is a public AI-evaluation environment for construction document control. An agent works inside a Dockerized document-control app through 5 tools, as [evals/preflight/report.md](evals/preflight/report.md) lists. The agent completes 50 procedurally generated tasks from 10 templates, as [evals/task-manifest.csv](evals/task-manifest.csv) lists. A deterministic Python grader scores each task. A task passes only at a score of exactly 1.0, as [validation/report.md](validation/report.md) states.

The repo holds four working parts, each in its own folder. The package in `environments/judge_c_construction/` holds the app, generator, oracle, grader and toolset. The private `judgec_preflight` package scored every task before it shipped, and its outputs live in `evals/preflight/`. The grader validation in `validation/` grades known good and bad answers. The case file in `case-files/expert-task-01/` holds the expert task that led to template T01.

## Method

Judge-C follows eight task-building steps, and a private build and gate system ran them. The author starts from public-domain or synthetic data and screens each task against cheap shortcuts. The author puts the hard part where the agent must join facts across tables. The generator writes the answer key before any model sees a task. The grader scores each fact with deterministic code. The author tests each task through the same tools the agent gets. A difficulty change goes into the task's knobs, and the grader's meaning stays fixed. The author backs every claim with a saved file and rereads each file after writing it.

## Environment

The sandbox is a FastAPI and SQLite document-control app inside a Docker container. The database holds projects, sheets, rooms, schedules, submittals, RFIs, addenda, change orders and closeout records. The API pages its lists, so a long task needs many calls. A seeded fault schedule injects rate limits, server errors and stale reads. The container's network policy denies all outbound traffic from the task.

The agent gets 5 tools and nothing else, as [evals/preflight/report.md](evals/preflight/report.md) states. The `read_file` and `write_file` tools work only inside the task workspace. The `sql_query` tool runs on a read-only database connection. The `api_get` and `api_post` tools call the document-control API. The `null` harness keeps these tools as the agent's whole interface.

## Tasks and tiers

The generator builds each task's database, workspace and truth file from a seed. The manifest [evals/task-manifest.csv](evals/task-manifest.csv) lists 50 tasks, 5 for each of the 10 templates. The manifest [evals/task-manifest.csv](evals/task-manifest.csv) marks 40 tasks public and 10 tasks holdout. The manifest [evals/task-manifest.csv](evals/task-manifest.csv) labels 15 tasks easy, 20 medium and 15 hard. The generator's `generator/difficulty.py` sets each tier from the task's knobs before any model run. A formula over knobs sets the tier labels, and [the difficulty probe](docs/difficulty-probe.md) does not support them as a difficulty ranking for Opus.

The holdout keeps 10 seeds in a private file outside the public package, as [evals/task-manifest.csv](evals/task-manifest.csv) shows. The manifest shows each holdout row's template and tier and marks its seed `private`. A formula over knobs sets the tier labels, and [the difficulty probe](docs/difficulty-probe.md) does not support them as a difficulty ranking for Opus. The generator is public, so the holdout protects instances, not the distribution.

A task is long-horizon when its oracle needs 15 or more tool calls. The manifest [evals/task-manifest.csv](evals/task-manifest.csv) marks 19 public tasks long-horizon from the oracle's real call counts.

## Grader and validation

The grader in `grader.py` scores every check as an exact fraction and compares prices as integer cents. A cite gates a hit, but a missing cite never hides a wrong action. The file `docs/grader.md` gives each template's scoring formula in full.

The validation in [validation/report.md](validation/report.md) grades 49 answers: 29 good ones and 20 bad ones. A good answer must score exactly 1.0, and a bad one must score below 1.0, as [validation/report.md](validation/report.md) states. The grader misses 0 of 49 answers after the fixes, as [validation/report.md](validation/report.md) records.

The first run graded 40 answers and missed 4 of them, as [validation/report.md](validation/report.md) records. It rejected 2 good answers and accepted 2 bad answers, as [validation/report.md](validation/report.md) records. U10 made 3 grader fixes, one for each kind of first-run miss, as [validation/report.md](validation/report.md) lists. U26 then added cases G21 to G29, so those 9 cases have no first-run score, as [validation/report.md](validation/report.md) notes.

The fixes changed four scores, and [validation/report.md](validation/report.md) gives each one. The fixed T08 grader scores case B19 at 0.947 instead of 1.000, as [validation/report.md](validation/report.md) shows. The fixed T10 grader scores case B20 at 0.962 instead of 1.000, as [validation/report.md](validation/report.md) shows. The fixed money parser scores cases G13 and G15 at 1.000 instead of 0.812 and 0.750, as [validation/report.md](validation/report.md) shows.

## Preflight

Preflight scores every task before it ships, and [evals/preflight/report.md](evals/preflight/report.md) holds its results. Check 1 runs the oracle and needs a score of exactly 1.0. Check 2 grades an untouched copy and needs a score under 0.2. Check 3 runs 4 shortcut solvers plus 3 lever shortcuts, and each one that applies must score under 1.0. Check 4 feeds the grader known-bad answers, and the grader must reject each one. Check 5 lints the transmittal-note rubric and needs zero violations.

The shortcut solvers are `keyword_grep`, `first_row`, `schema_guess` and `truth_hunter`. Each solver tries the task through the same tools without doing the work. The `truth_hunter` solver probes file paths, API routes and tables for a leaked answer key. The lever shortcuts are `no_xref`, `global_addendum` and `no_hop`. Preflight runs a lever shortcut only on a task where its lever is on.

The report [evals/preflight/report.md](evals/preflight/report.md) says 40 of 40 public tasks passed checks 1 to 5. Preflight first rejected T03-2 at seed 9, because `keyword_grep` scored 1.000 on it, as [evals/preflight/report.md](evals/preflight/report.md) records. The generator replaced it with seed 40 of the same template and tier, as [evals/preflight/report.md](evals/preflight/report.md) records. Check 6, the difficulty band, never ran as a gate in v1, and the report defers it, as [evals/preflight/report.md](evals/preflight/report.md) states. A formula over knobs sets the tier labels, and [the difficulty probe](docs/difficulty-probe.md) does not support them as a difficulty ranking for Opus.

## Results

Claude Code ran every v1 rollout headless through `runners/claude_mcp_runner.sh`, not through `vf-run`. The runner sets the turn cap for each solve with `MAX_TURNS="${MAX_TURNS:-60}"` in `runners/claude_mcp_runner.sh`. The file `evals/summarize.py` wrote every table below from the run traces.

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

## v2 Stage A (v1.1.0)

T11 fails the v2 kill gate, because Haiku, Sonnet and Opus scored 1.0 on all 18 rollouts ([spike-summary.json](evals/v2/spike-summary.json)). T11 documents its write contract strictly, and the result fits the field-name artifact explaining most of the v1 T08 failures. Of the 19 T08 rollouts below 1.0, 18 posted note fields the app dropped ([undeclared-body-fields.csv](evals/full/undeclared-body-fields.csv)). T11 is a different template, so its result supports that reading without proving it. [docs/v2-stage-a.md](docs/v2-stage-a.md) gives the method, the controls and the disclosed limits.

## The expert task case file

The case file in `case-files/expert-task-01/` holds the expert task that came before Judge-C. In that task, a VA construction administrator reviews a contractor's ceiling access-panel proposal against a public bid set. The model has to place terminal units from the HVAC plans onto ceiling plans and catch schedule room conflicts.

The Part 1 task averaged 57.8% across 3 valid runs, as [scoring.md](case-files/expert-task-01/sample-task/blind-run/scoring.md) records. The runs scored 53.3, 60.0 and 60.0, as [scoring.md](case-files/expert-task-01/sample-task/blind-run/scoring.md) records. The author's bar was a mean under 50, so the task missed that bar, as [scoring.md](case-files/expert-task-01/sample-task/blind-run/scoring.md) states. The write-up publishes the real number and keeps the rubric unchanged.

Every valid run failed rows 10 to 14, as [scoring.md](case-files/expert-task-01/sample-task/blind-run/scoring.md) records. Every valid run passed rows 1 to 3 and 5 to 9, as [scoring.md](case-files/expert-task-01/sample-task/blind-run/scoring.md) records. The failed rows need a schedule reconciled against room assignments or a band rule applied to one unit. Most rows the model passed are direct reads of the drawings. Row 9 is the exception, a schedule-versus-plan room conflict that every valid run caught, as [scoring.md](case-files/expert-task-01/sample-task/blind-run/scoring.md) records. That finding led to template T01, which tests cross-table reconciliation across many generated tasks.

The file `case-files/expert-task-01/sample-task/blind-run/iteration-log.md` logs every try, including the killed ones and the reason for each kill.

## Realism review

Joseph reviewed 10 public tasks for realism on 17 Nov 2026 at 09:25 PST. He took one task per template, T01 to T10, from [evals/task-manifest.csv](evals/task-manifest.csv). Joseph read each full prompt and rated it Realistic, Mostly or Not realistic.

Joseph rated 7 tasks Realistic, 3 Mostly and 0 Not realistic. The table lists each rating, with the trade and tier from [evals/task-manifest.csv](evals/task-manifest.csv).

| Task | Trade | Tier | Rating |
|---|---|---|---|
| T01-1 | Mechanical terminal units | easy | Realistic |
| T02-3 | Fire alarm | medium | Realistic |
| T03-5 | All | hard | Realistic |
| T04-1 | Electrical receptacles | easy | Realistic |
| T05-2 | Doors and hardware | medium | Mostly |
| T06-5 | Elevators | hard | Mostly |
| T07-1 | Pumps | easy | Mostly |
| T08-2 | All | medium | Realistic |
| T09-4 | Multi-trade | hard | Realistic |
| T10-1 | Closeout | easy | Realistic |

Joseph requested no changes to the tasks he rated Mostly. His words were "they look fine to me."

## Independence

Joseph Ritchwood built Judge-C independently, as a personal public project. Judge-C uses only public tools and public-domain or synthetic data. Every claim in the public files traces to this repo, a public tool, or public-domain or synthetic data. The file [docs/independence.md](docs/independence.md) lists the controls that keep private material out of this repo.

## Reproducing

You reproduce each part from a clone of the repo inside WSL Ubuntu with a user-level `uv`. These commands build the package, run its tests, rerun the grader validation and check the results summary:

```
cd environments/judge_c_construction
uv sync
uv run pytest tests
cd ../..
uv run --project environments/judge_c_construction python validation/run_validation.py
python3 -I evals/summarize.py --check
```

You run an agent locally with `vf-run` and the Docker runtime:

```
vf-run judge-c-construction -m <model> -n <tasks> -r <rollouts> --env.agent.runtime.type docker
```

The README's Run section also gives the hosted `prime eval run --hosted` command and what it needs. Preflight ran in the private build and gate system, and its outputs ship in `evals/preflight/`.
