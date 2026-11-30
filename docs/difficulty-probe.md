# Difficulty probe: gate FAILED

The verdict is gate FAILED, for both difficulty probes.
Opus passed 27 of 27 rollouts in each probe.
Its pass rate never fell from easy to medium to hard.
The project publishes these scores as measured and leaves every tier label unchanged.

## The pre-registered gate

The author fixed the gate on 18 November 2026, before the author committed the first probe on 19 November 2026.
This repo doesn't hold the plan that states the gate, so the repo alone can't prove that date.
A rollout counts as a pass only when its score equals 1.0.
Pass@1 means the share of rollouts that pass.
The gate judges Opus alone, and it has 3 parts.

- Opus pass@1 in each tier must land inside that tier's range, plus or minus 0.15.
- Opus pass@1 must strictly decrease from easy to medium to hard.
- The probe fails if turn-cap endings make up more than 30% of hard failures.

## What ran

Each probe ran 9 public tasks on 2 models with 3 rollouts per task, for 54 rollouts.
The models were `claude-opus-5-5` and `claude-haiku-5-5`.
The 9 tasks came from templates T01, T02 and T05.
Each template gave one easy, one medium and one hard task.
The driver ran Claude Code headless against the 5 Judge-C tools, with a 60-turn cap.
Probe 1 is `evals/runs/difficulty-probe`, and probe 3 is `evals/runs/difficulty-probe-3`.
The plan file carried the id `difficulty-probe-2` between them, and `evals/runs` holds no runs under that id.

## Passes per tier

Each cell counts rollouts that scored 1.0, over all rollouts in that cell.

| tier | probe 1 Opus | probe 1 Haiku | probe 3 Opus | probe 3 Haiku |
|---|---|---|---|---|
| easy | 9/9 | 9/9 | 9/9 | 9/9 |
| medium | 9/9 | 9/9 | 9/9 | 7/9 |
| hard | 9/9 | 7/9 | 9/9 | 7/9 |
| all | 27/27 | 25/27 | 27/27 | 23/27 |

## Passes per task

Each cell counts rollouts that scored 1.0, over 3 rollouts.

| task | tier label | probe 1 Opus | probe 1 Haiku | probe 3 Opus | probe 3 Haiku |
|---|---|---|---|---|---|
| T01-1 | easy | 3/3 | 3/3 | 3/3 | 3/3 |
| T01-3 | medium | 3/3 | 3/3 | 3/3 | 2/3 |
| T01-4 | hard | 3/3 | 2/3 | 3/3 | 3/3 |
| T02-2 | easy | 3/3 | 3/3 | 3/3 | 3/3 |
| T02-3 | medium | 3/3 | 3/3 | 3/3 | 2/3 |
| T02-5 | hard | 3/3 | 2/3 | 3/3 | 1/3 |
| T05-1 | easy | 3/3 | 3/3 | 3/3 | 3/3 |
| T05-2 | medium | 3/3 | 3/3 | 3/3 | 3/3 |
| T05-5 | hard | 3/3 | 3/3 | 3/3 | 3/3 |

Haiku scored 0 on its T01-4 miss and 1/2 on its T02-5 miss in probe 1.
Haiku scored 1/2 on T01-3, 7/8 on T02-3 and 11/12 twice on T02-5 in probe 3.

## The gate check

Both probes gave Opus the same rates, so one table covers both.

| tier | target range | range with 0.15 slack | Opus pass@1 in both probes | result |
|---|---|---|---|---|
| easy | 0.60 to 0.90 | 0.45 to 1.05 | 1.00 | inside |
| medium | 0.30 to 0.60 | 0.15 to 0.75 | 1.00 | outside |
| hard | 0.05 to 0.30 | -0.10 to 0.45 | 1.00 | outside |

Opus missed the range in the medium and hard tiers.
Opus missed the decrease rule, because 1.00, 1.00 and 1.00 don't decrease.
The turn-cap rule did not trigger, because 0 of 2 hard misses in each probe ended at the cap.
All of those hard misses came from Haiku, because Opus had none.
The gate needs every part, so each probe's verdict is gate FAILED.
Haiku's counts don't strictly decrease across the 3 tiers in either probe.

## What the levers were meant to do

A lever is a generator knob that the author added to make the hard part of a task bind.
The `disclosure` lever was on in both probes.
The author added the `xref`, `scope` and `hops` levers between the probes.

- The `disclosure` lever moves the decision rule out of the prompt and into the project spec and addenda.
- The `xref` lever makes a schedule disagree with the sheet that governs it.
- The `scope` lever limits an addendum to the sheets, rooms or doors it names.
- The `hops` lever adds renumbering steps that the agent must follow to the current number.

This table lists the probe tasks where each lever was on.

| lever | on in probe 1 | on in probe 3 |
|---|---|---|
| `disclosure` | T01-3, T01-4, T02-3, T02-5, T05-2, T05-5 | T01-3, T01-4, T02-3, T02-5, T05-2, T05-5 |
| `xref` | none | T01-3, T01-4, T02-5, T05-5 |
| `scope` | none | T01-4, T02-5, T05-5 |
| `hops` | none | T01-4, T02-5 |

The 3 easy tasks had all 4 levers off in both probes.
The author also added `binds_api` between the probes, and `binds_api` is a formula flag.
It counts paging and fault points only where the truth already needs an API-only table.
Opus still passed 27 of 27 rollouts in probe 3.

## What the tier labels mean

The tier labels come from a formula over knobs.
The probes do not support them as a difficulty ranking for Opus.
The formula lives in `environments/judge_c_construction/generator/difficulty.py`, and it sets each label before any model run.
A hard label means a high knob score, and these probes don't show that Opus fails such a task.

## Limits

These limits bound what the two probes can show.

- Each model ran only 3 rollouts per task in each probe.
- The probes cover 9 tasks of 50 and 3 templates of 10.
- The probes used one harness, so they say nothing about another one.
- The probes do not show how models do on the other 41 tasks or on the case files.
- The author changed the generator between the probes, and the task ids and tier labels stayed the same. So the two probes ran different task versions, and they don't make a before and after test.
- The author also changed the agent's tool layer, `tools_core.py`, between the probes.
- The formula score or the oracle's call count moved on 6 of the 9 tasks. No table here isolates one lever's effect.
- The runner voided one Haiku attempt in probe 1, on T01-3 rollout 1, because its leak scan matched 2 lines. The driver reran that rollout, the rerun scored 1.0, and the table counts the rerun.

## Where the scores live

Every pass count above comes from the `score.json` files in these folders, one file per rollout.
Each path reads `<probe>/<model>/<task>/<rollout>/score.json`.

- [evals/runs/difficulty-probe](../evals/runs/difficulty-probe)
- [evals/runs/difficulty-probe-3](../evals/runs/difficulty-probe-3)

The turn-cap count and the void reason come from each rollout's local audit file.
This repo doesn't track those files.
