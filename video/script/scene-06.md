# Scene 06: Show, the environment

<!-- V2 the finding beat 2, show. SAY is read word for word, one sentence per row. Webcam PiP sits bottom-right unless SHOW says webcam full frame. Sources cite the public repo. -->

| SAY | SHOW | SOURCE |
|---|---|---|
| Judge-C is a Dockerized document-control app with 5 tools for the agent. | diagram:judge-c-env, container box with five tool arrows (point: left) | README.md (intro paragraph); REPORT.md#environment |
| Those tools are all it gets. | diagram:judge-c-env, the five tool names | REPORT.md#environment |
| The agent reads and writes files, queries a read-only database, and reads and posts to a paged API. | diagram:judge-c-env, tool arrows labeled one at a time | REPORT.md#environment |
| The network is locked, so the agent can't look anything up. | diagram:judge-c-env, crossed-out globe outside the container wall | REPORT.md#environment |
| A deterministic Python grader scores each task, and only exactly 1.0 counts as a pass. | diagram:judge-c-env, grader box "pass = exactly 1.0" | `evals/full/summary.json#pass_rule` |
| Three models ran every public task five times. | doc:REPORT.md#results, models table | `evals/full/summary.json#models`, `evals/full/summary.json#rollouts_per_task` |
