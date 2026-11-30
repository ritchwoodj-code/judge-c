# Scene 03: My method, M1 to M8

I follow eight steps every time I build an evaluation task.
A good task lets a careful expert get it fully right, and a trick never decides it.

My first step, M1, starts from data that anyone may inspect and reuse.
Judge-C uses only public-domain or synthetic data, and the generator builds every task from a seed.
The generator also stamps a canary GUID into every data file, so I can spot leaked data later.

My second step, M2, screens each task against cheap shortcuts before I spend effort on it.
Preflight grades an untouched copy of each task, and that copy must score under one fifth.
Preflight also runs four shortcut solvers, and none of them may reach a perfect score.
One of those solvers hunts file paths, API routes and tables for a leaked answer key.

My third step, M3, puts the hard part where the agent must join facts across sources.
In Judge-C the crux is reconciliation across tables, never a single lookup in one table.
Template T01, for example, holds an access-panel submittal against the equipment schedule, room finish schedule and ceiling plans.

My fourth step, M4, builds the answer key before any model ever sees the task.
The generator writes a truth file beside every task, and my oracle solves every template.
Preflight runs that oracle on a copy of each task, and it must score exactly one.

My fifth step, M5, scores each fact with a deterministic check that needs no judgment call.
My grader uses exact fractions, and it compares every price as whole cents.
Each check makes one decision, so one error costs the agent exactly one check.

My sixth step, M6, tests each task through the exact access the agent will have.
The agent gets five tools, and the null harness gives it nothing beyond those tools.
I run several rollouts per task, because one rollout can mislead me.

My seventh step, M7, changes the task to change its difficulty and leaves the grader alone.
Knobs in the generator set each difficulty tier, and harder knobs go into a new version.
I change the grader only to fix a correctness bug that a validation case proves.

My eighth step, M8, backs every claim with evidence and reads back every saved file.
My validation report grades good answers and bad answers with the same Judge-C grader.
I reread each file after every write, because a missing error message proves nothing.
