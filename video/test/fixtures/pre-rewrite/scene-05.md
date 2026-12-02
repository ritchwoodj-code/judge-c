# Scene 05: From the finding to the environment

<!-- V1 scene 05. One row per spoken sentence. SAY is read word for word. Webcam PiP sits bottom-right on every row unless SHOW says webcam full frame. -->

| SAY | SHOW | SOURCE |
|---|---|---|
| I turned that one finding into a template the generator can repeat across many tasks. | webcam full frame | REPORT.md "## The expert task case file" (finding led to template T01) |
| In T01, the agent checks an access-panel proposal against the equipment schedule, room schedule and ceiling types. | Prime Hub listing README "Templates" table, row T01 highlighted amber | Hub listing app.primeintellect.ai/dashboard/environments/judge-c/judge-c-construction, "Templates" table row T01 |
| Nine more templates carry the idea into fire alarm, doors, elevators, pumps and closeout. | evals/task-manifest.csv `template` and `trade` columns, one row per template T02 to T10 | evals/task-manifest.csv `trade` column |
| The generator built 50 tasks from 10 templates, with 40 public and 10 held out. | number card rendered from evals/task-manifest.csv: "50 tasks, 10 templates, 40 public, 10 holdout" | evals/task-manifest.csv `split` column; REPORT.md "## Tasks and tiers" |
| Every task comes from its own seed, so no model can memorize one answer key. | evals/task-manifest.csv `seed` column highlighted, holdout rows showing `private` | REPORT.md "## Tasks and tiers" |
