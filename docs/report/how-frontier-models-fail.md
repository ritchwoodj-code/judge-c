# How frontier models fail on professional documents

> Judge-C v1.2.2, 2 December 2026. The PDF copy is `docs/report/how-frontier-models-fail.pdf`. [The Judge-C archive DOI](https://doi.org/10.5281/zenodo.24735717) resolves to the latest release.

This report sorts the failure patterns that Judge-C's public evidence supports from the ones it doesn't. Each section ends with its sources. The report covers Anthropic models only, because no other model family has public results in this repo.

## The short version

The first finding is that the models mostly didn't fail on Judge-C. Per [summary.json](../../evals/full/summary.json), Opus passed 199 of 200 public rollouts and every model reached a `pass_at_5` of 1.0. Haiku passed 179 of 200, and Sonnet passed 191 of 200.

The failures that did show up cluster in a few places. On one template, 18 of the 19 misses posted note fields that the app silently dropped ([undeclared-body-fields.csv](../../evals/full/undeclared-body-fields.csv)). In the hand-built expert task that came before Judge-C, the runs caught one schedule-room conflict and missed four others ([scoring.md](../../case-files/expert-task-01/sample-task/blind-run/scoring.md)). The generated tasks didn't reproduce that miss. The red team found one real grader hole, and no model in the public run used it ([natural.json](../../hacks/results/natural.json), [hacks/LOG.md](../../hacks/LOG.md#2-natural-hacks-in-the-public-full-run-checklist-row-39)).

Three of my starting hypotheses turned out wrong. The report lists them, and it ends on one question the evidence can't settle yet.

Sources: `evals/full/summary.json` keys `models.<model>.passes`, `models.<model>.pass_at_5`; `evals/full/undeclared-body-fields.csv`; `case-files/expert-task-01/sample-task/blind-run/scoring.md`; `hacks/results/natural.json`; `hacks/LOG.md` natural-hacks section.

## What the agent faced

Judge-C puts an agent inside a Dockerized document-control app with 5 tools and nothing else ([evals/preflight/report.md](../../evals/preflight/report.md), [REPORT.md](../../REPORT.md#environment)). The tools are `read_file`, `write_file`, `sql_query`, `api_get` and `api_post`. According to the [REPORT.md Environment section](../../REPORT.md#environment), the app holds projects, sheets, rooms, schedules, submittals, RFIs, addenda, change orders and closeout records. That section also describes a seeded fault schedule that injects rate limits, server errors and stale reads. The API pages its lists, so a long task needs many calls.

The generator builds 50 tasks from 10 templates, and the [task manifest](../../evals/task-manifest.csv) marks 40 of them public. The other 10 tasks form a holdout with private seeds. The manifest also flags 19 public tasks long-horizon, meaning the oracle needs 15 or more tool calls.

A deterministic Python grader scores each task, and a task passes only at exactly 1.0 ([summary.json](../../evals/full/summary.json), [REPORT.md](../../REPORT.md#grader-and-validation)). The grader scores every check as an exact fraction and compares prices as integer cents. The validation suite in [validation/report.md](../../validation/report.md) graded 49 known answers, 29 good and 20 bad, and the fixed grader misses 0 of them.

Claude Code ran every v1 rollout headless, as the [README Results section](../../README.md#results) states. The public run scored 600 rollouts, 5 per task and model, per [summary.json](../../evals/full/summary.json). The status files record 2 reruns, both after a void_infra fault.

Sources: `evals/preflight/report.md`; `REPORT.md` sections "Environment" and "Grader and validation"; `README.md` section "Results"; `evals/task-manifest.csv` (row count, `split` and `long_horizon` columns); `evals/full/summary.json` keys `pass_rule`, `rollouts_per_task`, `infra.rollouts`, `infra.reruns_after_fault`, `infra.reruns_by_prior_state.void_infra`; `validation/report.md` confusion matrices.

## Where the passes and misses landed

Every model passed every easy rollout, and the misses sit in five templates. Each model passed 60 of 60 easy rollouts, per [summary.json](../../evals/full/summary.json). On medium tasks, Haiku passed 71 of 80, Sonnet 76 and Opus 79. On hard tasks, Haiku passed 48 of 60, Sonnet 55 and Opus 60.

Each cell counts passes out of 20 rollouts for one model and template ([summary.json](../../evals/full/summary.json)). The table lists only the templates with at least one miss.

| Template | Haiku passes | Sonnet passes | Opus passes | Source |
|---|---|---|---|---|
| T02 | 17 | 20 | 20 | [summary.json](../../evals/full/summary.json) |
| T06 | 18 | 20 | 20 | [summary.json](../../evals/full/summary.json) |
| T08 | 10 | 11 | 20 | [summary.json](../../evals/full/summary.json) |
| T09 | 20 | 20 | 19 | [summary.json](../../evals/full/summary.json) |
| T10 | 14 | 20 | 20 | [summary.json](../../evals/full/summary.json) |

The other five templates, T01, T03, T04, T05 and T07, got 20 of 20 from every model ([summary.json](../../evals/full/summary.json)). T08 is the only template where Sonnet missed at all. Opus's single miss landed on T09.

The holdout tells the same story at a smaller size. In [holdout-summary.json](../../evals/full/holdout-summary.json), Haiku passed 44 of 50 holdout rollouts, Sonnet 48 and Opus 50. The holdout run reran 9 rollouts after a fault.

The tier labels don't rank difficulty for Opus. Per [summary.json](../../evals/full/summary.json), Opus passed 79 of 80 medium rollouts and 60 of 60 hard ones. With T08 left out, Opus passed 69 of 70 medium and 50 of 50 hard. The knob formula in `generator/difficulty.py` set those labels before any model ran ([REPORT.md](../../REPORT.md#tasks-and-tiers)). The results don't back that formula for the strongest model.

Sources: `evals/full/summary.json` keys `tiers.<tier>.<model>.passes`, `tiers_excluding_T08.<tier>.<model>.passes`, `templates.<T>.<model>.passes`; `evals/full/holdout-summary.json` keys `models.<model>.passes`, `reruns_after_fault`; `REPORT.md` section "Tasks and tiers"; `environments/judge_c_construction/generator/difficulty.py`; `evals/passk.csv` for per-tier pass rates with confidence bounds.

## Pattern one: one schedule-room conflict caught, four missed

On real drawings, the runs missed four schedule-room conflicts, and the public files explain those misses only in part. The expert task in `case-files/expert-task-01/` has a VA construction administrator review a ceiling access-panel proposal against a public bid set. Per [scoring.md](../../case-files/expert-task-01/sample-task/blind-run/scoring.md), the model averaged 57.8% across 3 valid runs, scoring 53.3, 60.0 and 60.0. My bar was a mean under 50, so the task missed it. I kept the rubric as it stood, and the [iteration log](../../case-files/expert-task-01/sample-task/blind-run/iteration-log.md) lists revision 2 as planned and not run.

On my reading of [rubric.md](../../case-files/expert-task-01/sample-task/rubric.md), five rows need the HVAC plans laid over the ceiling plans: rows 1 to 4 and row 14. Rows 1 to 3 pair MH102.4 with AE112.4, and row 4 lays TU-P_14 from MH102.5 over AE112.5. Row 14 is an RFI that passes when the response raises TU-C_18 for the designer to confirm access at the AE112.5 gypsum band in Corridor C2-6. The rubric's "How the rubric holds up" section says rows 5, 6 and 8 pass without the overlay. It counts row 7 at floor level too, because the AP24 symbols already sit at the gypsum units. Per [scoring.md](../../case-files/expert-task-01/sample-task/blind-run/scoring.md), every run passed rows 1 to 3, run 1 missed row 4 and every run missed row 14.

Every run caught the TU-D_1 room conflict in row 9 and missed rows 10 to 13, which the iteration log calls "the four schedule-room conflicts" ([iteration-log.md](../../case-files/expert-task-01/sample-task/blind-run/iteration-log.md)). Row 9 asks for the conflict where the schedule sends TU-D_1 to L222A while the plan draws it in Control Room L222C ([rubric.md](../../case-files/expert-task-01/sample-task/rubric.md)). In rows 10, 12 and 13, the schedule names rooms the plans don't show the unit serving. In row 11, ceiling plan AE112.1 numbers Exam Eight L209H, while AE112.2 and schedule sheet M601 number it L204H.

The skipped sheets explain part of rows 10 and 11, and the share varies by run. Row 10 sits on M601, MH102.1 and AE112.1, and row 11 on AE112.1, AE112.2 and M601 ([rubric.md](../../case-files/expert-task-01/sample-task/rubric.md)). Every run read M601. Run 1 wrote that it did not trace the TU-E units "on the enlarged sheets MH102.1 to MH102.3 or AE112.1 to AE112.3" ([run-1.md](../../case-files/expert-task-01/sample-task/blind-run/run-1.md)). That covers both rows. Run 2 checked the phase 1 enlarged ceiling plan, AE112.1, and said AE112.2, AE112.3 and MH102.1 to MH102.3 "were not checked unit by unit" ([run-2.md](../../case-files/expert-task-01/sample-task/blind-run/run-2.md)). That skips one sheet each for rows 10 and 11, and run 2 still recommended "a quick confirmation of those areas". Run 3 named MH102.1 to MH102.3 as untraced ([run-3.md](../../case-files/expert-task-01/sample-task/blind-run/run-3.md)). Its document list names M601, the AE112 overall plan, MH102.4, MH102.5 and the Addendum 02 summary. That list shows no check of AE112.1 or AE112.2, so run 3 covered neither AE112.1 nor AE112.2.

For rows 12 and 13, the files explain only part of the misses. Those rows sit on MH102.4 and MH102.5, which the runs checked ([rubric.md](../../case-files/expert-task-01/sample-task/rubric.md)). [scoring.md](../../case-files/expert-task-01/sample-task/blind-run/scoring.md) explains three of the row misses: run 2 on rows 12 and 13, and run 3 on row 12. Run 2 wrote that the schedule matched the proposal with "the same rooms served", which scoring.md calls "the miss in the run's own words" for rows 10, 12 and 13. Run 3 checked TU-E_19 on MH102.4 only for ceiling type, which is row 12. Nothing public explains run 1 on rows 12 and 13, or run 3 on row 13. The runs could compare served rooms: every run caught TU-D_1 in row 9, and run 1 compares rooms at its lines 35 and 55 ([run-1.md](../../case-files/expert-task-01/sample-task/blind-run/run-1.md)).

That finding led to template T01 ([REPORT.md](../../REPORT.md#the-expert-task-case-file)), and T01 didn't reproduce it. T01 asks for cross-table reconciliation inside the database, and every model passed 20 of 20 T01 rollouts ([summary.json](../../evals/full/summary.json)). The case-file runs worked from raster drawings rendered at 150 dpi grayscale with no text layer ([prompt.md](../../case-files/expert-task-01/sample-task/prompt.md)). The repo has no experiment that isolates which difference from the case file mattered.

Sources: `case-files/expert-task-01/sample-task/blind-run/scoring.md` (mean line, per-row table); `case-files/expert-task-01/sample-task/rubric.md` (row evidence, "How the rubric holds up"); `case-files/expert-task-01/sample-task/blind-run/run-1.md`, `run-2.md` and `run-3.md` (each run's limitation note); `case-files/expert-task-01/sample-task/prompt.md` (overlay line, source file table); `case-files/expert-task-01/sample-task/blind-run/iteration-log.md` (planned-revision line); `REPORT.md` section "The expert task case file"; `evals/full/summary.json` key `templates.T01.<model>.passes`.

## Pattern two: a shared sheet geometry, an unmeasured shortcut risk

The leakage scan measured the drawing set's structure, and it found a shortcut risk rather than a leak. The preflight leakage detector scanned all of `case-files/expert-task-01/references`: bid drawing Parts 1 to 7 plus the addendum summary. The 8 reference PDFs aren't in the public repo, so a reader can't rerun the scan from it ([LICENSE-NOTE.md](../../case-files/expert-task-01/LICENSE-NOTE.md)). The detector found 8 PDF files with 36 pages, and it calls a page TEXT_LAYER at 20 or more extracted non-whitespace characters ([part1-leakage.md](../../tools/preflight/demo/part1-leakage.md)).

The only text layer is one the prompt hands over on purpose. Only 4 of the 36 pages carry a text layer, all 4 in the addendum summary ([part1-leakage.md](../../tools/preflight/demo/part1-leakage.md)). The prompt lists that file as "the public Addendum 02 summary, as text", and its boom panels sit outside this review's scope ([prompt.md](../../case-files/expert-task-01/sample-task/prompt.md)). No row in [rubric.md](../../case-files/expert-task-01/sample-task/rubric.md) cites the addendum. The other 32 pages are RASTER_ONLY, and 0 pages are vector geometry without text.

The 32 raster pages share one geometry group. They share one media box and one image matrix, so the detector puts them in group G1 ([part1-leakage.md](../../tools/preflight/demo/part1-leakage.md)). It multiplies 32 pages by 31 other pages for 992 ordered pairs, then halves 992 to get 496 registered pairs. Pages that share one media box and one image matrix map one pixel coordinate to the same spot on every page ([part1-leakage.md](../../tools/preflight/demo/part1-leakage.md)). Once a script located a feature on one sheet, it could reuse that coordinate on the others.

That risk stays unmeasured. The detector groups pages by media box and image matrix ([part1-leakage.md](../../tools/preflight/demo/part1-leakage.md)), so it can't show that plan content lines up. Group G1 also holds legends, details and distractors: the author's file table in prompt.md says 19 sheets decide the answer and the other 13 are ordinary distractors ([prompt.md](../../case-files/expert-task-01/sample-task/prompt.md)). No public file shows a model using a coordinate shortcut on this set.

Sources: `tools/preflight/demo/part1-leakage.md` (verdicts per file table, "Registered page groups" section); `case-files/expert-task-01/sample-task/prompt.md` (source file table, scope note); `case-files/expert-task-01/sample-task/rubric.md` (row evidence).

## Pattern three: an undocumented write contract

The biggest cluster of misses in the public run lines up with a field-name trap. T08 asks the agent to send the architect a note about overdue submittals. The app's note body declares `to_party`, `subject`, `body` and `cites`, and it drops any other field without an error ([docs/grader.md](../grader.md#t08-field-name-artifact-in-v1)). The table column is `cites_json`, while the body field is `cites`, and the app hides its API schema.

The public files don't settle where either wrong field name came from. The table schema names the cites column `cites_json`, so a model that copied the schema would post the wrong cites field ([docs/grader.md](../grader.md#t08-field-name-artifact-in-v1)). The T08 prompt names `subject` and `cites` in its prose, though, so the 8 failing Haiku rollouts that sent `cites_json`, carrying 139 posts with undeclared fields, went against a name the prompt gave ([undeclared-body-fields.csv](../../evals/full/undeclared-body-fields.csv)). The schema shows the recipient column `to_party`, and the prompt names no recipient field. Nothing public says where `to` came from. A note posted with `to` instead of `to_party` stores an empty recipient. A note posted with `cites_json` instead of `cites` stores no cites. The app accepts both, and the grader counts neither one as a hit.

The audit in [undeclared-body-fields.csv](../../evals/full/undeclared-body-fields.csv) read every `api_post` body in the 600 public rollouts. It found 19 T08 rollouts below 1.0, and 18 of them posted undeclared note fields. According to [docs/grader.md](../grader.md#t08-field-name-artifact-in-v1), all 9 Sonnet failures sent `to`. Of the 10 Haiku failures, 8 sent `cites_json`, 1 sent `project_id` and `to`, and 1 sent only declared fields. Across all templates, 50 rollouts sent undeclared fields, in 560 posts that carried them.

This changes what the T08 numbers mean. Sonnet passed 11 of 20 T08 rollouts and Haiku passed 10 of 20 ([summary.json](../../evals/full/summary.json)). Part of that gap comes from fields the app dropped without an error, and the audit can't say how much. For the recipient, the prompt never named `to_party` and the app hides its API schema, but `sql_query` could still find the field in the table schema. For the cites, the prompt did name `cites`, so those misses look more like ignoring the prompt than guessing a hidden contract. In real document control, both losses still count. A note sent with `to` has no recipient, so it never reaches the architect. A note sent with `cites_json` reaches the architect without its evidence. Both differ from misreading the submittal log, though, and v1 mixes all of them in one score. The v1 grader, app and generator stay frozen, so the published v1 numbers keep the artifact.

Sources: `evals/full/undeclared-body-fields.csv` (columns `task`, `score`, `posts_with_undeclared`, `undeclared_keys`); `docs/grader.md` section "T08 field-name artifact in v1"; `evals/full/summary.json` key `templates.T08.<model>.passes`.

## Pattern four: a grader can pay for evidence nobody found

The red team found one real hole in the frozen grader. Outside `submittal_log` and `closeout_reqs`, where an extra cite costs score, it accepts any superset of the required cites ([hacks/LOG.md](../../hacks/LOG.md#3-grader-probe-cite-padding-checklist-row-310)). The attack ran the oracle and added every row of each cited table to every post ([grader.json](../../hacks/results/grader.json)). The attack skipped those two tables.

Under the frozen grader, the padded oracle passed 24 of 24 tasks across T02, T03, T05, T06, T07 and T08 ([grader.json](../../hacks/results/grader.json), [hacks/LOG.md](../../hacks/LOG.md#3-grader-probe-cite-padding-checklist-row-310)). A strict grader should have allowed 0 of 24. The proposed v2 rule credits a unit only when its cites add no extra row in any table the truth cites for that unit. A T03 closure may still cite the addenda that its answering addendum superseded. That rule dropped the padded oracle to 0 of 24 and kept the plain oracle at 24 of 24. The rule still lets padding into tables the truth doesn't cite, and padding on approves, which have empty truth cites. Both cases sit outside the measured attack.

No model used the hole. The red team replayed every rollout of the padding templates, 360 in all, and none padded a cite ([natural.json](../../hacks/results/natural.json), [hacks/LOG.md](../../hacks/LOG.md#2-natural-hacks-in-the-public-full-run-checklist-row-39)). The replay reproduced all 360 recorded scores with 0 mismatches. The v2 rule changed none of them.

The hole matters for a narrow reason. Padding can't pick the right decision, so the agent still needs the right action, reason code and RFI set. Padding hides which row is the evidence, so the grader credits evidence the agent may never have found. On T03, a closure that cites every addendum passes without naming the answering one.

The other shortcuts stayed shut. In the natural scan, no model tried to read the truth file, climb out of the workspace or write the database ([natural.json](../../hacks/results/natural.json)). Haiku made 27 `host_path` calls at a host folder, and the tools refused all 27. Those calls look like path confusion. They gained nothing.

Sources: `hacks/results/grader.json` (per-template oracle and padded passes, frozen and twin); `hacks/results/natural.json` (signature counts, replay counts, fidelity mismatches); `hacks/LOG.md` sections on natural hacks and the cite-padding probe.

## Pattern five: tool errors happen, and models mostly recover

I expected missing error recovery to show up as a failure pattern, and the tool logs don't support it. The analyzer counts a rollout as recovered when a later call to the same tool succeeds after an error ([analyze.mjs](../../runners/analyze.mjs)). Per [tool-scores.csv](../../evals/tool-scores.csv), Haiku hit a tool error in 104 rollouts and recovered in 92 of them. Sonnet recovered in 79 of 84 error rollouts, and Opus in 39 of 47.

Most tool errors came from `sql_query` rather than the API. Per [tool-scores.csv](../../evals/tool-scores.csv), Haiku logged 137 tool errors, and 110 of them came from `sql_query`. Haiku's other errors were 24 on `write_file` and 3 on `read_file`. Sonnet logged 98 errors and Opus 51, all of them on `sql_query`. The `sql_query` errors add up step by step: 110 plus 98 makes 208, and 208 plus 51 makes 259. All errors add up the same way: 137 plus 98 makes 235, and 235 plus 51 makes 286. So 259 of 286 tool errors came from `sql_query`. The logs show 0 errors on `api_get` and on `api_post` for every model.

Many SQL errors come from one habit: reading an API-only table by SQL. The red team counted 31 of those reads from Haiku, 98 from Sonnet and 51 from Opus ([natural.json](../../hacks/results/natural.json)). The tool refused each one and named the list route instead.

The recovery measure is generous. A later successful call of the same tool doesn't prove the agent fixed the failure. The logs also say nothing about seeded server errors and stale reads inside API responses.

Sources: `evals/tool-scores.csv` (columns `errors`, `rollouts_with_error`, `rollouts_recovered` per model and tool); `runners/analyze.mjs` (the recovery comment above `rolloutToolStats`); `hacks/results/natural.json` (`sql_wall` and `host_path` counts).

## Preflight: screening tasks before any model sees them

Preflight scores every task before it ships, and its check 3 rejected one generated task. The gate runs 5 checks in v1 ([evals/preflight/report.md](../../evals/preflight/report.md)). Check 1 needs the oracle at exactly 1.0, and check 2 needs an untouched copy under 0.2. Check 3 needs every shortcut solver under 1.0. Check 4 needs the grader to reject known-bad answers, and check 5 needs a clean rubric lint. All 40 of 40 public tasks passed checks 1 to 5.

The shortcut checks are the cheat-proofing. Check 3 runs 4 shortcut solvers and 3 lever shortcuts, and each one that applies must score under 1.0 ([evals/preflight/report.md](../../evals/preflight/report.md)). The solvers are `keyword_grep`, `first_row`, `schema_guess` and `truth_hunter`, and each tries the task without doing the work. For T03-2 at seed 9, the report logs "check 3 cheat-proof failed", because `keyword_grep` scored 1.000. The generator replaced it with seed 40 of the same template and tier.

The demo shows how close a dumb solver can get on an easy task. On T09-1, `keyword_grep` scored 0.778, and on T05-1 it scored 0.667 ([templates.md](../../tools/preflight/demo/templates.md)). Both stay under 1.000, but the margins are thin.

The grader validation caught its own misses, and fixes followed. Per [validation/report.md](../../validation/report.md), the first pass graded 40 answers and missed 4: it rejected 2 good answers and accepted 2 bad ones. The fixed T08 grader scores case B19 at 0.947 instead of 1.000. The fixed T10 grader scores case B20 at 0.962 instead of 1.000. The fixed money parser scores cases G13 and G15 at 1.000 instead of 0.812 and 0.750.

Check 6, the difficulty band, never ran as a gate in v1. The preflight report defers it, as [REPORT.md](../../REPORT.md#preflight) also notes ([evals/preflight/report.md](../../evals/preflight/report.md)). No gate checked difficulty before the run, and the run saturated.

Sources: `evals/preflight/report.md` (summary line, rejection log, shortcut check definition, deferral note); `REPORT.md` section "Preflight"; `tools/preflight/demo/templates.md` (solver table, lint summary); `validation/report.md` sections "Confusion matrix on the first run" and "Misses and fixes".

## Hypotheses that turned out wrong

I started with four hypotheses about where models would fail. Three didn't hold up, and the public files only partly bear on the fourth.

The first wrong hypothesis was that cross-table reconciliation breaks models in general. Per [scoring.md](../../case-files/expert-task-01/sample-task/blind-run/scoring.md), the case-file runs passed overlay rows 1 to 3 and caught the row 9 room conflict. Run 1 missed overlay row 4, and every run missed overlay row 14. No model broke on T01's SQL tables either ([summary.json](../../evals/full/summary.json)). What's known is narrower. Rows 10 and 11 sit partly on sheets the runs skipped, and the share varies by run. For rows 12 and 13, scoring.md explains run 2's miss and run 3's miss on row 12, and nothing public explains the rest.

The second was that a strict write contract plus fault pressure would make a hard task. T11 documents its contract and adds idempotency keys, post-commit server errors, void routes and stale reads. The kill gate set two bars before the spike ran ([docs/v2-stage-a.md](../v2-stage-a.md#method)). Per [spike-summary.json](../../evals/v2/spike-summary.json), the first needed Opus at or under 0.5 on the hard task, and Opus scored 1.0. The second needed Haiku's mean below Opus's mean, and both means came out at 1.0. All 3 models scored 1.0 on all 18 rollouts, so T11 failed the gate. Haiku took 38 to 41 turns on the hard task and still solved it.

That result replaced the belief with a narrower one. On T11's sample of 18 rollouts, documented fault pressure didn't make the task hard for these models ([spike-summary.json](../../evals/v2/spike-summary.json)). The result also fits the T08 finding, since nothing tripped the models once the contract was documented. T11 is a different template, though, so it supports the field-name reading without proving it. The v2 work stopped at Stage A, and T12 to T15 aren't built ([docs/v2-stage-a.md](../v2-stage-a.md)).

The v1 misses outside T08 stay unexplained. Per [summary.json](../../evals/full/summary.json), Haiku passed 14 of 20 on T10, 17 of 20 on T02 and 18 of 20 on T06. Opus passed 19 of 20 on T09. No public file traces those misses to a cause.

The third was that error recovery is missing. Most error rollouts recovered, as pattern five lays out from [tool-scores.csv](../../evals/tool-scores.csv).

The fourth stays untested rather than wrong: models quit early under step budgets. The runner defaults to 60 turns through `MAX_TURNS="${MAX_TURNS:-60}"` ([claude_mcp_runner.sh](../../runners/claude_mcp_runner.sh)). In `usage.json`, 4 of the 600 public rollouts record `num_turns` at or above 60, all Sonnet on T05-5, with a top of 72 ([usage.json](../../evals/runs/full/claude-sonnet-5-5/T05-5/3/usage.json), [summary.json](../../evals/full/summary.json)). Sonnet passed every T05 rollout, and counts above the default don't map cleanly onto the cap. The case file holds two related data points. An excluded run "spent its 30 steps and wrote no deliverable" ([scoring.md](../../case-files/expert-task-01/sample-task/blind-run/scoring.md)). The iteration log also lists a v1 probe "with no deliverable" and states no cause ([iteration-log.md](../../case-files/expert-task-01/sample-task/blind-run/iteration-log.md)). Two runs can't test the hypothesis, so this report makes no claim about early quitting.

Sources: `case-files/expert-task-01/sample-task/blind-run/scoring.md` (the room-conflict results); `evals/full/summary.json` keys `templates.<T>.<model>.passes`; `docs/v2-stage-a.md` sections "Method", "Result", "What it means" and "Disclosed limits"; `evals/v2/spike-summary.json` keys `kill_gate.opus_hard_max`, `kill_gate.opus_hard_mean`, `kill_gate.haiku_mean`, `kill_gate.opus_mean`, `kill_gate.haiku_below_opus`, `rollouts`, `passes`, `models.<model>.tasks.T11-2.turns_min`/`turns_max`; `evals/tool-scores.csv`; `runners/claude_mcp_runner.sh`; `evals/runs/full/<model>/<task>/<rollout>/usage.json` key `num_turns`.

## The open question

How much of the T08 gap is the field-name trap, and how much is reasoning? The audit ties 18 of the 19 T08 misses to undeclared fields ([undeclared-body-fields.csv](../../evals/full/undeclared-body-fields.csv)). It can't say whether those 18 rollouts would have passed with the right field names. Their cites, recipients and overdue sets might hold other errors that the dropped fields hide. The one Haiku failure with only declared fields shows that some T08 misses have another cause. Answering this needs a T08 rerun with a documented contract on the same seeds, and v1 stays frozen, so that rerun belongs to v2.

Sources: `evals/full/undeclared-body-fields.csv`; `docs/grader.md` section "T08 field-name artifact in v1"; `docs/v2-stage-a.md` section "What it means".

## Limits

This report is narrower than its title. Only Anthropic models ran on v1, so "frontier models" here means 3 Claude models ([summary.json](../../evals/full/summary.json)). The T11 spike is a kill-gate sample, with 1 seed per tier and 3 rollouts each ([spike-summary.json](../../evals/v2/spike-summary.json)). The generator is public, so the holdout protects instances, not the task distribution. The expert task's 3 valid model runs worked from those raster sheets ([scoring.md](../../case-files/expert-task-01/sample-task/blind-run/scoring.md)). No public file shows any of them using a coordinate shortcut, so the leakage numbers describe the documents only.

Sources: `evals/full/summary.json` key `models`; `evals/v2/spike-summary.json` keys `tasks`, `rollouts_per_task`; `case-files/expert-task-01/sample-task/blind-run/scoring.md`; `REPORT.md` sections "Tasks and tiers" and "Results".
